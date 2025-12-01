import os
import subprocess
import logging
import re

logger = logging.getLogger("GREG_INGESTION")

class DocumentIngestor:
    def __init__(self, input_dir="input", output_dir="temp"):
        self.input_dir = input_dir
        self.output_dir = output_dir

    def find_input_file(self):
        """Trova il primo file supportato nella cartella input."""
        supported_exts = ['.docx', '.pdf', '.odt', '.html', '.md']
        for f in os.listdir(self.input_dir):
            ext = os.path.splitext(f)[1].lower()
            if ext in supported_exts:
                return os.path.join(self.input_dir, f)
        return None

    def convert_to_markdown(self, input_path):
        """Converte il file in input in Markdown grezzo usando Pandoc."""
        if not input_path:
            raise FileNotFoundError("Nessun file di input trovato.")

        filename = os.path.basename(input_path)
        name_no_ext = os.path.splitext(filename)[0]
        output_path = os.path.join(self.output_dir, "raw_manuscript.md")

        # Determinazione formato per pandoc
        if input_path.lower().endswith(".md"):
            logger.info(f"Copia diretta del file Markdown: {filename} -> raw_manuscript.md")
            try:
                with open(input_path, 'r', encoding='utf-8') as infile:
                    content = infile.read()
                with open(output_path, 'w', encoding='utf-8') as outfile:
                    outfile.write(content)
                logger.info("Copia completata.")
                return output_path
            except Exception as e:
                logger.error(f"Errore durante la copia del file Markdown: {e}")
                raise Exception("Errore durante la copia del documento Markdown.")

        input_format = "docx" # Default
        if input_path.endswith(".pdf"): input_format = "pdf"
        elif input_path.endswith(".odt"): input_format = "odt"
        elif input_path.endswith(".html"): input_format = "html"

        cmd = [
            "pandoc",
            input_path,
            "-f", input_format,
            "-t", "markdown",
            "--extract-media", self.output_dir, # Estrae immagini in temp/media/...
            "--wrap=none", # Importante per AI
            "-o", output_path
        ]

        logger.info(f"Conversione in corso: {filename} -> raw_manuscript.md")
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            # FIX PATH IMMAGINI: Rendiamo relativi i percorsi assoluti
            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Sostituisce qualsiasi path assoluto che finisce con /media/ con solo media/
            # Es: /Users/federico/.../temp/media/img.png -> media/img.png
            # Usiamo un regex robusto che cattura tutto ciò che precede /media/ dentro le parentesi tonde delle immagini
            content = re.sub(r'\!\[(.*?)\]\(.*?\/media\/(.*?)\)', r'![\1](media/\2)', content)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(content)
                
            logger.info("Conversione completata e path immagini corretti.")
            return output_path
        except subprocess.CalledProcessError as e:
            logger.error(f"Errore Pandoc: {e.stderr.decode()}")
            raise Exception("Errore durante la conversione del documento.")
