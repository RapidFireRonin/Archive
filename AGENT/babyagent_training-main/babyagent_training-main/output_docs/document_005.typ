#set page(paper: "a4", margin: 2cm, fill: rgb("#f4f7f6"))
#set text(font: "Linux Libertine", size: 11pt, fill: rgb("#2d3436"))

#let primary = rgb("#d63031")
#let secondary = rgb("#0984e3")
#let accent = rgb("#6c5ce7")

#show heading: set text(fill: primary)

#align(center)[
  #rect(fill: primary, width: 100%, inset: 20pt, radius: 10pt)[
    #text(white, size: 24pt, weight: "bold")[Pediatric CPR Guide (1–8 Years)]
  ]
]

#v(20pt)

#import "@preview/cetz:0.3.2": canvas, draw

#align(center)[
  #canvas({
    import draw: *
    
    // Nodes using explicit coordinate resolution
    let box(pos, label, color) = {
      let (x, y) = pos
      rect((x, y), (x + 4, y + 1.5), radius: 5pt, fill: color.lighten(80%), stroke: color + 2pt)
      content((x + 2, y + 0.75), text(weight: "bold", size: 8pt, label))
    }

    // Structure
    box((0, 2), "1. Check Safety", primary)
    box((5, 2), "2. Check Response", primary)
    line((4, 2.75), (5, 2.75), mark: (end: ">"))
    
    box((2.5, 0), "3. Call for Help", secondary)
    line((2, 2), (3.5, 1.5), mark: (end: ">"))
    
    box((2.5, -2), "4. Open Airway", accent)
    line((4.5, 0.75), (4.5, -1.25), mark: (end: ">"))
    
    box((0, -4), "5. 5 Rescue Breaths", accent)
    box((5, -4), "6. 30 Compressions", accent)
    
    line((3.5, -2), (2, -3.25), mark: (end: ">"))
    line((5.5, -2), (7, -3.25), mark: (end: ">"))
  })
]

#v(100pt)

#grid(
  columns: (1fr, 1fr),
  column-gutter: 20pt,
  [
    #rect(stroke: secondary + 1pt, inset: 15pt, width: 100%)[
      === Key Techniques
      - *Compressions:* Use one or two hands. Push hard and fast (100–120 bpm).
      - *Depth:* About 5 cm (2 inches).
      - *Rescue Breaths:* Tilt head, pinch nose, seal mouth.
      - *Ratio:* 30 compressions to 2 breaths.
    ]
  ],
  [
    #rect(stroke: primary + 1pt, inset: 15pt, width: 100%)[
      === Important Warnings
      - *Don't delay:* Call emergency services immediately.
      - *Position:* Use a firm, flat surface.
      - *Consistency:* Minimize interruptions.
      - *Continue:* Until help arrives or signs of life appear.
    ]
  ]
)

#v(20pt)
#align(center, text(size: 8pt, fill: gray)[
  *Disclaimer:* This is for informational purposes only. Always seek professional training from a certified instructor.
])