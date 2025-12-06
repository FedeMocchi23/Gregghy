

// Template: Formal Letter
// Usage: Official communications, bureaucracy, legal notes.

#let project(title: "", abstract: [], body) = {
  set document(author: "Federico Mocchi", title: title)
  set text(font: "Times New Roman", lang: "it", size: 11pt)
  set page(paper: "a4", margin: (x: 2.5cm, y: 3cm))

  // Mittente
  align(right)[
    *Federico Mocchi* \ 
    Via [Inserire Indirizzo] \ 
    Milano (MI) \ 
    Email: federico@example.com
  ]
  
  v(2em)

  // Data
  align(right)[
    Milano, #datetime.today().display("[day] [month repr:long] [year]")
  ]

  v(4em)

  // Oggetto
  text(weight: "bold")[Oggetto: #title]

  v(2em)

  // Corpo
  set par(justify: true, first-line-indent: 0em)
  body

  v(4em)

  // Firma
  align(right)[
    In fede, \ 
    #v(3em)
    _______________________
    Federico Mocchi
  ]
}

