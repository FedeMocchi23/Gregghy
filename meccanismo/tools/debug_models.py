import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERRORE: Nessuna API Key trovata nel file .env")
else:
    print(f"API Key trovata: {api_key[:10]}...")
    genai.configure(api_key=api_key)

    print("\n--- ELENCO MODELLI DISPONIBILI ---")
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(f"- {m.name}")
    except Exception as e:
        print(f"ERRORE CHIAMATA API: {e}")

