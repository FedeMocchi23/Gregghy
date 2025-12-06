
// Template: Modern Business Report
// Usage: Executive summaries, business plans, project proposals.

#let project(title: "", abstract: [], body) = {
  set document(author: "Federico Mocchi", title: title)
  
  // Modern Sans-Serif look
  set text(font: "Arial", lang: "it", size: 11pt)
  
  // Accent Color
  let accent = rgb("#0055AA")

  set page(
    paper: "a4",
    margin: (left: 2.5cm, right: 2.5cm, top: 3cm, bottom: 3cm),
    numbering: "1 / 1",
    header: align(right)[
      #text(fill: gray, size: 9pt)[Federico Mocchi | Business Report]
      #line(length: 100%, stroke: 0.5pt + gray)
    ]
  )

  set par(justify: true, leading: 0.8em)

  // Headings
  show heading: it => {
    set text(fill: accent, weight: "bold")
    block(above: 1.5em, below: 1em, it)
  }

  // --- Cover Page ---
  page(header: none, footer: none)[
    #align(center + horizon)[
      #rect(width: 100%, fill: accent, height: 2pt)
      #v(1em)
      #text(size: 28pt, weight: "black", fill: accent, title)
      #v(1em)
      #text(size: 14pt)[Report Generato da Gregghy]
      #v(4em)
      #text(size: 12pt)[#datetime.today().display()]
      #v(1em)
      #rect(width: 100%, fill: accent, height: 2pt)
    ]
  ]

  // --- Abstract / Exec Summary ---
  if abstract != [] {
    block(fill: luma(240), inset: 2em, radius: 10pt, width: 100%)[
      #text(weight: "bold", fill: accent)[Executive Summary]
      #v(0.5em)
      #abstract
    ]
    v(2em)
  }

  body
}
