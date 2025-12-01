import os
import sys
import logging
import time
import re
import shutil
from dotenv import load_dotenv

# Aggiungiamo la cartella meccanismo/core al path per importare i moduli
sys.path.append(os.path.join(os.path.dirname(__file__), "meccanismo"))

# Import moduli core (ora in meccanismo.core)
from meccanismo.core.ingestion import DocumentIngestor
from meccanismo.core.splitter import ChapterSplitter
from meccanismo.core.ai import AIClient
from meccanismo.core.publisher import Publisher

# Configurazione Logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger("GREG")

# Percorsi Assoluti/Relativi ridefiniti
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MECCANISMO_DIR = os.path.join(BASE_DIR, "meccanismo")
TEMP_DIR = os.path.join(MECCANISMO_DIR, "temp")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
INPUT_DIR = os.path.join(BASE_DIR, "input")
PROCESSED_DIR = os.path.join(INPUT_DIR, "processed") # Nuova cartella archivio
PROMPTS_DIR = os.path.join(MECCANISMO_DIR, "prompts")
TEMPLATES_DIR = os.path.join(MECCANISMO_DIR, "templates")

def ensure_dirs():
    for d in [TEMP_DIR, OUTPUT_DIR, INPUT_DIR, PROCESSED_DIR]:
        if not os.path.exists(d):
            os.makedirs(d)

def cleanup_temp():
    """Svuota la cartella temporanea per il prossimo lavoro."""
    if os.path.exists(TEMP_DIR):
        shutil.rmtree(TEMP_DIR)
        os.makedirs(TEMP_DIR)

def load_bible():
    bible_path = os.path.join(MECCANISMO_DIR, "project_bible.md")
    if os.path.exists(bible_path):
        with open(bible_path, "r", encoding="utf-8") as f:
            return f.read()
    return None

def save_file(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

def clean_markdown_artifacts(text):
    text = re.sub(r'^\s*[\*\-_]{3,}\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^#+\s*(INDICE(\s+COMPLETO)?|SOMMARIO|TABLE OF CONTENTS)\s*$', '', text, flags=re.MULTILINE|re.IGNORECASE)
    return text.strip()

def remove_structural_toc(text):
    """
    Rimuove blocchi di testo che sembrano un indice (TOC), MA SOLO ALL'INIZIO.
    Agisce solo sui primi 4000 caratteri per evitare danni collaterali.
    """
    limit = 4000
    if len(text) < limit:
        head = text
        tail = ""
    else:
        head = text[:limit]
        tail = text[limit:]

    # Regex: Linea che finisce con (spazi/puntini) + numero + fine riga
    toc_pattern = r'(?:^.*[\.\s]{2,}\d+\s*$\n?){3,}'
    head_cleaned = re.sub(toc_pattern, '', head, flags=re.MULTILINE)
    
    if len(head) != len(head_cleaned):
        logger.info("Rimosso Indice Iniziale (TOC) dal testo.")
        
    return head_cleaned + tail

def get_title_from_filename(filepath):
    filename = os.path.basename(filepath)
    name_no_ext = os.path.splitext(filename)[0]
    clean_title = name_no_ext.replace("_", " ").replace("-", " ")
    return clean_title.title()

# Hack per caricare i prompt
def load_prompt_content(name):
    p = os.path.join(PROMPTS_DIR, f"{name}.txt")
    with open(p, 'r') as f: return f.read()

def extract_abstract(ai, raw_text, title):
    logger.info("Generazione Executive Summary...")
    prompt_template = load_prompt_content("metadata_extractor")
    prompt = f"{prompt_template}\n\nTITOLO IMPOSTO: {title}\nGenera solo l'ABSTRACT."
    
    response = ai.generate(prompt, raw_text[:15000])
    
    abstract = "Abstract non generato."
    if response:
        lines = response.split('\n')
        for line in lines:
            if line.startswith("ABSTRACT:"):
                abstract = line.replace("ABSTRACT:", "").strip()
    
    if abstract == "Abstract non generato." and response:
         abstract = response.replace("ABSTRACT:", "").strip()

    return abstract

def recover_lost_images(original_text, new_text):
    """
    Controlla se l'AI ha cancellato delle immagini e le recupera appendendole alla fine.
    """
    # Regex per trovare immagini standard markdown: ![alt](path)
    img_pattern = r'!\[.*?\]\(.*?\)'
    
    original_imgs = re.findall(img_pattern, original_text)
    new_imgs = re.findall(img_pattern, new_text)
    
    # Normalizziamo per confronto (a volte l'AI cambia l'alt text)
    # Estraiamo solo i path per il confronto: (path)
    def extract_paths(img_list):
        return [re.search(r'\((.*?)\)', img).group(1) for img in img_list if re.search(r'\((.*?)\)', img)]

    orig_paths = extract_paths(original_imgs)
    new_paths = extract_paths(new_imgs)
    
    # Troviamo i path mancanti
    missing_paths = [p for p in orig_paths if p not in new_paths]
    
    if not missing_paths:
        return new_text
        
    logger.warning(f"Recuperate {len(missing_paths)} immagini cancellate dall'AI.")
    
    # Ricostruiamo il blocco recupero
    recovery_block = "\n\n> **Figure e Grafici di Riferimento:**\n\n"
    for path in missing_paths:
        # Cerchiamo il tag completo originale per quel path per mantenere l'alt text se possibile
        # (Semplificazione: ricostruiamo un tag generico se serve, ma proviamo a ritrovare l'originale)
        original_tag = next((tag for tag in original_imgs if path in tag), f"![](path)")
        recovery_block += f"{original_tag}\n\n"
        
    return new_text + recovery_block

def finalize_project_folder(doc_title, pdf_path, temp_dir):
    """
    Crea il Pacchetto Progetto in output/ con PDF, Sorgente Markdown e Media.
    """
    safe_title = re.sub(r'[^\w\s-]', '', doc_title).strip().replace(' ', '_')
    project_dir = os.path.join(OUTPUT_DIR, safe_title)
    
    if os.path.exists(project_dir):
        shutil.rmtree(project_dir) # Sovrascrive se esiste (o si potrebbe versionare)
    os.makedirs(project_dir)
    
    # 1. Sposta PDF
    dest_pdf = os.path.join(project_dir, "FINAL_BOOK.pdf")
    shutil.move(pdf_path, dest_pdf)
    
    # 2. Copia Sorgente MD
    src_md = os.path.join(temp_dir, "LIBRO_MASTER.md")
    if os.path.exists(src_md):
        shutil.copy(src_md, os.path.join(project_dir, "source.md"))
        
    # 3. Copia Media
    src_media = os.path.join(temp_dir, "media")
    if os.path.exists(src_media):
        shutil.copytree(src_media, os.path.join(project_dir, "media"))
        
    logger.info(f"Pacchetto Progetto creato in: {project_dir}")
    return project_dir

def republish_project(project_path, ai, publisher):
    """
    Rigenera il PDF partendo dai file modificati nel Pacchetto Progetto.
    """
    logger.info(f"--- REPUBLISH MODE: {project_path} ---")
    
    # Preparazione Temp
    cleanup_temp()
    
    source_md = os.path.join(project_path, "source.md")
    source_media = os.path.join(project_path, "media")
    
    if not os.path.exists(source_md):
        logger.error("File source.md non trovato nel pacchetto.")
        return

    # Copia risorse in temp per la compilazione
    shutil.copy(source_md, os.path.join(TEMP_DIR, "LIBRO_MASTER.md"))
    if os.path.exists(source_media):
        shutil.copytree(source_media, os.path.join(TEMP_DIR, "media"))
        
    # Recupero Metadati (rapido)
    with open(source_md, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Tentativo di estrarre titolo/abstract o uso default
    doc_title = os.path.basename(project_path).replace('_', ' ')
    # Abstract: proviamo a rigenerarlo o usiamo placeholder se l'AI non è richiesta
    # Per semplicità nel republish usiamo l'AI per rigenerare i metadati freschi dal testo modificato
    doc_abstract = extract_abstract(ai, content, doc_title)
    
    # Compilazione
    try:
        master_path = os.path.join(TEMP_DIR, "LIBRO_MASTER.md")
        publisher.convert_to_typst(master_path)
        pdf_temp = publisher.compile_pdf(title=doc_title, abstract=doc_abstract)
        
        # Sovrascrittura PDF nel pacchetto originale
        dest_pdf = os.path.join(project_path, "FINAL_BOOK.pdf")
        if os.path.exists(dest_pdf): os.remove(dest_pdf)
        shutil.move(pdf_temp, dest_pdf)
        
        print(f"✅ PDF AGGIORNATO: {dest_pdf}")
        cleanup_temp()
        
    except Exception as e:
        logger.error(f"Errore Republish: {e}")

def sanitize_image_paths(md_path, media_dir):
    """
    Verifica che le immagini citate nel Markdown esistano fisicamente.
    Se non esistono, sostituisce il tag immagine con un placeholder testuale
    per evitare che Typst crashi.
    """
    if not os.path.exists(md_path): return

    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Regex per trovare immagini: ![alt](path)
    # Catturiamo il path nel gruppo 2
    img_pattern = r'(!\[.*?\]\((.*?)\))'
    
    matches = re.findall(img_pattern, content)
    
    for full_tag, img_path in matches:
        # Pulizia path (a volte ci sono spazi o encoding url)
        clean_path = img_path.strip()
        
        # Costruiamo il path assoluto per la verifica
        # Se il path è relativo (es. media/img.png), lo cerchiamo in temp_dir/media/img.png
        # Attenzione: media_dir è già .../temp/media
        # Se il link è "media/img.png", dobbiamo togliere "media/" se verifichiamo dentro media_dir
        
        # Strategia più semplice: verifichiamo rispetto alla root di temp (dove sta il md)
        # temp_dir è la root.
        temp_root = os.path.dirname(md_path)
        abs_path = os.path.join(temp_root, clean_path)
        
        if not os.path.exists(abs_path):
            logger.warning(f"Immagine mancante rimossa dal testo: {clean_path}")
            placeholder = f"> **[Immagine Mancante: {os.path.basename(clean_path)}]**"
            content = content.replace(full_tag, placeholder)
            
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(content)

def process_single_document(input_file, ai, ingestor, splitter, publisher):
    """Logica Core per processare un singolo file."""
    doc_title = get_title_from_filename(input_file)
    logger.info(f"--- Inizio Processo: {doc_title} ---")

    # 1. Conversione
    try:
        raw_manuscript = ingestor.convert_to_markdown(input_file)
    except Exception as e:
        logger.error(f"Errore conversione: {e}")
        return False

    # 2. Pulizia & Analisi
    with open(raw_manuscript, 'r', encoding='utf-8') as f:
        full_text = f.read()
    
    full_text = remove_structural_toc(full_text)

    # Aggiorno il file raw su disco con la versione pulita dall'indice
    save_file(raw_manuscript, full_text)

    doc_abstract = extract_abstract(ai, full_text, doc_title)
    
    bible_text = load_bible()
    if not bible_text:
        logger.info("Creazione Project Bible...")
        bible_p = load_prompt_content("bible_extractor")
        bible_text = ai.generate(bible_p, full_text[:30000])
        save_file(os.path.join(MECCANISMO_DIR, "project_bible.md"), bible_text)

    # 3. Splitting
    chapters = splitter.split_markdown(raw_manuscript)

    # 4. Loop Capitoli
    final_book_content = []
    ghost_p = load_prompt_content("ghostwriter")
    review_p = load_prompt_content("reviewer")

    # Prepariamo l'override del metodo prompt per l'istanza AI
    ai.load_prompt = lambda name: load_prompt_content(name)

    for chapter in chapters:
        skip_keywords = ["indice", "index", "sommario", "table of contents"]
        if any(k in chapter.title.lower() for k in skip_keywords):
            logger.info(f"Skipping TOC chapter: {chapter.title}")
            continue

        # Controllo bozze precedenti (utile se il processo crasha e riparte sullo stesso file)
        approved_path = chapter.filename.replace(".md", "_approved.md")
        needs_review_path = chapter.filename.replace(".md", "_NEEDS_REVIEW.md")

        # 1. Se è già approvato, lo usiamo
        if os.path.exists(approved_path):
            with open(approved_path, 'r', encoding='utf-8') as f:
                final_book_content.append(f.read())
            logger.info(f"Capitolo già completato (cache): {chapter.title}")
            continue

        # 2. Se era "da revisionare", lo promuoviamo e andiamo avanti (Logica "Accontentati")
        if os.path.exists(needs_review_path):
            logger.warning(f"Recupero capitolo non perfetto (Needs Review): {chapter.title}")
            shutil.move(needs_review_path, approved_path) # Lo rendiamo approvato
            with open(approved_path, 'r', encoding='utf-8') as f:
                final_book_content.append(f.read())
            continue

        logger.info(f"Elaborazione Cap. {chapter.id}: {chapter.title}")
        
        ghost_input = f"PROJECT BIBLE:\n{bible_text}\n\nTESTO:\n{chapter.content_raw}"
        draft = ai.generate(ghost_p, ghost_input)
        
        if not draft: continue

        review_input = f"BIBLE:\n{bible_text}\n\nBOZZA:\n{draft}"
        review_res = ai.generate(review_p, review_input)

        draft_cleaned = clean_markdown_artifacts(draft)
        
        # IMAGE SAVIOR: Recupera grafici persi
        draft_cleaned = recover_lost_images(chapter.content_raw, draft_cleaned)
        
        if "APPROVATO" in review_res.upper():
            save_file(approved_path, draft_cleaned)
            final_book_content.append(draft_cleaned)
        else:
            logger.warning(f"Cap. {chapter.id} richiede revisione umana.")
            save_file(chapter.filename.replace(".md", "_NEEDS_REVIEW.md"), draft_cleaned)
            final_book_content.append(f"\n\n{draft_cleaned}")

        time.sleep(1)

    # 5. Publishing
    logger.info("Generazione PDF...")
    master_path = os.path.join(TEMP_DIR, "LIBRO_MASTER.md")
    
    clean_content = "\n\n".join(final_book_content)
    clean_content = clean_markdown_artifacts(clean_content)
    
    with open(master_path, "w", encoding="utf-8") as f:
        f.write(clean_content)
    
    # Bibliografia Markdown
    logger.info("Estrazione Referenze...")
    sources_prompt = load_prompt_content("sources_extractor")
    sources_list = ai.generate(sources_prompt, full_text)

    if sources_list:
        with open(master_path, "a", encoding="utf-8") as f:
            f.write("\n\n# References\n\n")
            f.write(sources_list)
    
    # Sanitizzazione Immagini (Missing Image Killer)
    sanitize_image_paths(master_path, os.path.join(TEMP_DIR, "media"))
    
    try:
        publisher.convert_to_typst(master_path)
        pdf_temp = publisher.compile_pdf(title=doc_title, abstract=doc_abstract)
        
        # SALVATAGGIO A PACCHETTI
        final_project_path = finalize_project_folder(doc_title, pdf_temp, TEMP_DIR)
        print(f"✅ PDF PRONTO: {os.path.join(final_project_path, 'FINAL_BOOK.pdf')}")
        
        return True

    except Exception as e:
        logger.error(f"Errore Pubblicazione: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    logger.info("=== GREG 3.0: PACKAGES & REPUBLISH ===")
    ensure_dirs()

    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("API KEY mancante.")
        sys.exit(1)
    
    ai = AIClient(api_key)
    # Hack per i prompt
    ai.load_prompt = lambda name: load_prompt_content(name)
    
    publisher = Publisher(output_dir=TEMP_DIR, template_path=os.path.join(TEMPLATES_DIR, "template.typ"))

    # GESTIONE MODALITÀ REPUBLISH
    # Sintassi: python greg.py --republish output/NomeProgetto
    if len(sys.argv) > 2 and sys.argv[1] == "--republish":
        project_path = sys.argv[2]
        republish_project(project_path, ai, publisher)
        sys.exit(0)

    # GESTIONE BATCH STANDARD
    ingestor = DocumentIngestor(input_dir=INPUT_DIR, output_dir=TEMP_DIR)
    splitter = ChapterSplitter(temp_dir=TEMP_DIR)

    while True:
        input_file = ingestor.find_input_file()
        
        if not input_file:
            logger.info("Nessun file in input/. Coda vuota. Uscita.")
            break 
        
        success = process_single_document(input_file, ai, ingestor, splitter, publisher)
        
        if success:
            filename = os.path.basename(input_file)
            dest_path = os.path.join(PROCESSED_DIR, filename)
            
            if os.path.exists(dest_path):
                base, ext = os.path.splitext(filename)
                timestamp = int(time.time())
                dest_path = os.path.join(PROCESSED_DIR, f"{base}_{timestamp}{ext}")

            shutil.move(input_file, dest_path)
            logger.info(f"File archiviato in: {dest_path}")
            
            cleanup_temp()
            logger.info("Pulizia completata. Passo al prossimo...")
        else:
            logger.error(f"Processo fallito per {input_file}.")
            break 

if __name__ == "__main__":
    main()