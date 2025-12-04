import os
import sys
import logging
import time
import shutil
import re # Import re aggiunto
import yaml # Add import for yaml
import io # Add import for io
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv

# Aggiungiamo il path del progetto
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

# Import Configurazione Centralizzata
from meccanismo.core.config import (
    BASE_DIR, MECCANISMO_DIR, TEMP_DIR, OUTPUT_DIR, INPUT_DIR, PROCESSED_DIR,
    PROMPTS_DIR, TEMPLATES_DIR, MEDIA_DIR,
    PROJECT_BIBLE_PATH, STYLE_REFERENCE_PATH, TEMPLATE_PATH,
    PARALLEL_WORKERS, LOG_LEVEL, LOG_FORMAT, DATE_FORMAT
)

# Import Moduli Core Refactorizzati
from meccanismo.core.ingestion import DocumentIngestor
from meccanismo.core.splitter import ChapterSplitter
from meccanismo.core.ai import AIClient
from meccanismo.core.publisher import Publisher
from meccanismo.core.utils import (
    check_system_dependencies, 
    clean_markdown_artifacts, 
    recover_lost_images, 
    sanitize_image_paths,
    get_title_from_filename,
    escape_typst_string
)

# Configurazione Logger
logging.basicConfig(
    level=LOG_LEVEL,
    format=LOG_FORMAT,
    datefmt=DATE_FORMAT
)
logger = logging.getLogger("GREG")

def parse_frontmatter(md_content: str):
    """
    Parses YAML frontmatter from a Markdown string.
    Returns (content_without_frontmatter, frontmatter_data).
    """
    frontmatter_data = {}
    content = md_content

    # Check if content starts with '---'
    if content.startswith('---'):
        parts = content.split('---', 2) # Split into at most 3 parts
        if len(parts) > 2:
            try:
                frontmatter_str = parts[1]
                frontmatter_data = yaml.safe_load(io.StringIO(frontmatter_str)) or {}
                content = parts[2].strip()
            except yaml.YAMLError as e:
                logger.warning(f"Error parsing YAML frontmatter: {e}")
                content = md_content # Fallback to original content if parsing fails

    return content, frontmatter_data



def process_chapter_worker(chapter, ai_client, bible_text, style_text):
    """
    Worker function per processare un singolo capitolo (da usare in ThreadPool).
    Restituisce: (chapter_id, processed_content_or_fallback, status)
    """
    # Skip Index/TOC
    skip_keywords = ["indice", "index", "sommario", "table of contents"]
    if any(k in chapter.title.lower() for k in skip_keywords):
        logger.info(f"Skipping TOC chapter: {chapter.title}")
        return chapter.id, "", "SKIPPED"

    logger.info(f"Processing Cap. {chapter.id}: {chapter.title}")

    # Setup Paths
    chapter_path = Path(chapter.filename)
    approved_path = chapter_path.with_name(f"{chapter_path.stem}_approved.md")
    needs_review_path = chapter_path.with_name(f"{chapter_path.stem}_NEEDS_REVIEW.md")

    # Input Prompt
    ghost_p = ai_client.load_prompt("ghostwriter")
    review_p = ai_client.load_prompt("reviewer")
    
    base_ghost_input = f"PROJECT BIBLE:\n{bible_text}\n\nSTYLE REFERENCE:\n{style_text}\n\nTESTO GREZZO:\n{chapter.content_raw}"
    
    attempt = 0
    max_attempts = 3
    feedback = ""
    draft = ""
    status = "REJECTED"

    while attempt < max_attempts:
        try:
            if attempt > 0:
                logger.info(f"[Cap {chapter.id}] Correzione {attempt+1}/{max_attempts}...")
                correction_input = f"{base_ghost_input}\n\n---\n\nBOZZA PRECEDENTE:\n{draft}\n\nCRITICA DEL REVISORE:\n{feedback}\n\nISTRUZIONE SPECIALE: Riscrivi correggendo SOLO gli errori segnalati."
                draft = ai_client.generate(ghost_p, correction_input)
            else:
                draft = ai_client.generate(ghost_p, base_ghost_input)
            
            if not draft:
                logger.error(f"[Cap {chapter.id}] Ghostwriter output vuoto.")
                break

            # Review
            review_input = f"BIBLE:\n{bible_text}\n\nSTYLE REFERENCE:\n{style_text}\n\nBOZZA:\n{draft}"
            review_res = ai_client.generate(review_p, review_input)
            
            if "APPROVATO" in str(review_res).upper():
                status = "APPROVED"
                logger.info(f"[Cap {chapter.id}] APPROVATO.")
                break
            else:
                feedback = str(review_res).replace("RIFIUTATO", "").strip()
                attempt += 1
        except Exception as e:
            logger.error(f"[Cap {chapter.id}] Errore nel loop AI: {e}")
            break

    # Post-Processing
    final_text = ""
    failure_reason = "" # Per tracciare il motivo del fallimento AI
    if draft:
        draft_cleaned = clean_markdown_artifacts(draft)
        draft_cleaned = recover_lost_images(chapter.content_raw, draft_cleaned)
        final_text = draft_cleaned
        
        out_path = approved_path
        if status == "APPROVED":
            logger.info(f"[Cap {chapter.id}] Approvato. Salvo.")
        else:
            logger.warning(f"[Cap {chapter.id}] Rifiutato. Salvo ultima bozza per revisione.")
            out_path = needs_review_path # Salva comunque la bozza nel file _NEEDS_REVIEW
            failure_reason = f"Rifiutato dal Revisore: {feedback[:200]}..." if feedback else "Rifiutato senza feedback."

        try:
            out_path.write_text(draft_cleaned, encoding='utf-8')
        except IOError as e:
            logger.error(f"Errore salvataggio {out_path}: {e}")
    else:
        # Fallback totale: l'AI non ha prodotto nulla
        failure_reason = "AI Ghostwriter ha prodotto output vuoto."
        logger.critical(f"[Cap {chapter.id}] AI MORTA. Uso il testo originale come salvagente. Motivo: {failure_reason}")
        final_text = f"> **[AI FAILED] Testo Originale (Motivo: {failure_reason})**\n\n{chapter.content_raw}"
        try:
            needs_review_path.write_text(final_text, encoding='utf-8')
        except IOError as e:
            logger.error(f"Errore salvataggio fallback {needs_review_path}: {e}")
        status = "FAILED"

    # PAUSA ANTI-RATE-LIMIT
    # Forziamo una pausa di 20 secondi prima di liberare il worker per il prossimo capitolo.
    # Questo evita di martellare le API di Google troppo velocemente.
    logger.info(f"[Cap {chapter.id}] Pausa di sicurezza (20s)...")
    time.sleep(20)

    return chapter.id, final_text, status


def finalize_project_folder(doc_title, pdf_path, temp_dir):
    """Crea il Pacchetto Progetto finale."""
    safe_title = "".join([c if c.isalnum() else "_" for c in doc_title]).strip("_")
    project_dir = OUTPUT_DIR / safe_title
    
    if project_dir.exists():
        shutil.rmtree(project_dir)
    project_dir.mkdir(parents=True)
    
    # 1. Sposta PDF
    dest_pdf = project_dir / "FINAL_BOOK.pdf"
    shutil.move(str(pdf_path), str(dest_pdf))
    
    # 2. Copia Sorgente MD
    src_md = temp_dir / "LIBRO_MASTER.md"
    if src_md.exists():
        shutil.copy(src_md, project_dir / "source.md")
        
    # 3. Copia Media
    src_media = temp_dir / "media"
    if src_media.exists():
        shutil.copytree(src_media, project_dir / "media")
        
    logger.info(f"Pacchetto Progetto creato in: {project_dir}")
    return project_dir


def process_single_document(input_file, ai, ingestor, splitter):
    """Logica Core per processare un singolo file."""
    doc_title = get_title_from_filename(input_file)
    logger.info(f"--- Inizio Processo: {doc_title} ---")

    # 1. Conversione
    try:
        raw_manuscript_path = ingestor.convert_to_markdown(input_file)
    except Exception as e:
        logger.error(f"Ingestion fallita: {e}")
        return False

    full_text_with_frontmatter = raw_manuscript_path.read_text(encoding='utf-8')
    content_without_frontmatter, frontmatter_data = parse_frontmatter(full_text_with_frontmatter)
    
    # Update raw_manuscript_path content to remove frontmatter for processing
    raw_manuscript_path.write_text(content_without_frontmatter, encoding='utf-8')
    full_text = content_without_frontmatter # Use cleaned text for further processing


    # Determine style to use
    selected_style_name = frontmatter_data.get("style", "academic")
    actual_style_path = STYLES_DIR / f"{selected_style_name}.txt"
    if not actual_style_path.exists():
        logger.warning(f"Style '{selected_style_name}' not found. Using default: {STYLE_REFERENCE_PATH.name}")
        actual_style_path = STYLE_REFERENCE_PATH
    
    style_text = actual_style_path.read_text(encoding='utf-8')
    logger.info(f"Using style: {actual_style_path.name}")

    # Determine template to use
    selected_template_name = frontmatter_data.get("template", "book_chapter")
    actual_template_path = TEMPLATES_DIR / f"{selected_template_name}.typ"
    if not actual_template_path.exists():
        logger.warning(f"Template '{selected_template_name}' not found. Using default: {TEMPLATE_PATH.name}")
        actual_template_path = TEMPLATE_PATH
    
    logger.info(f"Using template: {actual_template_path.name}")

    # 2. Metadati & Bible
    prompt_meta = ai.load_prompt("metadata_extractor")
    
    # Generazione Abstract (uses full_text, which now excludes frontmatter)
    logger.info("Generazione Abstract...")

    # STRATEGIA: Campiona INIZIO + METÀ + FINE del documento per avere visione completa
    # Questo assicura che l'abstract copra tutto il contenuto, non solo l'inizio
    doc_length = len(full_text)

    if doc_length <= 60000:
        # Documento breve: usa tutto
        sampled_text = full_text
    else:
        # Documento lungo: campiona intelligentemente
        start_chunk = full_text[:30000]  # Primi 30k caratteri

        mid_start = doc_length // 2 - 15000  # Centra a metà ±15k
        mid_end = doc_length // 2 + 15000
        mid_chunk = full_text[max(0, mid_start):mid_end]

        end_chunk = full_text[-30000:]  # Ultimi 30k caratteri

        sampled_text = f"{start_chunk}\n\n[... SEZIONE CENTRALE ...]\n\n{mid_chunk}\n\n[... SEZIONE FINALE ...]\n\n{end_chunk}"

    logger.info(f"Abstract: campionati {len(sampled_text)} caratteri da documento di {doc_length} caratteri.")

    raw_abstract = ai.generate(prompt_meta, f"TITOLO: {doc_title}\n\nTESTO COMPLETO:\n{sampled_text}")
    
    doc_abstract = "Abstract non disponibile."
    if raw_abstract:
        # Tentativo di pulizia robusta
        match = re.search(r'ABSTRACT:\s*(.*)', raw_abstract, re.IGNORECASE | re.DOTALL)
        if match:
            doc_abstract = match.group(1).strip()
        else:
            # Se non trova il tag, usa tutto il testo pulito da eventuali markdown di contorno
            doc_abstract = raw_abstract.strip().replace("```", "")
            logger.warning(f"Abstract: Tag 'ABSTRACT:' non trovato. Uso risposta grezza: {doc_abstract[:100]}...")
    else:
        logger.error("Abstract: Risposta AI vuota o nulla.")
            
    logger.info(f"Abstract generato ({len(doc_abstract)} chars).")

    # SALVATAGGIO FILE ABSTRACT
    abstract_path = TEMP_DIR / "abstract.md"
    try:
        abstract_path.write_text(f"# Abstract\n\n{doc_abstract}", encoding='utf-8')
        logger.info(f"Abstract salvato su file: {abstract_path}")
    except Exception as e:
        logger.error(f"Impossibile salvare file abstract: {e}")

    # Generazione Bible (se manca)
    bible_text = ""
    if PROJECT_BIBLE_PATH.exists():
        bible_text = PROJECT_BIBLE_PATH.read_text(encoding='utf-8')
    else:
        logger.info("Creazione Project Bible...")
        bible_p = ai.load_prompt("bible_extractor")
        bible_text = ai.generate(bible_p, full_text[:30000])
        if bible_text:
            PROJECT_BIBLE_PATH.write_text(bible_text, encoding='utf-8')

    # Recupero Style (this was previously hardcoded, now dynamically loaded)
    # style_text is already determined above

    # 3. Splitting
    chapters = splitter.split_markdown(raw_manuscript_path) # Pass the path, splitter re-reads it
    if not chapters:
        logger.error("Nessun capitolo estratto.")
        return False

    # 4. Parallel Processing
    logger.info(f"Avvio elaborazione parallela ({PARALLEL_WORKERS} worker)...")
    
    # Mappa ID -> Contenuto finale
    processed_chapters = {}
    
    with ThreadPoolExecutor(max_workers=PARALLEL_WORKERS) as executor:
        # Lanciamo i task
        future_to_id = {
            executor.submit(process_chapter_worker, ch, ai, bible_text, style_text): ch.id 
            for ch in chapters
        }
        
        for future in as_completed(future_to_id):
            ch_id = future_to_id[future]
            try:
                cid, content, status = future.result()
                processed_chapters[cid] = content
                logger.info(f"Capitolo {cid} completato. Status: {status}")
            except Exception as e:
                logger.error(f"Eccezione worker capitolo {ch_id}: {e}")
                processed_chapters[ch_id] = f"> **[ERROR]** Processing failed for Chapter {ch_id}"

    # 5. Riordino e Assemblaggio
    # Assicuriamoci di seguire l'ordine originale degli ID
    final_book_content = []
    
    # Inseriamo l'Abstract come primo elemento se esiste
    if doc_abstract and doc_abstract != "Abstract non disponibile.":
        final_book_content.append(f"# Abstract\n\n{doc_abstract}\n\n\\pagebreak\n")

    for ch in chapters:
        content = processed_chapters.get(ch.id, "")
        if content: # Skip vuoti (come TOC skippati)
            final_book_content.append(content)

    master_content = "\n\n".join(final_book_content)
    master_content = clean_markdown_artifacts(master_content)
    
    master_path = TEMP_DIR / "LIBRO_MASTER.md"
    master_path.write_text(master_content, encoding='utf-8')

    # 6. References
    logger.info("Estrazione Referenze...")
    sources_p = ai.load_prompt("sources_extractor")
    sources_list = ai.generate(sources_p, full_text[:50000]) # Limite token
    
    if sources_list:
        with open(master_path, "a", encoding="utf-8") as f:
            f.write("\n\n# References\n\n")
            f.write(sources_list)

    # 7. Sanitize & Publish
    sanitize_image_paths(master_path, TEMP_DIR)
    
    # Initialize publisher with the dynamically chosen template
    publisher = Publisher(output_dir=str(TEMP_DIR), template_path=str(actual_template_path))
    
    try:
        publisher.convert_to_typst(str(master_path))
        
        # Sanitize strings for Typst template injection
        safe_title = escape_typst_string(doc_title)
        
        # MODIFICA: Passiamo abstract vuoto al template.
        # L'abstract è ora inserito direttamente nel testo (markdown) come "Capitolo 0",
        # rendendolo modificabile dall'utente nel file sorgente.
        pdf_temp = publisher.compile_pdf(title=safe_title, abstract="")
        
        final_path = finalize_project_folder(doc_title, pdf_temp, TEMP_DIR)
        logger.info(f"✅ PROCESSO COMPLETATO: {final_path}")
        return True
        
    except Exception as e:
        logger.error(f"Errore Pubblicazione Finale: {e}")
        return False


def cleanup_temp():
    """Svuota completamente la cartella temporanea e rimuove bible/style precedenti."""
    if TEMP_DIR.exists():
        shutil.rmtree(TEMP_DIR)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    # Ricrea anche la cartella media che serve a Pandoc
    (TEMP_DIR / "media").mkdir(exist_ok=True)

    # IMPORTANTE: Rimuovi la bible del documento precedente per evitare contaminazione
    if PROJECT_BIBLE_PATH.exists():
        PROJECT_BIBLE_PATH.unlink()
        logger.info("Bible del documento precedente rimossa per evitare contaminazione.")

def main():
    logger.info("=== GREG 3.0: Optimized Core ===")
    
    # 1. Check Dependencies
    missing_deps = check_system_dependencies()
    if missing_deps:
        logger.critical(f"STRUMENTI MANCANTI: {', '.join(missing_deps)}")
        logger.critical("Installa Pandoc e Typst per continuare.")
        sys.exit(1)

    # 2. Check Environment
    load_dotenv()
    # Supporto sia per chiave singola che lista multipla
    api_keys = os.getenv("GEMINI_API_KEYS")
    if not api_keys:
        api_keys = os.getenv("GEMINI_API_KEY")
        
    if not api_keys:
        logger.critical("GEMINI_API_KEYS (o GEMINI_API_KEY) mancante nel file .env.")
        sys.exit(1)

    # 3. Init Components
    try:
        # Usa config.py per le directory
        from meccanismo.core.config import ensure_dirs
        ensure_dirs()
        
        ai = AIClient(api_keys)
        ingestor = DocumentIngestor()
        splitter = ChapterSplitter(temp_dir=str(TEMP_DIR))
        # Publisher is initialized later in process_single_document
        
    except Exception as e:
        logger.critical(f"Errore inizializzazione componenti: {e}")
        sys.exit(1)

    # 4. Main Loop
    while True:
        input_file = ingestor.find_input_file()
        if not input_file:
            logger.info("Nessun file in input/. In attesa...")
            break 
        
        logger.info(f"Trovato file: {input_file.name}")
        
        # PULIZIA AUTOMATICA PRE-LAVORO
        logger.info("Pulizia area di lavoro temporanea...")
        cleanup_temp()
        
        success = process_single_document(input_file, ai, ingestor, splitter) # Removed publisher here
        
        if success:
            # Archiviazione
            dest_path = PROCESSED_DIR / input_file.name
            if dest_path.exists():
                timestamp = int(time.time())
                dest_path = PROCESSED_DIR / f"{input_file.stem}_{timestamp}{input_file.suffix}"
            
            shutil.move(str(input_file), str(dest_path))
            logger.info(f"Archiviato in: {dest_path}")
            
            # Cleanup Finale (opzionale, ma buona prassi)
            cleanup_temp()
        else:
            logger.error(f"Fallimento su file {input_file.name}. Stop.")
            break

if __name__ == "__main__":
    main()