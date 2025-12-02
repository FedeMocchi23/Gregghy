# GREG 3.0 - Generative Rewriting Engine for Ghostwriting

**GREG** è un sistema automatizzato di pubblicazione editoriale basato su AI che trasforma documenti grezzi in libri professionali formattati, applicando style transfer e quality control multi-pass.

---

## Indice

1. [Panoramica e Obiettivo](#panoramica-e-obiettivo)
2. [Architettura del Sistema](#architettura-del-sistema)
3. [Decisioni Architetturali Chiave](#decisioni-architetturali-chiave)
4. [Flusso di Elaborazione Dettagliato](#flusso-di-elaborazione-dettagliato)
5. [Componenti del Sistema](#componenti-del-sistema)
6. [Gestione File e Directory](#gestione-file-e-directory)
7. [Formati Supportati](#formati-supportati)
8. [Configurazione](#configurazione)
9. [Installazione](#installazione)
10. [Utilizzo](#utilizzo)
11. [Limitazioni e Problemi Noti](#limitazioni-e-problemi-noti)
12. [Troubleshooting](#troubleshooting)

---

## Panoramica e Obiettivo

### Obiettivo Principale

GREG 3.0 è progettato per automatizzare la trasformazione di manoscritti grezzi (PDF, DOCX, ODT, HTML, Markdown) in pubblicazioni editoriali professionali attraverso:

1. **Style Transfer AI-Powered**: Riscrittura intelligente che imita perfettamente uno stile di riferimento fornito dall'utente
2. **Quality Control Multi-Pass**: Sistema a doppio agente (Ghostwriter + Reviewer) per garantire qualità editoriale
3. **Automatic Chapter Management**: Splitting intelligente dei capitoli con accorpamento automatico di sezioni brevi
4. **Professional PDF Output**: Generazione PDF finale con template Typst professionale
5. **Metadata Extraction**: Generazione automatica di abstract dettagliati (1200-1800 parole) e metadati

### Caso d'Uso Ideale

- Trasformare lunghi report tecnici in saggi divulgativi con stile uniforme
- Riscrivere ebook/whitepaper mantenendo contenuto ma cambiando stile narrativo
- Preparare manoscritti per pubblicazione con formattazione professionale automatica
- Applicare uno stile editoriale consistente a documenti multi-autore

### Cosa NON Fa

- Non genera contenuto da zero (richiede un documento di input)
- Non traduce (mantiene la lingua originale)
- Non fa fact-checking esterno (si basa sul contenuto fornito)

---

## Architettura del Sistema

### Design Pattern: Pipeline Multi-Stage

GREG segue un'architettura modulare a pipeline con separazione netta delle responsabilità:

```
INPUT LAYER         PROCESSING LAYER              OUTPUT LAYER
┌──────────┐       ┌────────────────┐           ┌──────────┐
│ Document │──────▶│  Ingestion     │──────────▶│          │
│ (Various)│       │  (Pandoc)      │           │          │
└──────────┘       └────────────────┘           │          │
                            │                   │          │
                            ▼                   │          │
                   ┌────────────────┐           │          │
                   │  Splitting     │───────────▶│  Final   │
                   │  (Smart Ch.)   │           │  Project │
                   └────────────────┘           │  Folder  │
                            │                   │          │
                            ▼                   │  - PDF   │
                   ┌────────────────┐           │  - MD    │
                   │  AI Processing │───────────▶│  - Media │
                   │ (Gemini APIs)  │           │          │
                   └────────────────┘           └──────────┘
                            │
                            ▼
                   ┌────────────────┐
                   │  Publishing    │
                   │  (Typst)       │
                   └────────────────┘
```

### Componenti Core (meccanismo/core/)

1. **config.py**: Configurazione centralizzata (paths, settings, constants)
2. **ingestion.py**: Conversione formati → Markdown
3. **splitter.py**: Divisione intelligente in capitoli
4. **ai.py**: Client Gemini con key rotation e retry logic
5. **publisher.py**: Conversione MD→Typst e compilazione PDF
6. **utils.py**: Utilities (sanitization, image recovery, escaping)

### Modello di Esecuzione

- **Single-threaded main loop** con **multi-threaded chapter processing**
- Elaborazione parallela configurabile (default: 1 worker per evitare rate limits)
- Pausa di 20 secondi tra capitoli per rispettare rate limits API
- Automatic key rotation su errori 429/403

---

## Decisioni Architetturali Chiave

### 1. Perché Google Gemini (invece di OpenAI/Claude/Ollama)?

**Decisione**: Uso esclusivo di Google Generative AI (Gemini 2.0 Flash Experimental)

**Motivazioni**:
- **Context Window Gigante**: 1M+ token, permette di processare interi capitoli senza chunking
- **Costo/Performance**: Gemini Flash è ottimizzato per high-throughput a costo contenuto
- **Quota Multipla**: Sistema di key rotation permette di scalare facilmente aggiungendo chiavi
- **Safety Settings**: Controlli granulari per contenuti tecnici/accademici

**Trade-off Accettato**:
- Dipendenza da un singolo provider (mitigato da key rotation)
- Rate limits stringenti (gestiti con pause forzate e retry exponential backoff)

### 2. Perché Typst (invece di LaTeX)?

**Decisione**: Utilizzo di Typst come motore di typesetting

**Motivazioni**:
- **Velocità Compilazione**: 10-100x più veloce di LaTeX
- **Sintassi Moderna**: Più leggibile e debuggabile
- **Errori Chiari**: Messaggi di errore comprensibili vs LaTeX
- **Template Pronti**: `@preview/elsearticle` fornisce layout accademico professionale
- **Installazione Semplice**: Un singolo binario vs TeX Live (~5GB)

**Trade-off Accettato**:
- Ecosistema meno maturo di LaTeX
- Meno template disponibili (compensato con template custom)

### 3. Perché Two-Pass AI (Ghostwriter + Reviewer)?

**Decisione**: Doppio passaggio AI invece di single-shot generation

**Motivazioni**:
- **Quality Gate**: Il Reviewer applica criteri oggettivi (stile, logica, presenza link markdown)
- **Iterative Refinement**: Max 3 tentativi di correzione per capitolo
- **Style Enforcement**: Il Reviewer confronta con lo Style Reference per assicurare consistenza
- **Fallback Graceful**: Se tutte le revisioni falliscono, salva comunque l'ultima bozza con flag `_NEEDS_REVIEW.md`

**Trade-off Accettato**:
- Costo API 2x per capitolo (mitigato da context reuse)
- Tempo elaborazione aumentato (compensato da parallelizzazione)

### 4. Perché Chapter Splitting Strategy Multi-Level?

**Decisione**: Sistema di fallback a cascata per riconoscimento titoli

**Motivazioni**:
- **Robustezza**: Documenti diversi usano convenzioni diverse (Word styles, H1, H2, bold caps)
- **Priorità Intelligente**: Testa pattern specifici (Word SmallCaps) prima di fallback generici
- **Auto-merging**: Capitoli <500 parole vengono accorpati automaticamente per evitare frammentazione

**Strategia di Fallback** (in ordine):
1. Word MAIUSCOLI pattern: `[TITOLO]{.smallcaps}` (da esportazioni Word)
2. H1 brevi (<100 caratteri)
3. H2 standard
4. GRASSETTO MAIUSCOLO generico

**Trade-off Accettato**:
- Potrebbe fallire su documenti con formattazione inconsistente
- Richiede mantenimento di regex complesse

### 5. Perché Key Rotation invece di Queuing?

**Decisione**: Rotazione immediata delle chiavi API su rate limit

**Motivazioni**:
- **Zero Downtime**: Switch istantaneo tra chiavi invece di attendere retry timeout
- **Scalabilità Orizzontale**: Aggiungere quota = aggiungere chiavi al `.env`
- **Thread-Safe**: Implementato con lock per gestione concorrente

**Implementazione** (meccanismo/core/ai.py:19-51):
```python
class KeyManager:
    def rotate(self):
        with self._lock:
            self.current_index = (self.current_index + 1) % self.total_keys
            self._configure_current()
```

**Trade-off Accettato**:
- Gestione complessa delle chiavi (risolta con classe dedicata)
- Possibile rate limit su tutte le chiavi contemporaneamente (raro con 3+ chiavi)

---

## Flusso di Elaborazione Dettagliato

### Fase 0: Setup e Verifica

1. **Dependency Check** (greg.py:351-355)
   - Verifica presenza Pandoc e Typst nel PATH
   - Fallisce immediatamente se mancanti (exit code 1)

2. **Environment Loading** (greg.py:358-366)
   - Carica `.env` con `python-dotenv`
   - Supporta sia `GEMINI_API_KEYS` (CSV) che `GEMINI_API_KEY` (singola)
   - Fallisce se nessuna chiave trovata

3. **Directory Initialization** (greg.py:369-381)
   - Crea directory necessarie: `input/`, `output/`, `meccanismo/temp/`
   - Inizializza componenti (AIClient, Ingestor, Splitter, Publisher)

### Fase 1: Ingestion (Conversione Formato)

**File**: meccanismo/core/ingestion.py

**Input**: Primo file trovato in `input/` (.docx, .pdf, .odt, .html, .md)

**Processo**:

1. **Find Input File** (ingestion.py:15-26)
   - Scansione `input/` con supporto case-insensitive
   - Ritorna primo file con estensione supportata

2. **Conversione Pandoc** (ingestion.py:28-88)
   - **Se .md**: Copia diretta (no conversione)
   - **Altrimenti**: Esegue Pandoc con parametri:
     ```bash
     pandoc input.docx \
       -f docx \
       -t markdown \
       --extract-media meccanismo/temp \
       --wrap=none \
       -o meccanismo/temp/raw_manuscript.md
     ```

3. **Image Path Fixing** (ingestion.py:73-80)
   - Regex per normalizzare path immagini: `.../temp/media/img.png` → `media/img.png`
   - Garantisce portabilità dei path

**Output**: `meccanismo/temp/raw_manuscript.md` + cartella `media/` con immagini estratte

### Fase 2: Metadata Extraction

**File**: greg.py:184-234

**Strategia di Campionamento Intelligente**:

```python
if doc_length <= 60000:
    sampled_text = full_text  # Documento breve: usa tutto
else:
    # Documento lungo: campiona inizio + centro + fine
    start_chunk = full_text[:30000]
    mid_chunk = full_text[mid_start:mid_end]  # ±15k dal centro
    end_chunk = full_text[-30000:]
```

**Perché Campionamento?**
- Gemini ha 1M token ma il metadata extractor beneficia di visione "olistica"
- Campionare inizio/centro/fine assicura abstract completo (non solo intro)

**Processo**:

1. Campiona testo (strategia sopra)
2. Chiama AI con prompt `metadata_extractor.txt`
3. Richiede abstract 1200-1800 parole
4. Parse risposta e salva in `meccanismo/temp/abstract.md`

**Generazione Project Bible** (se non esiste):
- Usa primi 30k caratteri del documento
- Genera con prompt `bible_extractor.txt`
- Salva in `meccanismo/project_bible.md` (riutilizzabile per documenti futuri)

### Fase 3: Chapter Splitting

**File**: meccanismo/core/splitter.py

**Input**: `raw_manuscript.md`

**Algoritmo Multi-Strategy** (splitter.py:36-83):

```
1. Tentativo PRIORITÀ 1: Word SmallCaps Pattern
   Regex: r'^\[([A-Z][A-Z\s\',\.]{10,})\]\{\.smallcaps\}$'
   └─ Se trovati <5 match → Vai a PRIORITÀ 2

2. Tentativo PRIORITÀ 2: H1 Headers (<100 char)
   Regex: r'^#\s+.{3,100}$'
   └─ Se trovati <5 match → Vai a PRIORITÀ 3

3. Tentativo PRIORITÀ 3: H2 Standard
   Regex: r'^##\s+.*'
   └─ Se trovati <5 match → Vai a ULTIMA SPIAGGIA

4. ULTIMA SPIAGGIA: Bold CAPS
   Regex: r'^\*\*([A-Z][A-Z\s]{10,80})\*\*$'
```

**Post-Processing**:

1. **Title Cleaning** (splitter.py:128-145)
   - Rimuove pattern `{.smallcaps}`, `**`, `#`
   - Converte MAIUSCOLO → Title Case
   - Tronca titoli lunghi (max 50 caratteri)

2. **Chapter Merging** (splitter.py:165-227)
   - Accorpa capitoli consecutivi <500 parole
   - Previene frammentazione eccessiva
   - Ricalcola ID progressivi

3. **File Saving** (splitter.py:229-250)
   - Salva ogni capitolo come `meccanismo/temp/00_Titolo.md`
   - Nomenclatura: `{ID:02d}_{safe_title}.md`

**Output**: Lista di oggetti `Chapter`:
```python
@dataclass
class Chapter:
    id: int
    title: str
    filename: str
    content_raw: str
    status: str  # "raw" inizialmente
```

### Fase 4: AI Processing (Two-Pass)

**File**: greg.py:44-139 (funzione `process_chapter_worker`)

**Esecuzione**: ThreadPoolExecutor con `PARALLEL_WORKERS` threads (default: 1)

**Per Ogni Capitolo**:

#### Step 1: Skip TOC Chapters
```python
skip_keywords = ["indice", "index", "sommario", "table of contents"]
if any(k in chapter.title.lower() for k in skip_keywords):
    return chapter.id, "", "SKIPPED"
```

#### Step 2: Ghostwriter Pass (Max 3 Attempts)

**Prima Bozza** (attempt 0):
```
Input Prompt:
PROJECT BIBLE: {bible_text}
STYLE REFERENCE: {style_text}
TESTO GREZZO: {chapter.content_raw}
```

**Correzioni Successive** (attempt 1-2):
```
Input Prompt (Stesso + Feedback Reviewer):
BOZZA PRECEDENTE: {draft}
CRITICA DEL REVISORE: {feedback}
ISTRUZIONE SPECIALE: Riscrivi correggendo SOLO gli errori segnalati.
```

#### Step 3: Reviewer Pass

**Per Ogni Bozza**:
```
Input Prompt:
BIBLE: {bible_text}
STYLE REFERENCE: {style_text}
BOZZA: {draft}
```

**Decisione Reviewer**:
- `APPROVATO` → Salva in `{ID}_Titolo_approved.md` e exit loop
- `RIFIUTATO` → Estrae feedback e riprova (max 3 volte)

#### Step 4: Post-Processing

**Pulizia** (greg.py:106-108):
```python
draft_cleaned = clean_markdown_artifacts(draft)  # Rimuove ---, titoli duplicati
draft_cleaned = recover_lost_images(original, draft_cleaned)  # Recupera immagini cancellate
```

**Fallback Strategy**:
- Se Ghostwriter restituisce output vuoto → Usa testo originale con marker `[AI FAILED]`
- Salva sempre in `{ID}_Titolo_NEEDS_REVIEW.md` per revisione manuale

#### Step 5: Rate Limit Protection

```python
time.sleep(20)  # Pausa forzata 20 secondi
```

**Perché 20 Secondi?**
- Gemini Free Tier: 15 RPM (Requests Per Minute)
- 20s = 3 req/min = ben sotto la soglia
- Previene cascading rate limits

### Fase 5: Assembly e References

**File**: greg.py:281-308

**Processo**:

1. **Riordino Capitoli** (greg.py:289-292)
   - Segue ordine originale ID (garantisce coerenza)
   - Skip capitoli vuoti (es. TOC skippati)

2. **Inserimento Abstract** (greg.py:286-287)
   - Abstract inserito come primo "capitolo" nel markdown
   - Seguito da `\pagebreak` per separazione

3. **Assemblaggio Master** (greg.py:294-298)
   ```python
   master_content = "\n\n".join(final_book_content)
   master_content = clean_markdown_artifacts(master_content)
   master_path.write_text(master_content)
   ```

4. **Estrazione References** (greg.py:301-308)
   - Usa prompt `sources_extractor.txt`
   - Appende sezione `# References` al master
   - Limita a primi 50k caratteri del documento originale

### Fase 6: Publishing

**File**: meccanismo/core/publisher.py

#### Step 1: Markdown → Typst

```bash
pandoc LIBRO_MASTER.md \
  -f markdown \
  -t typst \
  -o meccanismo/temp/content.typ
```

**Output**: File `content.typ` con contenuto Typst puro (senza template)

#### Step 2: Template Injection

**File**: meccanismo/templates/template.typ

```typst
#show: elsearticle.with(
  title: [TITLE_PLACEHOLDER],
  abstract: [ABSTRACT_PLACEHOLDER],
  ...
)
#include "content.typ"
```

**Sostituzione Dinamica** (publisher.py:72-73):
```python
template_content = template_content.replace("TITLE_PLACEHOLDER", escape_typst_string(title))
template_content = template_content.replace("ABSTRACT_PLACEHOLDER", "")  # Vuoto: abstract già nel MD
```

**Perché Abstract Vuoto nel Template?**
- Abstract inserito direttamente nel markdown (Fase 5)
- Permette editing facile del file sorgente
- Template header resta pulito

#### Step 3: Typst Compilation

```bash
typst compile meccanismo/temp/main.typ meccanismo/temp/FINAL_BOOK.pdf
```

**Output**: PDF finale con:
- Font: Palatino (corpo), Helvetica Neue (titoli)
- Layout: Elsearticle preprint style
- Pagebreak automatico su ogni H1

### Fase 7: Finalization

**File**: greg.py:142-166

**Creazione Pacchetto Progetto**:

```
output/{Titolo_Sicuro}/
├── FINAL_BOOK.pdf          # PDF compilato
├── source.md               # LIBRO_MASTER.md (editabile)
└── media/                  # Immagini estratte
    ├── image1.png
    └── image2.jpg
```

**Archiviazione Input** (greg.py:399-406):
- Sposta file originale in `input/processed/`
- Se esiste già → Rinomina con timestamp
- Cleanup temp directory per prossimo documento

---

## Componenti del Sistema

### 1. DocumentIngestor (meccanismo/core/ingestion.py)

**Responsabilità**: Conversione formati → Markdown

**Metodi Principali**:
- `find_input_file()`: Scansione directory input/
- `convert_to_markdown(path)`: Esecuzione Pandoc + path fixing

**Formati Supportati**:
| Estensione | Pandoc Format | Note |
|------------|---------------|------|
| .docx      | docx          | Include stili Word |
| .pdf       | pdf           | Richiede testo selezionabile |
| .odt       | odt           | LibreOffice |
| .html      | html          | Pulito da tag HTML |
| .md        | -             | Copia diretta |

**Image Extraction**:
- Pandoc estrae immagini embedded in `meccanismo/temp/media/`
- Path fixing normalizza `![](media/img.png)` format

### 2. ChapterSplitter (meccanismo/core/splitter.py)

**Responsabilità**: Divisione intelligente documento → capitoli

**Dataclass Chapter**:
```python
@dataclass
class Chapter:
    id: int              # ID progressivo (0, 1, 2...)
    title: str           # Titolo pulito (Title Case)
    filename: str        # Path completo file capitolo
    content_raw: str     # Contenuto markdown grezzo
    status: str          # "raw", "draft", "approved", "rejected"
```

**Parametri Configurabili** (config.py:35):
- `MIN_CHAPTER_WORDS = 500`: Soglia merge capitoli brevi

**Algoritmo Merge** (splitter.py:165-227):
```
Per ogni capitolo C:
  Se C.word_count < 500:
    Se esiste buffer precedente:
      Accorpa C al buffer
    Altrimenti:
      Inizia nuovo buffer con C
  Altrimenti:
    Se buffer troppo breve (<500):
      Accorpa buffer a C
    Altrimenti:
      Salva buffer
    Aggiungi C ai risultati
```

### 3. AIClient (meccanismo/core/ai.py)

**Responsabilità**: Gestione chiamate Google Gemini + retry logic

**KeyManager** (ai.py:19-51):
- Thread-safe con `threading.Lock`
- Rotazione circolare: `(index + 1) % total_keys`
- Mascheramento chiavi nei log: `...X4eF` (ultimi 4 char)

**Retry Strategy** (ai.py:83-122):
```python
Errori 429/403 (Rate Limit/Auth):
  → Rotate key immediatamente
  → Attendi 1s
  → Riprova (count attempt++)

Errori 500/503 (Server):
  → Exponential backoff: 20s → 40s → 80s → 120s (max)
  → Riprova (count attempt++)

Altri errori:
  → Fallimento immediato
```

**Safety Settings** (ai.py:62-67):
```python
BLOCK_ONLY_HIGH per tutte le categorie:
- HARASSMENT
- HATE_SPEECH
- SEXUALLY_EXPLICIT
- DANGEROUS_CONTENT
```
*Necessario per documenti tecnici/accademici che potrebbero triggerare falsi positivi*

**Metodi**:
- `load_prompt(name)`: Carica da `meccanismo/prompts/{name}.txt`
- `generate(system, user)`: Chiamata API con retry logic completo

### 4. Publisher (meccanismo/core/publisher.py)

**Responsabilità**: Markdown → Typst → PDF

**Metodi Principali**:

1. `convert_to_typst(md_path)`:
   - Esegue Pandoc: MD → Typst
   - Output: `content.typ` (contenuto senza template)

2. `compile_pdf(title, abstract)`:
   - Inietta metadati nel template
   - Compila con `typst compile`
   - Gestisce errori (Typst non installato, syntax errors)

**Template System**:
- Template base: `meccanismo/templates/template.typ`
- Placeholder: `TITLE_PLACEHOLDER`, `ABSTRACT_PLACEHOLDER`
- Include dinamico: `#include "content.typ"`

**Escape Strategy** (utils.py:144-175):
```python
def escape_typst_string(text):
    # 1. Strip markdown formatting
    # 2. Escape special chars: \ ` $ " # [ ] * @
    # 3. Return safe string for template injection
```

### 5. Utils (meccanismo/core/utils.py)

**Utility Functions**:

1. `check_system_dependencies()`:
   - Verifica `pandoc` e `typst` nel PATH
   - Return lista tool mancanti

2. `clean_markdown_artifacts(text)`:
   - Rimuove `---` separatori eccessivi
   - Rimuove titoli "INDICE", "SOMMARIO", "TOC"

3. `recover_lost_images(original, new)`:
   - Regex match immagini: `r'!\[.*?\]\(.*?\)'`
   - Confronta path originali vs nuovi
   - Appende immagini mancanti con marker di recupero

4. `sanitize_image_paths(md_path, media_root)`:
   - Verifica esistenza fisica immagini
   - Sostituisce `![](missing.png)` con placeholder testuale

5. `escape_typst_string(text)`:
   - Rimuove markdown formatting
   - Escape caratteri speciali Typst

---

## Gestione File e Directory

### Struttura Completa

```
Gregghy/
├── greg.py                          # Entry point principale
├── requirements.txt                 # Dipendenze Python
├── .env                             # API keys (NON committare)
├── .env.example                     # Template per .env
├── .gitignore                       # Esclude .env, temp/, __pycache__
│
├── input/                           # DIRECTORY DI INPUT
│   ├── documento.docx               # ◀ Metti file qui
│   └── processed/                   # Archiviazione post-processing
│       └── documento.docx           # File elaborati
│
├── output/                          # DIRECTORY DI OUTPUT
│   ├── Titolo_Documento/            # Un progetto per ogni documento
│   │   ├── FINAL_BOOK.pdf          # ◀ PDF finale
│   │   ├── source.md               # Markdown master editabile
│   │   └── media/                  # Immagini estratte
│   │       ├── image1.png
│   │       └── image2.jpg
│   └── Altro_Progetto/
│       └── ...
│
├── meccanismo/                      # CORE APPLICATION
│   ├── core/                        # Moduli principali
│   │   ├── __init__.py
│   │   ├── config.py               # Configurazione centralizzata
│   │   ├── ingestion.py            # Conversione formato
│   │   ├── splitter.py             # Splitting capitoli
│   │   ├── ai.py                   # Client Gemini
│   │   ├── publisher.py            # Typst compilation
│   │   └── utils.py                # Utilities
│   │
│   ├── prompts/                     # Prompt AI
│   │   ├── ghostwriter.txt         # Style transfer
│   │   ├── reviewer.txt            # Quality gate
│   │   ├── metadata_extractor.txt  # Abstract generation
│   │   ├── bible_extractor.txt     # Project bible
│   │   ├── sources_extractor.txt   # Bibliografia
│   │   └── bib_extractor.txt       # BibTeX extraction
│   │
│   ├── templates/                   # Template Typst
│   │   └── template.typ            # Template PDF principale
│   │
│   ├── temp/                        # TEMPORARY WORKSPACE (pulita ad ogni run)
│   │   ├── raw_manuscript.md       # Output Pandoc
│   │   ├── abstract.md             # Abstract generato
│   │   ├── media/                  # Immagini estratte
│   │   ├── 00_Intro.md             # Capitoli grezzi
│   │   ├── 00_Intro_approved.md    # Capitoli approvati
│   │   ├── 01_Chapter_NEEDS_REVIEW.md  # Capitoli da rivedere
│   │   ├── LIBRO_MASTER.md         # Assemblaggio finale
│   │   ├── content.typ             # Contenuto Typst
│   │   └── main.typ                # Template + content
│   │
│   ├── style_reference.txt          # STILE DA IMITARE (fornito utente)
│   ├── project_bible.md             # PROJECT BIBLE (auto-generata)
│   │
│   ├── tools/                       # Tool ausiliari
│   │   ├── republish_markdown.py   # Ricompila MD esistente
│   │   ├── test_key.py             # Test API keys
│   │   └── debug_models.py         # Lista modelli disponibili
│   │
│   └── legacy_docs/                 # Codice legacy (non usato)
│
└── tests/                           # Test suite (placeholder)
```

### Ciclo di Vita File

**1. Input Phase**:
```
User: Copia file.docx in input/
↓
GREG: Trova con find_input_file()
↓
Ingestion: Converte in temp/raw_manuscript.md
```

**2. Processing Phase**:
```
temp/raw_manuscript.md
↓
Splitter: Divide in temp/00_Title.md, 01_Title.md...
↓
AI: Processa ogni capitolo
  → Approvato: temp/00_Title_approved.md
  → Rifiutato: temp/00_Title_NEEDS_REVIEW.md
↓
Assembly: Combina in temp/LIBRO_MASTER.md
```

**3. Publishing Phase**:
```
temp/LIBRO_MASTER.md
↓
Pandoc: temp/content.typ
↓
Template Injection: temp/main.typ
↓
Typst: temp/FINAL_BOOK.pdf
```

**4. Output Phase**:
```
temp/FINAL_BOOK.pdf → output/Titolo/FINAL_BOOK.pdf
temp/LIBRO_MASTER.md → output/Titolo/source.md
temp/media/ → output/Titolo/media/
input/file.docx → input/processed/file.docx
temp/ → PULITA COMPLETAMENTE
```

### File di Configurazione Esterni

#### .env (OBBLIGATORIO)

```bash
# Formato 1: Chiavi multiple (raccomandato)
GEMINI_API_KEYS="key1,key2,key3"

# Formato 2: Chiave singola (fallback)
GEMINI_API_KEY="key_singola"
```

**Setup**:
```bash
cp .env.example .env
nano .env  # Inserisci le tue chiavi
```

#### style_reference.txt (OPZIONALE ma RACCOMANDATO)

**Scopo**: Testo esempio che definisce lo stile narrativo da imitare

**Esempio**:
```
La rivoluzione dell'intelligenza artificiale non è un evento improvviso.
È un processo graduale che affonda le radici negli anni '50, quando
Alan Turing pose la domanda fondamentale: "Può una macchina pensare?".

[...altro testo nello stile desiderato...]
```

**Best Practices**:
- Lunghezza ideale: 500-2000 parole
- Deve rappresentare il tono/stile target (divulgativo, accademico, giornalistico...)
- Usare stesso registro linguistico del pubblico target

**Se Assente**:
- Default: `"Stile saggistico standard."` (greg.py:248-250)
- Ghostwriter userà prompt generico

#### project_bible.md (AUTO-GENERATA)

**Scopo**: Glossario e linee guida di progetto per consistenza editoriale

**Contenuto** (auto-estratto dal documento):
```markdown
# PROJECT BIBLE

## 1. TONO DI VOCE
Autorevole, Divulgativo, Accessibile. Come un articolo di Wired...

## 2. GLOSSARIO VINCOLANTE
- AI: Sempre maiuscolo, mai "A.I."
- Machine Learning: Non tradurre in italiano

## 3. PUBBLICO TARGET
Manager e decision maker con background tecnico limitato...

## 4. REGOLE DI FORMATTAZIONE
- H1 per titoli capitolo
- H2 per sottosezioni
- Max 5 punti per lista puntata
```

**Gestione**:
- Generata al primo run (se non esiste)
- **ELIMINATA** automaticamente prima di ogni nuovo documento per evitare contaminazione
- Editabile manualmente per override

---

## Formati Supportati

### Input (Ingestion)

| Formato | Estensione | Supporto Immagini | Note |
|---------|------------|-------------------|------|
| Microsoft Word | .docx | ✅ Embedded images estratte | Preserva stili basic (bold, italic) |
| PDF | .pdf | ⚠️ Solo testo visibile | Richiede PDF con testo selezionabile (no scan) |
| LibreOffice | .odt | ✅ Embedded images estratte | Full support |
| HTML | .html | ✅ Immagini con path relativo | Pulizia tag automatica |
| Markdown | .md | ✅ Immagini con path relativo | Copia diretta, no conversione |

### Output (Publishing)

| Formato | Estensione | Strumento | Editabile |
|---------|------------|-----------|-----------|
| PDF | .pdf | Typst | ❌ |
| Markdown | .md | - | ✅ Editabile e ricompilabile |
| Typst | .typ | Pandoc | ⚠️ Richiede conoscenza Typst |

### Limitazioni Formati

**PDF Input**:
- ❌ Non supporta PDF scansionati (immagini di pagine)
- ⚠️ Layout complessi potrebbero perdere formattazione
- ✅ Funziona bene con PDF "born-digital"

**Word Input**:
- ⚠️ Stili custom complessi potrebbero non convertirsi perfettamente
- ✅ Stili standard (Heading 1, Heading 2) preservati
- ✅ Immagini embedded estratte correttamente

**Markdown Input**:
- ✅ Formato ideale (no conversione necessaria)
- ⚠️ Path immagini devono essere relativi o in `media/`

---

## Configurazione

### File: meccanismo/core/config.py

**Parametri Principali**:

```python
# AI Configuration
DEFAULT_MODEL = "gemini-2.0-flash-exp"  # Modello Gemini
MAX_RETRIES = 6                          # Tentativi max per chiamata API
INITIAL_WAIT_TIME = 20                   # Attesa iniziale backoff (secondi)
MAX_WAIT_TIME = 120                      # Attesa max backoff (secondi)

# Application Settings
PARALLEL_WORKERS = 1                     # Capitoli processati in parallelo
MIN_CHAPTER_WORDS = 500                  # Soglia merge capitoli brevi
LOG_LEVEL = logging.INFO                 # Verbosità log
```

### Tuning Performance

#### Aumentare Throughput

**Scenario**: Hai 5+ API keys, vuoi velocizzare

```python
# config.py
PARALLEL_WORKERS = 3  # Processa 3 capitoli simultaneamente
```

**Rischi**:
- Rate limit più frequenti (mitigato da key rotation)
- Costo API aumentato (3x requests parallele)

**Best Practice**:
- 1 worker per chiave API (es. 3 chiavi → max 3 workers)
- Monitora log per errori 429

#### Ridurre Costo API

**Scenario**: Budget limitato, documento non urgente

```python
# config.py
PARALLEL_WORKERS = 1  # Processa sequenzialmente
```

**In greg.py:136**:
```python
time.sleep(60)  # Aumenta pausa a 60s (1 capitolo/minuto)
```

**Trade-off**: Tempo elaborazione aumentato drasticamente

#### Cambiare Modello AI

**Modelli Disponibili** (Google Generative AI):

```python
# config.py

# Opzione 1: Gemini 2.0 Flash (DEFAULT - Raccomandato)
DEFAULT_MODEL = "gemini-2.0-flash-exp"
# Pro: Veloce, economico, context 1M token
# Contro: Experimental (potrebbe cambiare)

# Opzione 2: Gemini 1.5 Pro
DEFAULT_MODEL = "gemini-1.5-pro-latest"
# Pro: Più stabile, qualità output superiore
# Contro: Più lento, più costoso

# Opzione 3: Gemini 1.5 Flash
DEFAULT_MODEL = "gemini-1.5-flash-latest"
# Pro: Bilanciato velocità/qualità
# Contro: Context window ridotto vs 2.0
```

**Test Modello**:
```bash
python meccanismo/tools/debug_models.py
```

---

## Installazione

### Requisiti di Sistema

- **OS**: macOS, Linux, Windows (con WSL raccomandato)
- **Python**: 3.9+
- **RAM**: 4GB minimo (8GB raccomandato per documenti grandi)
- **Spazio Disco**: 2GB (include Typst, Pandoc, dipendenze)

### Step-by-Step

#### 1. Clona Repository

```bash
git clone https://github.com/tuousername/gregghy.git
cd Gregghy
```

#### 2. Installa Dipendenze Sistema

**macOS** (Homebrew):
```bash
brew install pandoc typst
```

**Linux** (Ubuntu/Debian):
```bash
# Pandoc
sudo apt install pandoc

# Typst (scarica binary da GitHub)
wget https://github.com/typst/typst/releases/download/v0.11.0/typst-x86_64-unknown-linux-musl.tar.xz
tar -xf typst-x86_64-unknown-linux-musl.tar.xz
sudo mv typst-x86_64-unknown-linux-musl/typst /usr/local/bin/
```

**Windows** (WSL2):
```bash
# Segui istruzioni Linux sopra all'interno di WSL
```

#### 3. Installa Dipendenze Python

```bash
# Crea virtual environment (raccomandato)
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Installa pacchetti
pip install -r requirements.txt
```

**Contenuto requirements.txt**:
```
google-generativeai
python-dotenv
pyyaml
```

#### 4. Configura API Keys

```bash
# Copia template
cp .env.example .env

# Edita e inserisci le tue chiavi
nano .env
```

**Ottenere API Keys Google Gemini**:
1. Vai su https://aistudio.google.com/app/apikey
2. Crea nuovo progetto (se necessario)
3. Genera API key
4. Copia in `.env`

**Raccomandazione**: Genera 3+ chiavi per rate limit pooling

#### 5. Setup Style Reference (Opzionale)

```bash
nano meccanismo/style_reference.txt
```

Incolla 500-2000 parole di testo esempio nello stile desiderato.

#### 6. Verifica Installazione

```bash
# Test dipendenze sistema
pandoc --version
typst --version

# Test dipendenze Python
python -c "import google.generativeai; print('OK')"

# Test API key
python meccanismo/tools/test_key.py
```

**Output Atteso**:
```
Pandoc 3.x
Typst 0.11.x
OK
API Key 1: VALID (200 OK)
API Key 2: VALID (200 OK)
```

---

## Utilizzo

### Workflow Base

#### 1. Prepara Input

```bash
# Copia documento in input/
cp ~/Documents/my_manuscript.docx input/
```

**Supportato**: Un file alla volta (primo trovato viene processato)

#### 2. Esegui GREG

```bash
python greg.py
```

**Output Console** (esempio):
```
19:45:01 - INFO - === GREG 3.0: Optimized Core ===
19:45:02 - INFO - Trovato file: my_manuscript.docx
19:45:02 - INFO - Pulizia area di lavoro temporanea...
19:45:02 - INFO - Bible del documento precedente rimossa per evitare contaminazione.
19:45:03 - INFO - --- Inizio Processo: My Manuscript ---
19:45:05 - INFO - Conversione Pandoc: my_manuscript.docx -> raw_manuscript.md
19:45:05 - INFO - Conversione completata.
19:45:06 - INFO - Generazione Abstract...
19:45:06 - INFO - Abstract: campionati 87543 caratteri da documento di 87543 caratteri.
19:45:25 - INFO - Abstract generato (1547 chars).
19:45:25 - INFO - Abstract salvato su file: meccanismo/temp/abstract.md
19:45:25 - INFO - Creazione Project Bible...
19:45:40 - INFO - Documento diviso in 12 capitoli grezzi.
19:45:40 - INFO - Dopo accorpamento: 10 capitoli finali.
19:45:40 - INFO - Avvio elaborazione parallela (1 worker)...
19:45:41 - INFO - Processing Cap. 0: Introduction
19:46:15 - INFO - [Cap 0] APPROVATO.
19:46:15 - INFO - [Cap 0] Pausa di sicurezza (20s)...
19:46:35 - INFO - Processing Cap. 1: The AI Revolution
...
20:15:22 - INFO - Estrazione Referenze...
20:15:45 - INFO - Contenuto convertito in Typst: content.typ
20:15:45 - INFO - Compilazione PDF finale...
20:15:48 - INFO - SUCCESS! PDF generato: FINAL_BOOK.pdf
20:15:48 - INFO - Pacchetto Progetto creato in: output/My_Manuscript
20:15:48 - INFO - ✅ PROCESSO COMPLETATO: output/My_Manuscript
20:15:48 - INFO - Archiviato in: input/processed/my_manuscript.docx
```

#### 3. Recupera Output

```bash
ls -lh output/My_Manuscript/
```

**Contenuto**:
```
FINAL_BOOK.pdf    # 📄 PDF finale (pronto per pubblicazione)
source.md         # 📝 Markdown editabile (per modifiche)
media/            # 🖼️  Immagini estratte
  ├── image1.png
  └── image2.jpg
```

### Workflow Avanzato

#### Ricompilare da Markdown Editato

**Scenario**: Hai modificato `source.md` e vuoi rigenerare il PDF

```bash
python meccanismo/tools/republish_markdown.py output/My_Manuscript/source.md
```

**Output**: `output/My_Manuscript/FINAL_BOOK.pdf` sovrascritto con nuova versione

#### Processare Batch di Documenti

**Scenario**: 10 documenti da processare overnight

```bash
# Script batch personalizzato
for file in ~/batch_input/*.docx; do
    cp "$file" input/
    python greg.py
    # Attendi completamento (GREG processa un file alla volta)
done
```

**Nota**: GREG esegue `break` dopo il primo file (greg.py:388). Per batch vero serve loop esterno.

#### Override Style Reference per Progetto

**Scenario**: Ogni documento ha stile diverso

```bash
# Backup style originale
cp meccanismo/style_reference.txt meccanismo/style_backup.txt

# Per documento 1: Stile accademico
cp styles/academic_style.txt meccanismo/style_reference.txt
python greg.py  # Processa doc1

# Per documento 2: Stile giornalistico
cp styles/journalism_style.txt meccanismo/style_reference.txt
python greg.py  # Processa doc2
```

#### Forzare Rigenerazione Project Bible

**Scenario**: Bible auto-generata non soddisfacente

```bash
# 1. Rimuovi bible esistente
rm meccanismo/project_bible.md

# 2. OPZIONE A: Lascia rigenerare automaticamente
python greg.py

# 2. OPZIONE B: Scrivi manualmente
nano meccanismo/project_bible.md
# [Scrivi bible custom seguendo format di bible_extractor.txt]
python greg.py
```

---

## Limitazioni e Problemi Noti

### Limitazioni Architetturali

#### 1. Single Document Processing

**Limitazione**: Un documento alla volta (no batch nativo)

**Workaround**: Script bash esterno con loop (vedi Workflow Avanzato)

**Perché**: Simplifica gestione state e cleanup temp directory

#### 2. Rate Limits Gemini

**Limitazione**:
- Free Tier: 15 RPM (Requests Per Minute), 1500 RPD (Requests Per Day)
- Documento tipico: 10-20 capitoli = 30-60 requests (ghostwriter + reviewer)

**Mitigazione Attuale**:
- Pausa forzata 20s tra capitoli (3 capitoli/min)
- Key rotation su errori 429

**Scenario Critico**: Documento 50+ capitoli con 1 key = ~3 ore elaborazione

**Soluzione**:
- Acquista Gemini API Pro (rate limits più alti)
- Usa 5+ free keys in rotazione

#### 3. No Streaming Output

**Limitazione**: L'utente non vede output AI in real-time (solo log completamento)

**Impatto**: Per capitoli lunghi (5000+ parole) può sembrare "bloccato"

**Workaround**: Monitorare log con `tail -f`

**Perché Non Implementato**: Gemini Python SDK non supporta streaming stabile per `generate_content()`

#### 4. Dipendenza da Pandoc/Typst

**Limitazione**: Richiede tool esterni installati

**Impatto**: Setup più complesso vs pure-Python solution

**Perché Accettata**:
- Pandoc: Miglior tool conversione documenti (20+ formati)
- Typst: Performance compilazione PDF superiore a LaTeX

### Problemi Noti

#### 1. Chapter Splitting Fallimento

**Sintomo**: Log mostra `⚠️ ATTENZIONE: Non sono riuscito a dividere il documento!`

**Causa**: Documento senza markup chiaro (no header, no bold titles)

**Workaround**:
1. Aggiungi manualmente heading H1 al documento originale
2. Usa Word styles (Heading 1, Heading 2)
3. Implementa manual titles (richiede patch codice)

**Fix in Roadmap**: Aggiungere UI per splitting manuale

#### 2. AI Allucinazioni

**Sintomo**: Output contiene informazioni inventate non presenti nell'originale

**Causa**:
- Ghostwriter prompt troppo "creativo"
- Reviewer non detecta allucinazioni lievi

**Mitigazione Attuale**:
- Reviewer criteri includono "Correttezza vs Bible"
- Fallback: File `_NEEDS_REVIEW.md` per revisione manuale

**Best Practice Utente**:
- Review file `NEEDS_REVIEW` prima di pubblicare
- Fornire Project Bible molto dettagliata

#### 3. Link Markdown Non Rimossi

**Sintomo**: Output contiene `[arXiv](url)` nonostante prompt lo vieti

**Causa**: AI ignora istruzioni su edge cases complessi

**Mitigazione Attuale**:
- Reviewer ha criterio esplicito: "Presenza link markdown → RIFIUTA"
- Max 3 tentativi correzione

**Workaround**: Post-processing manuale con regex:
```bash
sed -i 's/\[arXiv[^]]*\]([^)]*)//g' output/Progetto/source.md
```

#### 4. Immagini Perse

**Sintomo**: Immagini presenti nell'originale non compaiono nel PDF

**Causa**:
1. AI rimuove immagini durante riscrittura (mitigato da `recover_lost_images()`)
2. Path immagini broken durante conversione
3. Immagini non estratte correttamente da Pandoc (raro)

**Debug**:
```bash
# Controlla se immagini estratte
ls meccanismo/temp/media/

# Controlla path nel markdown master
grep -n "!\[" meccanismo/temp/LIBRO_MASTER.md

# Controlla sanitization log
grep "Immagine mancante" greg.log
```

**Workaround**: Reinserisci manualmente in `source.md` prima di republish

#### 5. Publisher.py Missing Return

**Sintomo**: Se compilazione Typst fallisce, publisher non ritorna valore esplicito

**File**: meccanismo/core/publisher.py:91

**Fix Pendente**:
```python
except subprocess.CalledProcessError as e:
    logger.error(f"Errore compilazione Typst: {e}")
    return None  # ← Aggiungere questa linea
```

**Impatto**: Minimo (funzione principale cattura eccezioni)

---

## Troubleshooting

### Problemi Comuni

#### `GEMINI_API_KEYS mancante nel file .env`

**Causa**: File .env non esiste o mal formattato

**Soluzione**:
```bash
cp .env.example .env
nano .env
# Inserisci: GEMINI_API_KEYS="key1,key2,key3"
```

**Verifica**:
```bash
cat .env | grep GEMINI_API_KEYS
```

#### `STRUMENTI MANCANTI: pandoc, typst`

**Causa**: Pandoc/Typst non installati o non nel PATH

**Soluzione macOS**:
```bash
brew install pandoc typst
which pandoc  # Verifica installazione
which typst
```

**Soluzione Linux**:
```bash
sudo apt install pandoc
# Typst: scarica binary da GitHub (vedi Installazione)
```

**Verifica PATH**:
```bash
echo $PATH | grep -o '/usr/local/bin'
```

#### `Errore API: 403 API key not valid`

**Causa**: API key errata o disabilitata

**Soluzione**:
1. Verifica key su https://aistudio.google.com/app/apikey
2. Rigenera nuova key se necessaria
3. Assicurati che "Generative Language API" sia abilitata nel progetto Google Cloud

**Test Key**:
```bash
python meccanismo/tools/test_key.py
```

#### `Errore API: 429 Resource Exhausted`

**Causa**: Rate limit raggiunto (quota esaurita)

**Soluzione Immediata**: Aggiungi più chiavi al .env

**Soluzione Temporanea**: Aumenta pause:
```python
# greg.py:136
time.sleep(60)  # Da 20s a 60s
```

**Soluzione Long-term**: Upgrade a Gemini API Pro

#### `Conversione Pandoc fallita`

**Causa**: File input corrotto o formato non supportato

**Debug**:
```bash
# Test manuale pandoc
pandoc input/file.docx -t markdown -o test_output.md

# Controlla stderr
pandoc input/file.docx -t markdown 2>&1 | tee pandoc_error.log
```

**Workaround**: Converti documento in formato diverso (es. DOCX → PDF → DOCX con Google Docs)

#### `PDF Non Generato (Typst Error)`

**Causa**: Sintassi Typst non valida in `content.typ`

**Debug**:
```bash
# Test compilazione manuale
cd meccanismo/temp
typst compile main.typ test.pdf
```

**Errori Comuni**:
1. **Caratteri speciali non escaped**: Fix in `utils.py:escape_typst_string()`
2. **Syntax markdown non supportata da Pandoc→Typst**: Edit manualmente `content.typ`

**Workaround**: Semplifica markdown (rimuovi costrutti complessi come nested tables)

#### `Abstract Non Disponibile`

**Causa**: AI non rispetta formato output del prompt metadata_extractor

**Debug**:
```bash
# Controlla risposta grezza AI
cat meccanismo/temp/abstract.md
```

**Tipico Problema**: AI aggiunge preambolo tipo "Ecco l'abstract richiesto:"

**Fix**:
```python
# greg.py:216-222 (già presente)
match = re.search(r'ABSTRACT:\s*(.*)', raw_abstract, re.IGNORECASE | re.DOTALL)
```

**Workaround**: Edit manualmente `meccanismo/temp/abstract.md` prima della compilazione

#### `Capitoli Accorpati Erroneamente`

**Causa**: `MIN_CHAPTER_WORDS = 500` troppo alto per il tuo use case

**Soluzione**:
```python
# meccanismo/core/config.py
MIN_CHAPTER_WORDS = 200  # Ridotto da 500
```

**Trade-off**: Più capitoli = più chiamate API = più costi/tempo

#### `File .envy Presente`

**Causa**: Typo o file legacy

**Impatto**: Nessuno (GREG usa solo `.env`)

**Soluzione**:
```bash
rm .envy
```

---

## Roadmap & Contributi

### Feature in Sviluppo

1. **Batch Processing Nativo**: Coda documenti invece di loop esterno
2. **Web UI**: Interfaccia web per upload/monitoring
3. **Streaming Output**: Real-time visibility AI generation
4. **Manual Chapter Override**: UI per definire split points
5. **Multi-Language**: Traduzione automatica durante processing
6. **Custom Prompt Templates**: Repository prompt editabili via UI

### Come Contribuire

1. Fork repository
2. Crea branch feature: `git checkout -b feature/nome-feature`
3. Commit: `git commit -m 'Add amazing feature'`
4. Push: `git push origin feature/nome-feature`
5. Apri Pull Request

**Aree Prioritarie**:
- Test coverage (attualmente 0%)
- Documentazione prompt best practices
- Template Typst aggiuntivi
- Supporto provider AI alternativi (OpenAI, Claude)

---

## Licenza

MIT License - Federico Mocchi & Gregorio Piccoli

---

## Credits

**Sviluppato da**:
- Federico Mocchi (Curatore Editoriale)
- Gregorio Piccoli (Docente)

**Stack Tecnologico**:
- Google Gemini 2.0 (AI Engine)
- Pandoc (Document Conversion)
- Typst (PDF Typesetting)
- Python 3.9+ (Core Logic)

**Ispirazione**: Il progetto nasce dalla necessità di trasformare materiali didattici tecnici in saggi divulgativi mantenendo accuracy ma migliorando leggibilità.

---

**Versione Documentazione**: 1.0.0
**Ultima Revisione**: 2025-12-02
**GREG Version**: 3.0
