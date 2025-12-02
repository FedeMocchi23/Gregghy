import os
import google.generativeai as genai
from dotenv import load_dotenv
import sys

def test_first_key():
    load_dotenv()
    
    # Recupera le chiavi
    api_keys_str = os.getenv("GEMINI_API_KEYS") or os.getenv("GEMINI_API_KEY")
    
    if not api_keys_str:
        print("❌ ERRORE: Nessuna chiave trovata nel file .env")
        return

    # Prende la prima chiave
    first_key = api_keys_str.split(',')[0].strip()
    masked_key = f"...{first_key[-4:]}" if len(first_key) > 4 else "???"
    
    print(f"🔍 Test Chiave Primaria: {masked_key}")
    
    # Configura
    genai.configure(api_key=first_key)
    
    try:
        # Test 1: List Models (Operazione leggera di verifica auth)
        print("   Tentativo connessione (list_models)...")
        models = list(genai.list_models())
        first_model = next((m.name for m in models if 'gemini' in m.name), "Nessun modello Gemini trovato")
        print(f"   ✅ Autenticazione OK. Modelli visibili. (Es: {first_model})")
        
        # Test 2: Generazione semplice
        print("   Tentativo generazione testo...")
        model = genai.GenerativeModel('gemini-pro')
        response = model.generate_content("Rispondi solo con la parola: FUNZIONA")
        
        if response and response.text:
            print(f"   ✅ Generazione OK. Risposta: {response.text.strip()}")
            print("\n🎉 LA CHIAVE È ATTIVA E FUNZIONANTE!")
        else:
            print("   ⚠️ Autenticazione OK, ma risposta vuota.")

    except Exception as e:
        print(f"\n❌ ERRORE CHIAVE: {e}")
        print("\nSUGGERIMENTI:")
        if "403" in str(e):
            print("- L'API non è ancora attiva o il progetto è errato.")
            print("- Verifica che la chiave nel .env corrisponda al progetto dove hai abilitato l'API.")
            print("- Se l'hai appena abilitata, attendi ancora 2-3 minuti.")
        elif "429" in str(e):
            print("- Quota esaurita o rate limit.")

if __name__ == "__main__":
    test_first_key()
