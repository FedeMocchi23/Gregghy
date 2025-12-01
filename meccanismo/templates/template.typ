#import "@preview/elsearticle:1.1.0": *

// Fix per Pandoc: definisce la linea orizzontale se usata nel markdown
#let horizontalrule = line(length: 100%, stroke: 0.5pt + gray)

#show: elsearticle.with(
  title: [TITLE_PLACEHOLDER],
  authors: (
    (
      name: "Federico Mocchi",
      affiliation: "Ricercatore",
      id: "fm",
    ),
    (
      name: "Gregorio Piccoli",
      affiliation: "Docente",
      id: "gp",
    ),
  ),
  journal: "GREG Automated Publishing",
  abstract: [ABSTRACT_PLACEHOLDER],
  format: "preprint", 
)

// Qui includiamo il contenuto generato automaticamente
#include "content.typ"

// Bibliografia rimossa (gestita manualmente come sezione Markdown)
