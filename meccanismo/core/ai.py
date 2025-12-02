import os
import time
import logging
import threading
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

# Import configurazione centralizzata
from meccanismo.core.config import (
    PROMPTS_DIR, 
    DEFAULT_MODEL, 
    MAX_RETRIES, 
    INITIAL_WAIT_TIME, 
    MAX_WAIT_TIME
)

logger = logging.getLogger("GREG_AI")

class KeyManager:
    """Gestisce la rotazione delle API Key in modo thread-safe."""
    def __init__(self, api_keys):
        if isinstance(api_keys, str):
            # Supporto stringa separata da virgole "key1,key2,..."
            self.keys = [k.strip() for k in api_keys.split(',') if k.strip()]
        else:
            self.keys = api_keys
            
        if not self.keys:
            raise ValueError("Nessuna API Key valida fornita.")
            
        self.current_index = 0
        self._lock = threading.Lock()
        self.total_keys = len(self.keys)
        
        # Configurazione iniziale
        self._configure_current()

    def _configure_current(self):
        key = self.keys[self.current_index]
        # Mascheriamo la key nei log (mostriamo solo ultimi 4 caratteri)
        masked_key = f"...{key[-4:]}" if len(key) > 4 else "???"
        logger.info(f"Switching API Key [{self.current_index + 1}/{self.total_keys}]: {masked_key}")
        genai.configure(api_key=key)

    def rotate(self):
        """Passa alla prossima chiave disponibile."""
        with self._lock:
            self.current_index = (self.current_index + 1) % self.total_keys
            self._configure_current()
            return self.keys[self.current_index]

class AIClient:
    def __init__(self, api_keys, model_name=DEFAULT_MODEL):
        """
        Args:
            api_keys (str | list): Una singola chiave, una lista, o una stringa CSV.
        """
        self.key_manager = KeyManager(api_keys)
        self.model = genai.GenerativeModel(model_name)
        
        # Configurazione sicurezza permissiva
        self.safety_settings = {
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_ONLY_HIGH,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
        }

    def load_prompt(self, prompt_name):
        prompt_path = PROMPTS_DIR / f"{prompt_name}.txt"
        try:
            return prompt_path.read_text(encoding='utf-8')
        except FileNotFoundError:
            logger.error(f"Prompt file non trovato: {prompt_path}")
            return ""

    def generate(self, system_instruction, user_content):
        full_prompt = f"{system_instruction}\n\n---\n\nDATI DI INPUT:\n{user_content}"
        
        attempt = 0
        wait_time = INITIAL_WAIT_TIME
        
        while attempt < MAX_RETRIES:
            try:
                response = self.model.generate_content(
                    full_prompt,
                    safety_settings=self.safety_settings
                )
                return response.text
                
            except Exception as e:
                error_msg = str(e)
                
                # 429 = Resource Exhausted / Rate Limit
                # 403 = API Disabled / Invalid Key / Permission Denied
                if any(err in error_msg for err in ["429", "403", "Quota exceeded", "Resource has been exhausted", "User location is not supported", "API key not valid"]):
                    logger.warning(f"Errore API ({'Rate Limit' if '429' in error_msg else 'Auth/Permission'}). Rotazione chiave...")
                    
                    # KEY ROTATION STRATEGY
                    self.key_manager.rotate()
                    
                    # Breve pausa per permettere lo switch effettivo
                    time.sleep(1) 
                    
                    # Se abbiamo ruotato, non aumentiamo il wait_time esponenzialmente subito,
                    # ma riproviamo con la nuova chiave. Aumentiamo l'attempt per evitare loop infiniti.
                    attempt += 1
                    continue
                
                elif "500" in error_msg or "503" in error_msg:
                    # Errori server Google, qui serve il backoff classico
                    logger.warning(f"Errore Server Google ({error_msg}). Attesa {wait_time}s...")
                    time.sleep(wait_time)
                    wait_time = min(wait_time * 2, MAX_WAIT_TIME)
                    attempt += 1
                    
                else:
                    logger.error(f"Errore irrecuperabile: {e}")
                    return None
        
        logger.error(f"Falliti tutti i {MAX_RETRIES} tentativi.")
        return None
