# Changelog

Tutte le modifiche notevoli a GREG saranno documentate in questo file.

Il formato è basato su [Keep a Changelog](https://keepachangelog.com/it/1.0.0/),
e questo progetto aderisce al [Semantic Versioning](https://semver.org/lang/it/).

---

## [3.0.1] - 2025-12-02

### Added
- **Documentazione completa** (`README.md`): 700+ righe con architettura dettagliata, flusso elaborazione, troubleshooting
- **Linee guida contribuzione** (`CONTRIBUTING.md`): Standard codice, workflow Git, processo review
- **Esempi Style Reference** (`examples/style_references/`):
  - `academic_style.txt`: Stile accademico formale
  - `journalistic_style.txt`: Stile divulgativo Wired-like
  - `business_executive.txt`: Stile executive summary
  - `narrative_storytelling.txt`: Stile narrativo/storytelling
- **Guida esempi** (`examples/README.md`): Come usare e creare style reference personalizzati
- **Changelog** (`CHANGELOG.md`): Questo file per tracciare modifiche

### Fixed
- **publisher.py:90-93**: Aggiunto `return None` esplicito su errori Typst compilation
  - Risolve warning su missing return statement
  - Migliora error handling in caso di fallimento compilazione

### Changed
- **requirements.txt**: Specificate versioni minime dipendenze con commenti esplicativi
  - `google-generativeai>=0.8.0`
  - `python-dotenv>=1.0.0`
  - `pyyaml>=6.0`
- **.gitignore**: Espanso per includere:
  - Python environments (`venv/`, `env/`, `*.egg-info/`)
  - Testing artifacts (`.pytest_cache/`, `.coverage`)
  - Log files (`*.log`, `greg.log`)
  - Auto-generated files (`meccanismo/project_bible.md`)
  - File typo (`.envy`)

### Removed
- **File `.envy`**: Rimosso file duplicato/typo (usare solo `.env`)

---

## [3.0.0] - 2025-12-01

### Added
- Primo rilascio pubblico GREG 3.0
- Architettura refactorizzata con moduli separati:
  - `meccanismo/core/config.py`: Configurazione centralizzata
  - `meccanismo/core/ingestion.py`: Conversione formati
  - `meccanismo/core/splitter.py`: Smart chapter splitting
  - `meccanismo/core/ai.py`: Client Gemini con key rotation
  - `meccanismo/core/publisher.py`: Compilazione Typst
  - `meccanismo/core/utils.py`: Utility functions
- Sistema Two-Pass AI (Ghostwriter + Reviewer)
- Key rotation automatica per gestione rate limits
- Abstract generation con campionamento intelligente (inizio/centro/fine)
- Image recovery automatico (recupera immagini cancellate da AI)
- Template Typst professionale (`elsearticle` style)
- Batch processing via pausa forzata 20s tra capitoli
- Fallback graceful con file `_NEEDS_REVIEW.md`
- Tool ausiliari:
  - `meccanismo/tools/republish_markdown.py`: Ricompila MD esistente
  - `meccanismo/tools/test_key.py`: Test API keys
  - `meccanismo/tools/debug_models.py`: Lista modelli disponibili

### Changed
- Migrato da script monolitico a architettura modulare
- Switched da modello Gemini 1.5 a 2.0 Flash Experimental (default)
- Rate limit strategy: da simple retry a key rotation + exponential backoff
- Chapter splitting: da single-strategy a multi-level fallback

### Deprecated
- `meccanismo/legacy_docs/`: Codice legacy (non più usato)

### Security
- `.env` file per API keys (mai committare in repository)
- `.gitignore` configurato per escludere secrets

---

## [2.x] - 2024

Versioni precedenti non documentate (codice pre-refactoring).

---

## Guida Versioning

**MAJOR.MINOR.PATCH**

- **MAJOR**: Breaking changes (API incompatibile)
- **MINOR**: Nuove feature (backward compatible)
- **PATCH**: Bug fix (backward compatible)

**Esempi**:
- `3.0.0 → 3.0.1`: Bug fix (safe upgrade)
- `3.0.1 → 3.1.0`: Nuova feature, no breaking changes (safe upgrade)
- `3.1.0 → 4.0.0`: Breaking change (review migration guide)

---

## Link Utili

- [Repository GitHub](https://github.com/OWNER/gregghy)
- [Issues](https://github.com/OWNER/gregghy/issues)
- [Pull Requests](https://github.com/OWNER/gregghy/pulls)
- [Releases](https://github.com/OWNER/gregghy/releases)
