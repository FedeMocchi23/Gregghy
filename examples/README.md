# GREG Examples & Style References

Questa cartella contiene esempi e template per aiutarti a usare GREG in modo ottimale.

---

## Style References

### Cosa sono?

Gli **Style Reference** sono file di testo che definiscono lo stile narrativo che vuoi che GREG imiti. Il Ghostwriter AI analizzerà questi esempi e applicherà lo stesso tono, ritmo e struttura al tuo documento.

### Come usarli?

1. **Scegli lo stile** più adatto al tuo progetto dalla cartella `style_references/`
2. **Copia il file** in `meccanismo/style_reference.txt`:
   ```bash
   cp examples/style_references/academic_style.txt meccanismo/style_reference.txt
   ```
3. **Esegui GREG**: Il sistema userà automaticamente lo stile selezionato

### Stili Disponibili

#### 1. Academic Style (`academic_style.txt`)

**Caratteristiche**:
- Tono formale e autorevole
- Frasi complesse e subordinate
- Citazioni bibliografiche esplicite
- Terminologia specialistica
- Struttura argomentativa rigorosa

**Ideale per**:
- Paper accademici
- Tesi di laurea/dottorato
- Report di ricerca
- Pubblicazioni scientifiche

**Esempio Output**:
> "La trasformazione digitale dell'economia contemporanea rappresenta un fenomeno di portata storica, le cui implicazioni socioeconomiche meritano un'analisi approfondita..."

---

#### 2. Journalistic Style (`journalistic_style.txt`)

**Caratteristiche**:
- Frasi brevi e dirette
- Paragrafi corti (2-4 frasi)
- Uso della forma attiva
- Esempi concreti e numeri
- Ritmo dinamico stile Wired/TechCrunch

**Ideale per**:
- Blog post
- Articoli divulgativi
- Newsletter
- Contenuti web

**Esempio Output**:
> "L'intelligenza artificiale sta cambiando le regole del gioco. E lo sta facendo molto più velocemente di quanto immaginiamo..."

---

#### 3. Business Executive (`business_executive.txt`)

**Caratteristiche**:
- Focus su ROI e metriche
- Sezioni con header chiari
- Bullet points strategici
- Linguaggio orientato all'azione
- Conclusioni operative

**Ideale per**:
- Executive summary
- Business case
- Investor deck narratives
- Report strategici aziendali

**Esempio Output**:
> "L'intelligenza artificiale generativa rappresenta oggi la più significativa opportunità di creazione di valore per le imprese nell'ultimo decennio..."

---

#### 4. Narrative Storytelling (`narrative_storytelling.txt`)

**Caratteristiche**:
- Narrazione con personaggi
- Struttura a scene
- Dialogo interno
- Flashback e aneddoti
- Coinvolgimento emotivo

**Ideale per**:
- Saggi divulgativi stile Malcolm Gladwell
- Memoir aziendali
- Case study narrativi
- Libri di non-fiction narrativa

**Esempio Output**:
> "Sarah guarda lo schermo. La pagina è bianca. È bianca da venti minuti..."

---

## Come Creare il Tuo Style Reference Personalizzato

### Regole d'Oro

1. **Lunghezza**: 500-2000 parole (ideale: 1000-1500)
2. **Coerenza**: Mantieni uno stile uniforme in tutto il testo
3. **Varietà Strutturale**: Includi diversi tipi di paragrafi (introduzione, corpo, conclusione)
4. **Esempi di Formattazione**: Mostra come vuoi header, liste, citazioni

### Template Base

```markdown
# Titolo di Esempio

Paragrafo introduttivo che stabilisce il tono generale...

## Sottosezione

Sviluppo dell'argomento con esempi concreti...

### Dettaglio Tecnico

Se il tuo stile prevede approfondimenti, includili...

Paragrafo conclusivo che riassume e apre prospettive...
```

### Checklist Qualità

- [ ] Il testo rappresenta il tono desiderato?
- [ ] Include esempi di formattazione (header, bold, liste)?
- [ ] Mostra come gestire transizioni tra paragrafi?
- [ ] Usa il registro linguistico del pubblico target?
- [ ] Ha lunghezza sufficiente (500+ parole)?

### Esempio Pratico: Stile Divulgativo Italiano

```
L'intelligenza artificiale non è magia. È matematica.
Tanta, tantissima matematica applicata a problemi reali.

Prendiamo il riconoscimento facciale. Ogni volto viene
trasformato in migliaia di numeri. Distanza tra gli occhi?
42 pixel. Curvatura delle sopracciglia? 7 gradi. Un algoritmo
impara a riconoscere pattern in questi numeri.

Questo è il segreto: ridurre tutto a numeri. E poi trovare
pattern. Niente di più. Niente di meno.
```

---

## Mixing Styles

Puoi combinare elementi di stili diversi. Ad esempio:

**Business + Narrative**: Executive summary con storytelling
```bash
# Crea un file ibrido
cat style_references/business_executive.txt > meccanismo/style_reference.txt
echo "\n\n---\n\n" >> meccanismo/style_reference.txt
tail -n 500 style_references/narrative_storytelling.txt >> meccanismo/style_reference.txt
```

**Academic + Journalistic**: Paper accessibile
```bash
# Mescola 70% academic + 30% journalistic
head -n 700 style_references/academic_style.txt > meccanismo/style_reference.txt
tail -n 300 style_references/journalistic_style.txt >> meccanismo/style_reference.txt
```

---

## Testing & Iteration

### Come Testare uno Stile

1. **Processa un capitolo campione**:
   ```bash
   # Salva un capitolo dal tuo documento
   pandoc input/document.docx -t markdown | head -n 100 > test_chapter.md

   # Mettilo in input/ come unico file
   mv input/*.docx input/processed/  # Archivia altri file
   cp test_chapter.md input/

   # Esegui GREG
   python greg.py
   ```

2. **Valuta il risultato**:
   - Il tono è quello desiderato?
   - Il ritmo delle frasi è corretto?
   - Il livello di tecnicismo è appropriato?

3. **Itera lo style reference** se necessario

### A/B Testing

Per confrontare due stili:

```bash
# Test A: Academic
cp examples/style_references/academic_style.txt meccanismo/style_reference.txt
python greg.py
mv output/Project/ output/Project_Academic/

# Test B: Journalistic
cp examples/style_references/journalistic_style.txt meccanismo/style_reference.txt
python greg.py
mv output/Project/ output/Project_Journalistic/

# Confronta i PDF side-by-side
```

---

## FAQ

### Q: Posso usare un testo in lingua diversa dall'input?

**A**: No, lo style reference dovrebbe essere nella stessa lingua del documento di input. L'AI non traduce, applica solo lo stile.

### Q: Quanto è importante la lunghezza del style reference?

**A**: Molto. Troppo breve (<300 parole) e l'AI non cattura le sfumature. Troppo lungo (>3000 parole) e potrebbero emergere inconsistenze.

### Q: Posso usare un capitolo del mio vecchio libro come style reference?

**A**: Assolutamente sì! È anzi l'approccio ideale per mantenere coerenza con pubblicazioni precedenti.

### Q: Lo style reference influenza il contenuto o solo lo stile?

**A**: Solo lo stile. Il contenuto viene dal documento di input. Lo style reference insegna *come* scrivere, non *cosa* scrivere.

### Q: Cosa succede se non fornisco alcun style reference?

**A**: GREG usa un default generico: "Stile saggistico standard." Il risultato sarà funzionale ma neutro.

---

## Contribuire

Hai creato uno style reference efficace? Condividilo!

1. Fork del repository
2. Aggiungi il tuo file in `examples/style_references/`
3. Aggiorna questo README con descrizione
4. Pull Request

**Stili Richiesti dalla Community**:
- [ ] Legal/Contrattuale
- [ ] Marketing/Copywriting
- [ ] Technical Documentation
- [ ] Educational/Textbook
- [ ] Poetry/Creative

---

## Risorse Aggiuntive

- **Analisi Stili**: [Come Analizzare il Tuo Stile](https://example.com) (TODO)
- **Best Practices**: [Prompt Engineering per Style Transfer](https://example.com) (TODO)
- **Community Examples**: [User-Contributed Styles](https://example.com) (TODO)

---

**Ultima Revisione**: 2025-12-02
