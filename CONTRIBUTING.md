# Contributing to GREG 3.0

Grazie per l'interesse nel contribuire a GREG! Questo documento fornisce le linee guida per contribuire al progetto.

---

## Indice

1. [Codice di Condotta](#codice-di-condotta)
2. [Come Contribuire](#come-contribuire)
3. [Setup Ambiente di Sviluppo](#setup-ambiente-di-sviluppo)
4. [Workflow Git](#workflow-git)
5. [Standard di Codice](#standard-di-codice)
6. [Testing](#testing)
7. [Aree Prioritarie](#aree-prioritarie)
8. [Processo di Review](#processo-di-review)

---

## Codice di Condotta

### I Nostri Principi

- **Rispetto**: Tratta tutti con rispetto e professionalità
- **Collaborazione**: Lavoriamo insieme per migliorare GREG
- **Apertura**: Accettiamo feedback costruttivo e nuove idee
- **Qualità**: Manteniamo standard di codice elevati

### Comportamenti Inaccettabili

- Linguaggio offensivo o discriminatorio
- Attacchi personali o trolling
- Pubblicazione di informazioni private senza consenso
- Qualsiasi comportamento non professionale

---

## Come Contribuire

### Tipi di Contributo

1. **Bug Reports**: Segnala problemi e comportamenti inattesi
2. **Feature Requests**: Proponi nuove funzionalità
3. **Code Contributions**: Implementa fix o nuove feature
4. **Documentation**: Migliora README, commenti, guide
5. **Prompt Engineering**: Ottimizza prompt AI per migliori risultati
6. **Template Typst**: Crea nuovi template PDF

### Segnalare Bug

Quando segnali un bug, includi:

- **Versione GREG**: Indica commit hash o versione
- **Sistema Operativo**: macOS/Linux/Windows + versione
- **Python Version**: `python --version`
- **Dipendenze**: `pip list`
- **Passi per Riprodurre**:
  ```
  1. Crea file input/test.docx
  2. Esegui python greg.py
  3. Osserva errore X
  ```
- **Comportamento Atteso vs Effettivo**
- **Log Rilevanti**: Output console o file log
- **Screenshot** (se applicabile)

**Template Issue**:
```markdown
## Descrizione Bug
[Descrizione chiara del problema]

## Ambiente
- OS: macOS 14.2
- Python: 3.11.5
- GREG Version: commit abc123

## Passi per Riprodurre
1. ...
2. ...

## Comportamento Atteso
[Cosa dovrebbe succedere]

## Comportamento Effettivo
[Cosa succede invece]

## Log
```
[Incolla log qui]
```

## Note Aggiuntive
[Informazioni extra]
```

### Proporre Feature

Quando proponi una feature, considera:

- **Problema Risolto**: Quale pain point risolve?
- **Use Case**: Chi beneficia e come?
- **Alternativa Esistente**: C'è un workaround attuale?
- **Impatto Architettura**: Richiede cambiamenti major?
- **Esempio Concreto**: Mostra l'uso pratico

**Template Feature Request**:
```markdown
## Descrizione Feature
[Cosa vuoi aggiungere]

## Motivazione
[Perché è utile]

## Proposta Implementazione
[Come potrebbe funzionare]

## Alternativa Considerata
[Altri approcci valutati]

## Esempio d'Uso
```python
# Codice esempio
```
```

---

## Setup Ambiente di Sviluppo

### 1. Fork e Clone

```bash
# Fork su GitHub (bottone "Fork")
git clone https://github.com/TUO_USERNAME/gregghy.git
cd Gregghy

# Aggiungi upstream remote
git remote add upstream https://github.com/ORIGINAL_OWNER/gregghy.git
```

### 2. Virtual Environment

```bash
# Crea venv
python3 -m venv venv

# Attiva
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Installa dipendenze
pip install -r requirements.txt

# Installa dipendenze dev (quando disponibili)
pip install -r requirements-dev.txt  # TODO: creare file
```

### 3. Installa Dipendenze Sistema

```bash
# macOS
brew install pandoc typst

# Linux (Ubuntu/Debian)
sudo apt install pandoc
# Typst: scarica da GitHub releases
```

### 4. Setup Configurazione

```bash
# Copia template
cp .env.example .env

# Inserisci API keys di test
nano .env
```

### 5. Verifica Setup

```bash
# Test import
python -c "from meccanismo.core.config import *; print('OK')"

# Test dipendenze
pandoc --version
typst --version

# Test API key
python meccanismo/tools/test_key.py
```

---

## Workflow Git

### Branch Naming Convention

```
feature/nome-feature    # Nuova funzionalità
bugfix/nome-bug         # Fix bug
hotfix/nome-critical    # Fix urgente per produzione
docs/nome-doc           # Solo documentazione
refactor/nome-refactor  # Refactoring senza nuove feature
test/nome-test          # Aggiunta test
```

**Esempi**:
```bash
feature/batch-processing
bugfix/image-recovery-fail
docs/prompt-best-practices
refactor/ai-client-retry-logic
```

### Workflow Standard

```bash
# 1. Aggiorna main locale
git checkout main
git pull upstream main

# 2. Crea branch feature
git checkout -b feature/my-feature

# 3. Sviluppa
# ... fai modifiche ...

# 4. Commit atomici
git add meccanismo/core/ai.py
git commit -m "feat(ai): Add streaming support for generate()"

# 5. Mantieni aggiornato con main
git fetch upstream
git rebase upstream/main

# 6. Push al tuo fork
git push origin feature/my-feature

# 7. Apri Pull Request su GitHub
```

### Commit Message Convention

Seguiamo **Conventional Commits**:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**:
- `feat`: Nuova feature
- `fix`: Bug fix
- `docs`: Solo documentazione
- `style`: Formattazione (non cambia logica)
- `refactor`: Refactoring (no nuove feature o fix)
- `test`: Aggiunta test
- `chore`: Manutenzione (es. dipendenze)

**Scope** (opzionale): `ai`, `splitter`, `publisher`, `config`, `docs`, `prompts`

**Esempi**:
```bash
feat(ai): Add retry logic with exponential backoff
fix(splitter): Handle edge case with empty chapters
docs(readme): Update installation steps for Windows
refactor(publisher): Extract template injection to separate method
test(ingestion): Add test for PDF conversion
chore(deps): Update google-generativeai to 0.8.5
```

**Body** (opzionale): Spiega *perché* e *come*, non *cosa* (il diff mostra il cosa)

**Footer** (opzionale): Issue references
```
Fixes #123
Closes #456
Relates to #789
```

**Esempio Completo**:
```
feat(ai): Add streaming support for real-time output

Implements streaming API for generate() method using Gemini's
streaming endpoint. This allows users to see AI output in real-time
during chapter processing.

- Add stream=True parameter to generate()
- Implement callback interface for chunk handling
- Update logger to show streaming progress

Closes #42
```

---

## Standard di Codice

### Style Guide Python

Seguiamo **PEP 8** con alcune eccezioni:

- **Line Length**: Max 120 caratteri (vs 79 PEP 8)
- **Quotes**: Double quotes `"` preferite per stringhe (single `'` ok per char singolo)
- **Imports**: Raggruppati in 3 blocchi (stdlib, third-party, local)

**Formatting**:
```python
# Imports
import os
import sys
from pathlib import Path

import google.generativeai as genai
from dotenv import load_dotenv

from meccanismo.core.config import BASE_DIR
from meccanismo.core.utils import clean_markdown_artifacts

# Type hints
def process_chapter(chapter: Chapter, ai: AIClient) -> Tuple[int, str, str]:
    """Process a single chapter with AI.

    Args:
        chapter: Chapter object with raw content
        ai: AIClient instance for API calls

    Returns:
        Tuple of (chapter_id, processed_content, status)

    Raises:
        APIError: If all retry attempts fail
    """
    pass
```

### Docstrings

Usiamo **Google Style Docstrings**:

```python
def function_name(param1: str, param2: int) -> bool:
    """One-line summary.

    Extended description with more details about what the function does.
    Can span multiple lines.

    Args:
        param1: Description of param1
        param2: Description of param2

    Returns:
        Description of return value

    Raises:
        ValueError: When param1 is empty
        IOError: When file not found

    Example:
        >>> function_name("test", 42)
        True
    """
    pass
```

### Naming Conventions

```python
# Variables & Functions: snake_case
chapter_count = 10
def process_document():
    pass

# Classes: PascalCase
class DocumentIngestor:
    pass

# Constants: UPPER_SNAKE_CASE
MAX_RETRIES = 6
DEFAULT_MODEL = "gemini-2.0-flash-exp"

# Private: _leading_underscore
def _internal_helper():
    pass

# File names: snake_case.py
meccanismo/core/ai_client.py
```

### Error Handling

```python
# DO: Specific exceptions
try:
    file.read()
except FileNotFoundError as e:
    logger.error(f"File not found: {e}")
    return None
except PermissionError as e:
    logger.error(f"Permission denied: {e}")
    raise

# DON'T: Bare except
try:
    file.read()
except:  # ❌ Too broad
    pass
```

### Logging

```python
import logging
logger = logging.getLogger(__name__)

# Livelli appropriati
logger.debug("Detailed info for debugging")
logger.info("General informational message")
logger.warning("Warning but recoverable")
logger.error("Error occurred but app continues")
logger.critical("Critical error, app may crash")

# Format con f-strings
logger.info(f"Processing chapter {chapter.id}: {chapter.title}")

# NO print() diretto (usa logger)
print("Debug")  # ❌ Non usare
logger.debug("Debug")  # ✅ Corretto
```

---

## Testing

### Test Structure (TODO)

```
tests/
├── unit/
│   ├── test_splitter.py
│   ├── test_ai_client.py
│   └── test_utils.py
├── integration/
│   ├── test_full_pipeline.py
│   └── test_publisher.py
└── fixtures/
    ├── sample.docx
    ├── sample.pdf
    └── expected_output.md
```

### Scrivere Test

```python
import pytest
from meccanismo.core.splitter import ChapterSplitter

def test_split_by_h1_headers():
    """Test splitting markdown by H1 headers."""
    splitter = ChapterSplitter(temp_dir="/tmp/test")
    content = """
# Chapter 1
Content 1

# Chapter 2
Content 2
"""
    chapters = splitter.split_markdown_content(content)

    assert len(chapters) == 2
    assert chapters[0].title == "Chapter 1"
    assert "Content 1" in chapters[0].content_raw

def test_split_short_chapters_merged():
    """Test that short chapters are merged."""
    splitter = ChapterSplitter(temp_dir="/tmp/test")
    # ... test merge logic
```

### Running Tests (quando disponibili)

```bash
# Tutti i test
pytest

# Test specifico
pytest tests/unit/test_splitter.py

# Con coverage
pytest --cov=meccanismo tests/

# Verbose
pytest -v
```

---

## Aree Prioritarie

### 1. Test Coverage (ALTA PRIORITÀ)

**Attuale**: ~0% coverage
**Target**: >70% coverage

**Tasks**:
- [ ] Creare test per `ChapterSplitter`
- [ ] Creare test per `AIClient` (mock API)
- [ ] Creare test per `Publisher`
- [ ] Creare integration test pipeline completa
- [ ] Setup CI/CD con GitHub Actions

### 2. Batch Processing

**Problema**: GREG processa un file alla volta
**Soluzione**: Implementare coda documenti

**Tasks**:
- [ ] Design queue architecture (SQLite? Redis?)
- [ ] Implementare document queue manager
- [ ] Progress tracking per job
- [ ] Web API per submit/status

### 3. Streaming Output

**Problema**: Nessuna visibilità real-time su AI generation
**Soluzione**: Streaming API con callback

**Tasks**:
- [ ] Usare Gemini streaming endpoint
- [ ] Implementare callback interface
- [ ] Update UI/log in real-time

### 4. Prompt Engineering

**Problema**: Ghostwriter produce occasionalmente allucinazioni
**Soluzione**: Prompt iteration e testing

**Tasks**:
- [ ] Creare dataset test (input/expected output)
- [ ] Iterare prompt con A/B testing
- [ ] Documentare prompt best practices

### 5. Web UI

**Problema**: CLI-only non user-friendly per non-dev
**Soluzione**: Web interface per upload/monitoring

**Stack Proposto**: Flask/FastAPI + React/Vue
**Tasks**:
- [ ] Design UI mockup
- [ ] Backend API (FastAPI)
- [ ] Frontend (React)
- [ ] Deploy con Docker

### 6. Multi-Provider AI

**Problema**: Lock-in su Google Gemini
**Soluzione**: Abstract AI interface per multi-provider

**Tasks**:
- [ ] Design abstract `AIProvider` interface
- [ ] Implementare `GeminiProvider` (refactor esistente)
- [ ] Implementare `OpenAIProvider`
- [ ] Implementare `ClaudeProvider`
- [ ] Config per scegliere provider

---

## Processo di Review

### Prima di Aprire PR

**Checklist**:
- [ ] Codice segue style guide
- [ ] Test passano (quando disponibili)
- [ ] Documentazione aggiornata
- [ ] Commit messages seguono convention
- [ ] Branch aggiornato con main (`git rebase upstream/main`)
- [ ] No file segreti committati (.env)

### Template Pull Request

```markdown
## Descrizione
[Cosa fa questa PR]

## Tipo di Change
- [ ] Bug fix (non-breaking)
- [ ] Nuova feature (non-breaking)
- [ ] Breaking change
- [ ] Documentazione

## Motivazione e Contesto
[Perché serve questa change]

## Come è stata testata?
[Descrivi test effettuati]

## Screenshot (se applicabile)
[Aggiungi screenshot]

## Checklist
- [ ] Codice segue style guide
- [ ] Self-review effettuato
- [ ] Commenti aggiunti dove necessario
- [ ] Documentazione aggiornata
- [ ] No warning generati
- [ ] Test aggiunti/aggiornati
```

### Review Process

1. **Automated Checks** (quando CI/CD attivo):
   - Lint (flake8)
   - Type check (mypy)
   - Test suite
   - Coverage report

2. **Manual Review**:
   - Code quality
   - Architettura
   - Performance implications
   - Security concerns

3. **Feedback**:
   - Commenti costruttivi
   - Suggerimenti specifici
   - Approvazione finale

4. **Merge**:
   - Squash & merge per PR semplici
   - Rebase & merge per PR complesse

---

## Risorse Utili

### Documentazione Tecnica

- [Google Gemini API Docs](https://ai.google.dev/docs)
- [Pandoc Manual](https://pandoc.org/MANUAL.html)
- [Typst Documentation](https://typst.app/docs)
- [PEP 8 Style Guide](https://pep8.org/)

### Tool Raccomandati

- **Editor**: VSCode con Python extension
- **Linting**: `flake8`, `pylint`
- **Formatting**: `black` (line-length 120)
- **Type Checking**: `mypy`
- **Testing**: `pytest`

### Setup VSCode

`.vscode/settings.json`:
```json
{
  "python.linting.enabled": true,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "python.formatting.blackArgs": ["--line-length", "120"],
  "editor.formatOnSave": true,
  "python.testing.pytestEnabled": true
}
```

---

## Domande?

- **Discussioni Generali**: [GitHub Discussions](#) (TODO)
- **Bug/Feature**: [GitHub Issues](#)
- **Chat**: [Discord Server](#) (TODO)
- **Email**: federico.mocchi@example.com (sostituire con email vera)

---

## Licenza

Contribuendo a GREG, accetti che i tuoi contributi siano licenziati sotto la MIT License.

---

Grazie per contribuire a GREG! 🚀
