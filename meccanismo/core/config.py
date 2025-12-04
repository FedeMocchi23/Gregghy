import os
import logging
from pathlib import Path

# Base Paths
# Risaliamo di 3 livelli da meccanismo/core/config.py per arrivare alla root del progetto
BASE_DIR = Path(__file__).resolve().parent.parent.parent
MECCANISMO_DIR = BASE_DIR / "meccanismo"
CORE_DIR = MECCANISMO_DIR / "core"

# Data Directories
INPUT_DIR = BASE_DIR / "input"
PROCESSED_DIR = INPUT_DIR / "processed"
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = MECCANISMO_DIR / "temp"
MEDIA_DIR = TEMP_DIR / "media"

# Resource Directories
PROMPTS_DIR = MECCANISMO_DIR / "prompts"
TEMPLATES_DIR = MECCANISMO_DIR / "templates"
STYLES_DIR = MECCANISMO_DIR / "styles"

# Single Files
PROJECT_BIBLE_PATH = MECCANISMO_DIR / "project_bible.md"
STYLE_REFERENCE_PATH = STYLES_DIR / "academic.txt"
TEMPLATE_PATH = TEMPLATES_DIR / "book_chapter.typ"

# AI Configuration
DEFAULT_MODEL = "gemini-2.0-flash-exp"
MAX_RETRIES = 6
INITIAL_WAIT_TIME = 20
MAX_WAIT_TIME = 120

# Application Settings
PARALLEL_WORKERS = 1  # Numero max di capitoli processati in parallelo
MIN_CHAPTER_WORDS = 500  # Soglia minima parole per capitolo (capitoli più brevi vengono accorpati)
LOG_LEVEL = logging.INFO
LOG_FORMAT = '%(asctime)s - %(levelname)s - %(message)s'
DATE_FORMAT = '%H:%M:%S'

def ensure_dirs():
    """Crea tutte le directory necessarie se non esistono."""
    dirs = [TEMP_DIR, OUTPUT_DIR, INPUT_DIR, PROCESSED_DIR]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
