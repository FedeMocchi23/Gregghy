import os
import sys
import re
import shutil
from pathlib import Path
import logging

# Aggiungiamo il path del progetto per importare i moduli di Gregghy
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from meccanismo.core.publisher import Publisher
from meccanismo.core.utils import escape_typst_string
from meccanismo.core.config import TEMP_DIR, TEMPLATE_PATH, OUTPUT_DIR

logger = logging.getLogger("GREG_REPUBLISH")
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def republish_markdown_to_pdf(input_md_path, output_pdf_path=None):
    input_md_file = Path(input_md_path)

    if not input_md_file.exists():
        logger.error(f"Errore: File Markdown non trovato a {input_md_file}")
        return False

    logger.info(f"Avvio ricompilazione PDF da: {input_md_file}")

    # --- Estrazione Titolo e Abstract dal file Markdown ---
    try:
        content = input_md_file.read_text(encoding='utf-8')
        
        doc_title = input_md_file.stem.replace('_', ' ').replace('-', ' ').title() # Default dal nome file
        
        # Cerca il primo H1 come titolo principale
        match_h1 = re.search(r'^\s*#\s*(.+)', content, re.MULTILINE)
        if match_h1:
            doc_title = match_h1.group(1).strip().replace('[', '').replace(']', '')
        
        # Cerca l'Abstract (prima sezione, o con tag ABSTRACT:, o i primi paragrafi)
        doc_abstract = "Abstract non disponibile."
        match_abstract_tag = re.search(r'ABSTRACT:\s*(.*)', content, re.IGNORECASE | re.DOTALL)
        if match_abstract_tag:
            doc_abstract = match_abstract_tag.group(1).strip()
        else:
            # Se non c'è tag, prende i primi 3 paragrafi che non siano solo headers
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip() and not p.startswith('#')]
            if paragraphs:
                doc_abstract = '\n\n'.join(paragraphs[0:min(len(paragraphs), 3)]) # Prende max 3 paragrafi
            else:
                doc_abstract = 'Abstract non disponibile.' # Se il doc è vuoto o solo titoli
        
        # Tronca l'abstract se troppo lungo per il template Typst (limite più alto)
        if len(doc_abstract) > 10000: # Aumentato il limite a 10000 caratteri
            doc_abstract = doc_abstract[:10000] + '...'

        logger.info(f"Titolo estratto: '{doc_title}'")
        logger.info(f"Abstract estratto (prime 50 char): '{doc_abstract[:50]}'")

    except Exception as e:
        logger.error(f"Errore durante l'estrazione di titolo/abstract: {e}")
        doc_title = input_md_file.stem.replace('_', ' ').replace('-', ' ').title()
        doc_abstract = "Abstract non disponibile a causa di errore nell'estrazione."
    # --- Fine Estrazione ---

    # Inizializza Publisher
    # Usiamo TEMP_DIR di Gregghy per i file intermedi (content.typ, main.typ)
    publisher = Publisher(output_dir=str(TEMP_DIR), template_path=str(TEMPLATE_PATH))

    try:
        # 1. Copia la cartella media dalla directory del markdown di input a TEMP_DIR
        source_media_dir = input_md_file.parent / "media"
        dest_media_dir = TEMP_DIR / "media"

        if source_media_dir.exists():
            # Rimuovi la cartella media esistente in TEMP_DIR se presente
            if dest_media_dir.exists():
                shutil.rmtree(dest_media_dir)
            # Copia la cartella media
            shutil.copytree(source_media_dir, dest_media_dir)
            logger.info(f"Cartella media copiata da {source_media_dir} a {dest_media_dir}")
        else:
            logger.warning(f"Cartella media non trovata in {source_media_dir}, il PDF potrebbe non contenere immagini.")

        # 2. Converte il Markdown in content.typ nella TEMP_DIR
        temp_master_md = TEMP_DIR / "LIBRO_MASTER_REPUBLISH.md"
        temp_master_md.write_text(content, encoding='utf-8') # Scriviamo il contenuto lì per coerenza

        typst_output_path = publisher.convert_to_typst(str(temp_master_md))
        
        # 3. Compila il PDF
        # Determina il percorso di output finale
        final_pdf_path = Path(output_pdf_path) if output_pdf_path else input_md_file.parent / (input_md_file.stem + "_REPUBLISHED.pdf")
        
        # Sanitizza titolo e abstract per Typst
        safe_title = escape_typst_string(doc_title)
        safe_abstract = escape_typst_string(doc_abstract)

        pdf_temp = publisher.compile_pdf(title=safe_title, abstract=safe_abstract)
        
        # Sposta il PDF generato al percorso finale desiderato
        final_pdf_path.parent.mkdir(parents=True, exist_ok=True) # Assicurati che la cartella esista
        Path(pdf_temp).rename(final_pdf_path) # Sposta e rinomina

        logger.info(f"✅ PDF rigenerato con successo in: {final_pdf_path}")
        return True

    except Exception as e:
        logger.error(f"Errore durante la rigenerazione PDF: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python meccanismo/tools/republish_markdown.py <percorso_file.md> [percorso_output.pdf]")
        sys.exit(1)
    
    input_md = sys.argv[1]
    output_pdf = sys.argv[2] if len(sys.argv) > 2 else None

    republish_markdown_to_pdf(input_md, output_pdf)
