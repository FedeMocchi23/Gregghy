import os
import logging
import time
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

logger = logging.getLogger("GREG_AI")

class AIClient:
    def __init__(self, api_key, model_name="gemini-2.0-flash"):
        if not api_key:
            raise ValueError("API Key non fornita.")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        # Configurazione sicurezza permissiva per evitare blocchi su testi creativi
        self.safety_settings = {
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_ONLY_HIGH,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
        }

    def load_prompt(self, prompt_name):
        """Legge un file di prompt dalla cartella prompts/"""
        path = os.path.join("prompts", f"{prompt_name}.txt")
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            logger.error(f"Prompt file non trovato: {path}")
            return ""

    def generate(self, system_instruction, user_content, max_retries=3):
        """
        Chiamata standard a Gemini con Retry Logic per Rate Limits (429).
        """
        full_prompt = f"{system_instruction}\n\n---\n\nDATI DI INPUT:\n{user_content}"
        
        attempt = 0
        while attempt < max_retries:
            try:
                response = self.model.generate_content(
                    full_prompt,
                    safety_settings=self.safety_settings
                )
                return response.text
                
            except Exception as e:
                error_msg = str(e)
                if "429" in error_msg or "Quota exceeded" in error_msg:
                    wait_time = 20
                    logger.warning(f"Rate Limit raggiunto (429). Attesa {wait_time}s prima del retry {attempt+1}/{max_retries}...")
                    time.sleep(wait_time)
                    attempt += 1
                else:
                    logger.error(f"Errore generazione AI irrecuperabile: {e}")
                    return None
        
        logger.error("Falliti tutti i tentativi di generazione per Rate Limit.")
        return None
