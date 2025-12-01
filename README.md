# GREG 3.0 - AI Publishing System

GREG (Generative REstructuring Gregory) è un sistema automatizzato per trasformare documenti grezzi (Word, Markdown) in pubblicazioni PDF professionali, arricchite e ristrutturate dall'Intelligenza Artificiale (Google Gemini 2.0 Flash).

## 🚀 Installazione

1. Clona il repository o scarica la cartella.
2. Configura la tua API Key:
   - Rinomina `.env.example` in `.env`.
   - Incolla la tua chiave `GEMINI_API_KEY`.
3. Installa le dipendenze:
   ```bash
   pip install -r requirements.txt
   ```

## 🤖 Utilizzo Base (Batch Mode)

Il sistema lavora come un "operaio instancabile".

1. Inserisci i tuoi file `.docx` o `.md` nella cartella `input/`.
2. Lancia il comando:
   ```bash
   python greg.py
   ```
3. Il sistema elaborerà i file uno alla volta:
   - Converte e pulisce il testo.
   - Riscrive e uniforma lo stile (Gemini).
   - Recupera immagini e grafici.
   - Genera un pacchetto di output in `output/Nome_Documento/`.
4. I file originali vengono spostati in `input/processed/`.

## ✍️ Modifica Manuale e Rigenerazione (Republish)

Se il PDF generato non è perfetto, puoi modificarlo manualmente e rigenerarlo in un secondo senza sprecare token AI.

1. Vai nella cartella del progetto generato: `output/Nome_Documento/`.
2. Apri il file **`source.md`** con un editor di testo.
3. Fai le tue modifiche (correggi testo, sposta immagini, cambia titoli).
4. Lancia il comando di republish puntando alla cartella:

   ```bash
   python greg.py --republish output/Nome_Documento
   ```

   *Esempio:* `python greg.py --republish output/Intelligenza_Artificiale`

5. Il nuovo `FINAL_BOOK.pdf` sovrascriverà quello vecchio nella stessa cartella.

## 📂 Struttura Cartelle

- **`input/`**: Metti qui i file da processare.
- **`output/`**: Qui finiscono i progetti completati.
- **`meccanismo/`**: Il motore del sistema (NON toccare).
  - `temp/`: Area di lavoro temporanea (si pulisce da sola).
  - `prompts/`: Istruzioni per l'AI (puoi modificarle per cambiare lo stile).
