import os
import subprocess
import logging
import re
from pathlib import Path
from meccanismo.core.config import INPUT_DIR, TEMP_DIR

logger = logging.getLogger("GREG_INGESTION")

class DocumentIngestor:
    def __init__(self, input_dir=INPUT_DIR, output_dir=TEMP_DIR):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)

    def find_input_file(self):
        """Trova il primo file supportato nella cartella input (Case Insensitive)."""
        supported_exts = {'.docx', '.pdf', '.odt', '.html', '.md'}
        
        if not self.input_dir.exists():
            logger.error(f"Input directory non trovata: {self.input_dir}")
            return None

        for f in self.input_dir.iterdir():
            if f.suffix.lower() in supported_exts:
                return f
        return None

    def convert_to_markdown(self, input_path):
        """Converte il file in input in Markdown grezzo usando Pandoc."""
        input_path = Path(input_path)
        if not input_path.exists():
            raise FileNotFoundError(f"File non trovato: {input_path}")

        output_path = self.output_dir / "raw_manuscript.md"
        
        # Gestione diretta file Markdown
        if input_path.suffix.lower() == ".md":
            logger.info(f"Copia file Markdown: {input_path.name}")
            try:
                output_path.write_text(input_path.read_text(encoding='utf-8'), encoding='utf-8')
                return output_path
            except Exception as e:
                logger.error(f"Errore copia Markdown: {e}")
                raise

        # Determinazione formato input per pandoc
        ext = input_path.suffix.lower()
        input_format = "docx" # Default fallback
        
        format_map = {
            '.pdf': 'pdf',
            '.odt': 'odt',
            '.html': 'html',
            '.docx': 'docx'
        }
        input_format = format_map.get(ext, 'docx')

        cmd = [
            "pandoc",
            str(input_path),
            "-f", input_format,
            "-t", "markdown",
            "--extract-media", str(self.output_dir),
            "--wrap=none",
            "-o", str(output_path)
        ]

        logger.info(f"Conversione Pandoc: {input_path.name} -> raw_manuscript.md")
        try:
            # Eseguiamo pandoc
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            # FIX PATH IMMAGINI
            content = output_path.read_text(encoding='utf-8')
            
            # Regex per semplificare i path assoluti/complessi in relativi
            # Trasforma .../temp/media/image.png in media/image.png
            content = re.sub(r'\!\[(.*?)\]\(.*?\/media\/(.*?)\)', r'![\1](media/\2)', content)
            
            output_path.write_text(content, encoding='utf-8')
            
            logger.info("Conversione completata.")
            return output_path
            
        except subprocess.CalledProcessError as e:
            err_msg = e.stderr.decode()
            logger.error(f"Errore Pandoc Critico: {err_msg}")
            raise RuntimeError(f"Pandoc conversion failed: {err_msg}")