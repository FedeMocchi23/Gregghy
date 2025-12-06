
// Template: Academic / Scientific (Elsevier Style approximation)
// Usage: For serious scientific papers and reports.

#let project(title: "", abstract: [], body) = {
  // Set document metadata
  set document(author: "Federico Mocchi", title: title)
  
  // Font configuration
  set text(font: "Linux Libertine", lang: "it", size: 10pt)
  
  // Page setup: A4, modest margins
  set page(
    paper: "a4",
    margin: (x: 1.5cm, y: 2cm),
    numbering: "1",
  )

  // Paragraph properties
  set par(justify: true, first-line-indent: 1em)

  // Headings
  show heading: it => {
    set text(weight: "bold", font: "Linux Biolinum")
    block(above: 1.4em, below: 1em, it)
  }

  // --- Title Area (One Column) ---
  align(center)[
    #block(text(weight: "bold", size: 18pt, title))
    #v(1em)
    #text(size: 11pt, style: "italic")[Federico Mocchi]
    #v(0.5em)
    #text(size: 9pt)[Gregghy Automated Publishing System]
    #v(2em)
  ]

  // --- Abstract ---
  if abstract != [] {
    pad(
      x: 2em,
      block(
        fill: luma(245),
        inset: 1.5em,
        radius: 5pt,
        width: 100%,
        align(left)[
          #text(weight: "bold")[Abstract]
          #v(0.5em)
          #abstract
        ]
      )
    )
    v(2em)
  }

  // --- Body (Two Columns) ---
  show: columns.with(2, gutter: 1.5em)

  body
}
