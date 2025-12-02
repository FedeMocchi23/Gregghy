import os
import re
import logging
from dataclasses import dataclass
from meccanismo.core.config import MIN_CHAPTER_WORDS

logger = logging.getLogger("GREG_SPLITTER")

@dataclass
class Chapter:
    id: int
    title: str
    filename: str
    content_raw: str
    status: str = "raw" # raw, draft, approved, rejected

class ChapterSplitter:
    def __init__(self, temp_dir="temp"):
        self.temp_dir = temp_dir

    def split_markdown(self, input_path, manual_titles=None):
        """
        Divide il markdown in capitoli.
        Se manual_titles è fornito, usa quei titoli come separatori esatti.
        Altrimenti usa la strategia automatica.
        """
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"File non trovato: {input_path}")

        with open(input_path, 'r', encoding='utf-8') as f:
            content = f.read()

        if manual_titles and len(manual_titles) > 0:
            return self._split_by_manual_titles(content, manual_titles)

        # --- STRATEGIA AUTOMATICA (Fallback) ---
        parts = []
        separator_used = "Word SmallCaps Pattern"

        # PRIORITÀ 1: Pattern Word MAIUSCOLI (titoli arancioni grandi da Word)
        # Pattern Word per CAPITOLI: [TESTO MAIUSCOLO]{.smallcaps} (con o senza grassetto)
        # Match solo se il testo è prevalentemente MAIUSCOLO (macro-capitoli)
        # Ignora i minuscoli che sono sottosezioni
        word_pattern = r'(^(?:\*\*)?\[([A-Z][A-Z\s\',\.]{10,})\]\{\.smallcaps\}(?:\*\*)?$)'
        parts = re.split(word_pattern, content, flags=re.MULTILINE)

        # Rimuovi i gruppi di cattura extra dalla regex (gruppo 2)
        if len(parts) > 5:
            # Rimuovi ogni terzo elemento (gruppo di cattura extra)
            parts = [parts[i] for i in range(len(parts)) if i % 3 != 2]
            logger.info(f"Trovati titoli Word MAIUSCOLI pattern.")

        # PRIORITÀ 2: Se Word pattern ha fallito, prova H1 brevi
        if len(parts) < 5:
            logger.warning("Pattern Word insufficienti. Provo H1 brevi (<100 char)...")
            # Header veri sono corti (<100 caratteri), paragrafi sono lunghi
            regex = r'(^#\s+.{3,100}$)'
            parts = re.split(regex, content, flags=re.MULTILINE)
            separator_used = "H1 Headers Only"

        # PRIORITÀ 3: Se anche H1 fallisce, prova H2 standard
        if len(parts) < 5:
            logger.warning("Pattern Word insufficienti. Provo H2 standard...")
            # Regex H2
            h2_regex = r'(^##\s+.*)'
            parts = re.split(h2_regex, content, flags=re.MULTILINE)
            separator_used = "H2 Headers"

        # Ultima spiaggia: grassetto MAIUSCOLO generico
        if len(parts) < 5:
            logger.warning("H2 insufficienti. Ultima spiaggia: GRASSETTO MAIUSCOLO...")
            # Solo grassetto con testo prevalentemente MAIUSCOLO
            bold_regex = r'(^\*\*([A-Z][A-Z\s]{10,80})\*\*$)'
            parts = re.split(bold_regex, content, flags=re.MULTILINE)

            # Rimuovi gruppi di cattura extra
            if len(parts) > 5:
                parts = [parts[i] for i in range(len(parts)) if i % 3 != 2]
                separator_used = "BOLD CAPS Only"

        logger.info(f"Splitting Strategy: Separator='{separator_used}' - Parti trovate: {len(parts)}")
        
        return self._process_parts(parts)

    def _split_by_manual_titles(self, content, titles):
        """Taglia il documento usando i titoli forniti dall'utente come ancore."""
        logger.info(f"Splitting Manuale attivo su {len(titles)} titoli.")
        
        # Costruiamo una regex che cerca uno qualsiasi dei titoli
        # Escape dei titoli per evitare caratteri speciali regex
        escaped_titles = [re.escape(t.strip()) for t in titles]
        # Regex: Inizio riga (opzionale #), Titolo, fine riga
        # Accetta anche se il titolo nel testo ha dei # davanti che l'utente non ha messo
        pattern = r'(?:^#{0,3}\s*)(' + '|'.join(escaped_titles) + r')(?:\s*$)'
        
        parts = re.split(pattern, content, flags=re.MULTILINE | re.IGNORECASE)
        
        # La lista parts avrà: [Intro, Titolo1, Testo1, Titolo2, Testo2...]
        return self._process_parts(parts, manual_mode=True)

    def _process_parts(self, parts, manual_mode=False):
        """Logica comune di creazione oggetti Chapter."""
        if len(parts) < 2:
            logger.warning("⚠️ ATTENZIONE: Non sono riuscito a dividere il documento! Verrà trattato come un unico blocco.")
            parts = ["", "Documento Intero", parts[0] if len(parts)==1 else ""]

        chapters = []
        current_id = 0
        
        # Gestione Intro (tutto ciò che c'è prima del primo titolo)
        if parts[0].strip():
            filename = self._save_chapter(current_id, "Introduction", parts[0])
            chapters.append(Chapter(current_id, "Introduction", filename, parts[0]))
            current_id += 1

        # Loop parti
        for i in range(1, len(parts), 2):
            header = parts[i].strip()
            body = parts[i+1] if i+1 < len(parts) else ""
            
            full_text = f"{header}\n\n{body}"
            
            if manual_mode:
                # Se manuale, il titolo è esattamente quello che ha dato l'utente (o trovato nel testo)
                title_clean = header.replace("#", "").strip()
            else:
                # --- LOGICA AUTOMATICA: Pulizia Titoli ---
                if len(header) > 200:
                    logger.warning(f"Titolo del capitolo {current_id} ({header[:50]}...) sembra essere un paragrafo. Lo accorcio per il titolo e sposto il testo nel corpo.")
                    header_words = header.strip().split(' ')
                    title_for_chapter_obj = " ".join(header_words[:10]) + "..."
                    body = f"{header}\n\n{body}"
                    title_clean = title_for_chapter_obj
                else:
                    # Rimuovi pattern Word: **[TESTO]{.smallcaps}**
                    title_clean = re.sub(r'\*\*\[([^\]]+)\]\{\.smallcaps\}\*\*', r'\1', header)
                    # Rimuovi pattern {.smallcaps} senza grassetto
                    title_clean = re.sub(r'\[([^\]]+)\]\{\.smallcaps\}', r'\1', title_clean)
                    # Rimuovi markdown header markers
                    title_clean = re.sub(r'^#+\s*', '', title_clean)
                    # Rimuovi grassetto
                    title_clean = title_clean.replace("**", "").strip()
                    # Converti da MAIUSCOLO a Title Case per leggibilità
                    if title_clean.isupper():
                        title_clean = title_clean.title()
            
            filename = self._save_chapter(current_id, title_clean, full_text)
            
            chapters.append(Chapter(
                id=current_id,
                title=title_clean,
                filename=filename,
                content_raw=full_text
            ))
            current_id += 1

        logger.info(f"Documento diviso in {len(chapters)} capitoli grezzi.")

        # Accorpa capitoli brevi consecutivi
        chapters = self._merge_short_chapters(chapters)

        logger.info(f"Dopo accorpamento: {len(chapters)} capitoli finali.")
        return chapters

    def _merge_short_chapters(self, chapters):
        """
        Accorpa capitoli consecutivi che sono troppo brevi.
        Un capitolo è "breve" se ha meno di MIN_CHAPTER_WORDS parole.
        """
        if not chapters or len(chapters) <= 1:
            return chapters

        merged = []
        buffer = None

        for chapter in chapters:
            word_count = len(chapter.content_raw.split())

            if word_count < MIN_CHAPTER_WORDS:
                # Capitolo breve: accorpa con il buffer o inizia un nuovo buffer
                if buffer is None:
                    buffer = chapter
                else:
                    # Unisci al buffer esistente
                    buffer.content_raw = f"{buffer.content_raw}\n\n{chapter.content_raw}"
                    # Aggiorna il titolo per indicare l'accorpamento
                    buffer.title = f"{buffer.title} + {chapter.title}"
                    logger.info(f"Accorpato capitolo {chapter.id} ({word_count} parole) al precedente.")
            else:
                # Capitolo lungo abbastanza: svuota il buffer se c'è e aggiungi questo
                if buffer is not None:
                    # Verifica se il buffer accumulato è ancora troppo breve
                    buffer_words = len(buffer.content_raw.split())
                    if buffer_words < MIN_CHAPTER_WORDS:
                        # Accorpa il buffer al capitolo corrente
                        chapter.content_raw = f"{buffer.content_raw}\n\n{chapter.content_raw}"
                        chapter.title = f"{buffer.title} + {chapter.title}"
                        logger.info(f"Accorpato buffer ({buffer_words} parole) al capitolo {chapter.id}.")
                    else:
                        # Il buffer è abbastanza grande, salvalo
                        merged.append(buffer)
                    buffer = None

                merged.append(chapter)

        # Se rimane un buffer alla fine, aggiungilo
        if buffer is not None:
            buffer_words = len(buffer.content_raw.split())
            if merged:
                # Accorpalo all'ultimo capitolo
                merged[-1].content_raw = f"{merged[-1].content_raw}\n\n{buffer.content_raw}"
                merged[-1].title = f"{merged[-1].title} + {buffer.title}"
                logger.info(f"Accorpato ultimo buffer ({buffer_words} parole) all'ultimo capitolo.")
            else:
                # È l'unico capitolo, tienilo comunque
                merged.append(buffer)

        # Ricalcola gli ID
        for i, ch in enumerate(merged):
            ch.id = i
            # Aggiorna anche il filename
            safe_title = re.sub(r'[^\w\s-]', '', ch.title).strip().replace(' ', '_')
            if len(safe_title) > 50:
                safe_title = "_".join(safe_title.split("_")[:7])[:50]
            ch.filename = os.path.join(self.temp_dir, f"{i:02d}_{safe_title}.md")

        return merged

    def _save_chapter(self, index, title, content):
        """Salva il capitolo singolo su disco e restituisce il percorso completo."""
        # Pulizia Titolo Aggressiva
        # 1. Rimuove suffissi strani di pandoc tipo "smallcaps"
        title = title.replace("smallcaps", "").strip()
        # 2. Rimuove punteggiatura finale
        title = title.rstrip(".:;,")
        # 3. Normalizzazione caratteri file system
        safe_title = re.sub(r'[^\w\s-]', '', title).strip().replace(' ', '_')
        
        # 4. TRONCAMENTO: Se il titolo è una frase intera, prendiamo solo le prime 6-7 parole o 50 caratteri
        if len(safe_title) > 50:
            safe_title = "_".join(safe_title.split("_")[:7]) # Max 7 parole
            safe_title = safe_title[:50] # Hard limit caratteri
            
        filename = f"{index:02d}_{safe_title}.md"
        filepath = os.path.join(self.temp_dir, filename) # <-- Usa self.temp_dir qui!
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            
        return filepath # <-- Restituisce il percorso completo, non solo il nome del file