import re
import os
import shutil
import logging
from pathlib import Path

logger = logging.getLogger("GREG_UTILS")

def check_system_dependencies():
    """
    Verifica che i tool CLI necessari (pandoc, typst) siano installati e nel PATH.
    Restituisce una lista di tool mancanti.
    """
    missing = []
    if not shutil.which("pandoc"):
        missing.append("pandoc")
    if not shutil.which("typst"):
        missing.append("typst")
    return missing

def clean_markdown_artifacts(text):
    """Rimuove artefatti comuni dell'AI e intestazioni indesiderate."""
    # Rimuove separatori orizzontali eccessivi
    text = re.sub(r'^\s*[\*\-_]{3,}\s*$', '', text, flags=re.MULTILINE)
    # Rimuove titoli di indice/sommario che l'AI tende a reinserire (tollerando spazi iniziali)
    text = re.sub(r'^\s*#+\s*(INDICE(\s+COMPLETO)?|SOMMARIO|TABLE OF CONTENTS)\s*$', '', text, flags=re.MULTILINE|re.IGNORECASE)
    return text.strip()

def get_title_from_filename(filepath):
    """Estrae un titolo leggibile dal nome del file."""
    filename = os.path.basename(filepath)
    name_no_ext = os.path.splitext(filename)[0]
    clean_title = name_no_ext.replace("_", " ").replace("-", " ")
    return clean_title.title()

def recover_lost_images(original_text, new_text):
    """
    Controlla se l'AI ha cancellato delle immagini rispetto al testo originale
    e le appende alla fine del nuovo testo per non perderle.
    """
    # Regex standard markdown: ![alt](path)
    img_pattern = r'!\[.*?\]\(.*?\)'
    
    original_imgs = re.findall(img_pattern, original_text)
    new_imgs = re.findall(img_pattern, new_text)
    
    # Estraiamo solo i path per il confronto: (path)
    def extract_paths(img_list):
        paths = []
        for img in img_list:
            m = re.search(r'\((.*?)\)', img)
            if m:
                paths.append(m.group(1))
        return paths

    orig_paths = extract_paths(original_imgs)
    new_paths = extract_paths(new_imgs)
    
    # Troviamo i path mancanti
    missing_paths = [p for p in orig_paths if p not in new_paths]
    
    if not missing_paths:
        return new_text
        
    logger.warning(f"Recuperate {len(missing_paths)} immagini cancellate dall'AI.")
    
    recovery_block = "\n\n> **Figure e Grafici di Riferimento (Recuperati):**\n\n"
    for path in missing_paths:
        # Cerchiamo il tag completo originale per mantenere l'alt text
        original_tag = next((tag for tag in original_imgs if path in tag), f"![](path)")
        recovery_block += f"{original_tag}\n\n"
        
    return new_text + recovery_block

def sanitize_image_paths(md_path, media_root):
    """
    Verifica che le immagini citate nel Markdown esistano fisicamente.
    Se non esistono, sostituisce il tag immagine con un placeholder testuale.
    
    Args:
        md_path (Path or str): Path del file markdown da controllare.
        media_root (Path or str): Cartella radice dove cercare i media (es. temp_dir).
    """
    path_obj = Path(md_path)
    if not path_obj.exists():
        return

    with open(path_obj, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Regex per trovare immagini: ![alt](path) -> Group 1: full tag, Group 2: path
    img_pattern = r'(!\[.*?\]\((.*?)\))'
    
    matches = re.findall(img_pattern, content)
    
    modified = False
    for full_tag, img_rel_path in matches:
        clean_path = img_rel_path.strip()
        
        # Costruiamo il path assoluto per la verifica
        # Assumiamo che i path nel md siano relativi alla root del progetto temporaneo
        abs_path = Path(media_root) / clean_path
        
        if not abs_path.exists():
            logger.warning(f"Immagine mancante rimossa dal testo: {clean_path}")
            placeholder = f"> **[Immagine Mancante: {os.path.basename(clean_path)}]**"
            content = content.replace(full_tag, placeholder)
            modified = True
            
    if modified:
        with open(path_obj, 'w', encoding='utf-8') as f:
            f.write(content)

def strip_markdown_formatting(text):
    """
    Rimuove la formattazione markdown da una stringa, mantenendo solo il testo.
    Utile per abstract e metadati che verranno inseriti in template.
    """
    if not text:
        return ""

    # Rimuovi bold/italic
    text = re.sub(r'\*\*\*(.+?)\*\*\*', r'\1', text)  # Bold + italic ***testo***
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)      # Bold **testo**
    text = re.sub(r'\*(.+?)\*', r'\1', text)          # Italic *testo*
    text = re.sub(r'___(.+?)___', r'\1', text)        # Bold + italic ___testo___
    text = re.sub(r'__(.+?)__', r'\1', text)          # Bold __testo__
    text = re.sub(r'_(.+?)_', r'\1', text)            # Italic _testo_

    # Rimuovi links [text](url)
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)

    # Rimuovi inline code `code`
    text = re.sub(r'`([^`]+)`', r'\1', text)

    # Rimuovi blocchi codice
    text = text.replace("```", "")

    # Rimuovi header markers
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)

    return text

def escape_typst_string(text):
    """
    Esegue l'escape dei caratteri speciali di Typst all'interno di una stringa
    che verrà iniettata in un template Typst.

    IMPORTANTE: Rimuove prima la formattazione markdown per evitare artefatti.

    Caratteri da gestire: \ $ " # [ ] ` @ *
    """
    if not text:
        return ""

    # 1. Prima rimuovi la formattazione markdown
    text = strip_markdown_formatting(text)

    # 2. L'ordine è importante: prima il backslash!
    replacements = {
        '\\': '\\\\',  # Escape backslash itself
        '`': '\\`',    # Backtick (fondamentale!)
        '$': '\\$',
        '"': '\\"',
        '#': '\\#',
        '[': '\\[',
        ']': '\\]',
        '*': '\\*',
        '@': '\\@'     # Citazioni Typst
    }

    for char, replacement in replacements.items():
        text = text.replace(char, replacement)

    return text
