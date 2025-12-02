import os
import subprocess
import logging

logger = logging.getLogger("GREG_PUBLISHER")

class Publisher:
    def __init__(self, output_dir="output", template_path="greg_core/template.typ"):
        self.output_dir = output_dir
        self.template_path = template_path

    def extract_bibliography(self, ai_client, full_text_path):
        """
        Usa Gemini per estrarre le referenze dal testo completo e creare refs.bib
        """
        logger.info("Estrazione bibliografia in corso...")
        
        with open(full_text_path, 'r', encoding='utf-8') as f:
            text = f.read()
            
        sample_text = text[:80000] 
        
        prompt = ai_client.load_prompt("bib_extractor")
        bib_content = ai_client.generate(prompt, sample_text)
        
        if not bib_content:
            logger.warning("Nessuna bibliografia estratta.")
            # Creiamo un file vuoto per non rompere Typst
            bib_content = ""
            
        # Pulizia output estrema per Typst
        bib_content = bib_content.replace("```bibtex", "").replace("```", "").strip()
        
        bib_path = os.path.join(self.output_dir, "refs.bib")
        with open(bib_path, "w", encoding="utf-8") as f:
            f.write(bib_content)
        logger.info(f"Bibliografia salvata: {bib_path}")

    def convert_to_typst(self, markdown_path):
        """
        Converte il Markdown assemblato in un file .typ parziale da includere.
        """
        output_typ = os.path.join(self.output_dir, "content.typ")
        
        cmd = [
            "pandoc",
            markdown_path,
            "-f", "markdown",
            "-t", "typst",
            "-o", output_typ
        ]
        
        try:
            subprocess.run(cmd, check=True)
            logger.info(f"Contenuto convertito in Typst: {output_typ}")
            return output_typ
        except subprocess.CalledProcessError as e:
            logger.error(f"Errore conversione Pandoc -> Typst: {e}")
            raise

    def compile_pdf(self, title="Titolo Generato", abstract="Abstract Generato"):
        """
        Assembla main.typ iniettando Titolo e Abstract reali e compila il PDF.
        """
        # 1. Prepara il main.typ nella cartella di output
        with open(self.template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()
            
        # Sostituzione Dinamica Metadati (Semplificata e Robusta)
        # Nel template ora abbiamo: title: [TITLE_PLACEHOLDER] e abstract: [ABSTRACT_PLACEHOLDER]
        # Sostituiamo solo il testo interno.
        template_content = template_content.replace("TITLE_PLACEHOLDER", title)
        template_content = template_content.replace("ABSTRACT_PLACEHOLDER", abstract)
        
        main_typ_path = os.path.join(self.output_dir, "main.typ")
        with open(main_typ_path, 'w', encoding='utf-8') as f:
            f.write(template_content)
            
        # 2. Lancia Typst
        pdf_path = os.path.join(self.output_dir, "FINAL_BOOK.pdf")
        cmd = ["typst", "compile", main_typ_path, pdf_path]
        
        logger.info(f"Compilazione PDF finale...")
        try:
            subprocess.run(cmd, check=True)
            logger.info(f"SUCCESS! PDF generato: {pdf_path}")
            return pdf_path
        except FileNotFoundError:
            logger.error("Comando 'typst' non trovato. Installalo per generare il PDF.")
            return None
        except subprocess.CalledProcessError as e:
            logger.error(f"Errore compilazione Typst: {e}")
            return None