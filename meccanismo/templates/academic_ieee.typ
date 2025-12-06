

// Template: IEEE Engineering Style
// Usage: Technical reports, engineering specs, automation documentation.

#let project(title: "", abstract: [], body) = {
  set document(author: "Federico Mocchi", title: title)
  
  // IEEE uses Times New Roman
  set text(font: "Times New Roman", lang: "it", size: 10pt)
  
  set page(
    paper: "a4",
    margin: (x: 1.5cm, y: 1.5cm),
    numbering: "1",
  )

  set par(justify: true, first-line-indent: 1.5em)

  // Headings: Small Caps, Centered for Level 1
  show heading.where(level: 1): it => {
    set align(center)
    set text(size: 12pt, weight: "bold", font: "Arial")
    smallcaps(it)
    v(0.5em)
  }
  
  show heading.where(level: 2): it => {
    set align(left)
    set text(size: 11pt, weight: "bold", style: "italic")
    it
    v(0.5em)
  }

  // Title Block
  align(center)[
    #text(size: 22pt, weight: "bold", title)
    #v(1em)
    #text(size: 12pt)[Federico Mocchi] \
    #text(size: 10pt, style: "italic")[Gregghy Labs - Automation Division]
    #v(2em)
  ]

  // Abstract (IEEE style: Bold italic start)
  if abstract != [] {
    pad(x: 3em)[
      #text(weight: "bold", style: "italic")[Abstract --- ] #abstract
    ]
    v(2em)
  }

  // Two Columns
  show: columns.with(2, gutter: 1.2cm)
  
  body
}
