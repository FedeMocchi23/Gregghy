import os
import re
import logging
from dataclasses import dataclass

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

    def split_markdown(self, input_path):
        """
        Legge il markdown intero e lo divide in capitoli basandosi su H2 (##).
        Ritorna una lista di oggetti Chapter.
        """
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"File non trovato: {input_path}")

        with open(input_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Regex per trovare i capitoli (H2)
        # Split mantiene il separatore se usiamo le parentesi di cattura
        parts = re.split(r'(^##\s.*)', content, flags=re.MULTILINE)

        chapters = []
        chapter_count = 0
        
        # Gestione Intro (contenuto prima del primo H2)
        if parts[0].strip():
            chapter_count += 1
            filename = self._save_chapter(0, "Introduction", parts[0])
            chapters.append(Chapter(0, "Introduction", filename, parts[0]))

        # Loop sulle parti (titolo + contenuto)
        # parts[1] = "## Titolo", parts[2] = "Contenuto..."
        for i in range(1, len(parts), 2):
            header = parts[i].strip()
            body = parts[i+1] if i+1 < len(parts) else ""
            
            title = header.replace("##", "").strip()
            full_text = header + "\n" + body
            
            chapter_count += 1
            filename = self._save_chapter(chapter_count, title, full_text)
            
            chapters.append(Chapter(
                id=chapter_count,
                title=title,
                filename=filename,
                content_raw=full_text
            ))

        logger.info(f"Documento diviso in {len(chapters)} capitoli.")
        return chapters

    def _save_chapter(self, index, title, content):
        """Salva il capitolo singolo su disco."""
        safe_title = re.sub(r'[^\w\s-]', '', title).strip().replace(' ', '_')
        safe_title = safe_title[:50] # Limite lunghezza
        filename = f"{index:02d}_{safe_title}.md"
        filepath = os.path.join(self.temp_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            
        return filepath
