#import "@preview/elsearticle:1.1.0": *

// Fix per Pandoc: definisce la linea orizzontale
#let horizontalrule = line(length: 100%, stroke: 0.5pt + gray)

// Configurazione Globale Stile
// Font Serif elegante per il corpo (Palatino o simili)
#set text(font: ("Palatino", "Palatino Linotype", "Georgia", "Linux Libertine"), size: 11pt) 
// Font Sans-Serif pulito per i titoli
#show heading: set text(font: ("Helvetica Neue", "Arial", "Roboto"), weight: "bold") 

#show heading.where(level: 1): it => pagebreak(weak: true) + it // Ogni H1 inizia una nuova pagina

#show: elsearticle.with(
  title: [TITLE_PLACEHOLDER],
  authors: (
    (
      name: "Gregorio Piccoli",
      affiliation: "Docente",
      id: "gp",
    ),
     (
      name: "Federico Mocchi",
      affiliation: "Curatore Editoriale",
      id: "fm",
    ),
  ),
  journal: "GREG Automated Publishing",
  abstract: [ABSTRACT_PLACEHOLDER],
  format: "preprint", 
)

// Qui includiamo il contenuto generato automaticamente
#include "content.typ"

