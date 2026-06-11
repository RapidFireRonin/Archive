#set page(
  width: 14in, 
  height: 10in, 
  margin: 1in, 
  fill: rgb("fdfaf6")
)
#set text(font: ("Comic Sans MS", "Arial"), size: 12pt, fill: rgb("222222"))

#import "@preview/fletcher:0.5.1" as fletcher: node, edge

// Global Theme Variables
#let m-node = rgb("e6f2ff")
#let m-stroke = rgb("2b5797")
#let f-node = rgb("ffe6e6")
#let f-stroke = rgb("972b57")
#let he-node = rgb("e6f2ff")
#let reject-node = rgb("ffb3b3")
#let reject-stroke = rgb("cc0000")
#let success-node = rgb("ccffcc")
#let success-stroke = rgb("009900")

// Reusable Stick Figure Functions (Native Typst)
#let stick-man(color) = box(width: 40pt, height: 80pt, {
  place(top + center, circle(radius: 10pt, stroke: 3pt + color)) // head
  place(top + center, dy: 20pt, path(stroke: 3pt + color, (0pt, 0pt), (0pt, 30pt))) // body
  place(top + center, dy: 30pt, path(stroke: 3pt + color, (-15pt, 0pt), (15pt, 0pt))) // arms
  place(top + center, dy: 50pt, path(stroke: 3pt + color, (0pt, 0pt), (-15pt, 30pt))) // left leg
  place(top + center, dy: 50pt, path(stroke: 3pt + color, (0pt, 0pt), (15pt, 30pt))) // right leg
})

#let stick-woman(color) = box(width: 50pt, height: 80pt, {
  place(top + center, circle(radius: 10pt, stroke: 3pt + color)) // head
  // dress
  place(top + center, dy: 20pt, polygon(fill: rgb("fdfaf6"), stroke: 3pt + color, (0pt, 0pt), (-15pt, 30pt), (15pt, 30pt)))
  // arms
  place(top + center, dy: 25pt, path(stroke: 3pt + color, (-6pt, 0pt), (-20pt, 15pt))) // left arm
  place(top + center, dy: 25pt, path(stroke: 3pt + color, (6pt, 0pt), (20pt, 15pt))) // right arm
  // legs
  place(top + center, dy: 50pt, path(stroke: 3pt + color, (-5pt, 0pt), (-5pt, 30pt))) // left leg
  place(top + center, dy: 50pt, path(stroke: 3pt + color, (5pt, 0pt), (5pt, 30pt))) // right leg
})

// Title Scene
#align(center)[
  #grid(
    columns: (1fr, auto, 1fr),
    align: center,
    
    // Man Side
    [
      #box(stroke: 2pt + m-stroke, fill: white, radius: 1em, inset: 0.8em, text(18pt)[🍔🍕🥩])
      #v(4pt)
      #box(width: 100%, height: 8pt)[
        #place(top + center, dx: 15pt, circle(radius: 4pt, fill: white, stroke: 1.5pt + m-stroke))
      ]
      #box(width: 100%, height: 4pt)[
        #place(top + center, dx: 8pt, circle(radius: 2.5pt, fill: white, stroke: 1.5pt + m-stroke))
      ]
      #v(12pt)
      #stick-man(m-stroke)
      #v(8pt)
      #text(16pt, weight: "bold", fill: m-stroke)[MEN]
    ],
    
    // Title & Subtitle
    [
      #v(4em)
      #text(32pt, weight: "bold", fill: rgb("333333"))[THE GREAT DINNER DEBATE]
      #v(1em)
      #text(16pt, style: "italic", fill: rgb("666666"))[A Scientific Analysis of Modern Foraging Behavior]
    ],
    
    // Woman Side
    [
      #box(stroke: 2pt + f-stroke, fill: white, radius: 1em, inset: 0.8em, text(18pt)[🍣? 🌮? 🥗? 🍝? 🤔])
      #v(4pt)
      #box(width: 100%, height: 8pt)[
        #place(top + center, dx: -15pt, circle(radius: 4pt, fill: white, stroke: 1.5pt + f-stroke))
      ]
      #box(width: 100%, height: 4pt)[
        #place(top + center, dx: -8pt, circle(radius: 2.5pt, fill: white, stroke: 1.5pt + f-stroke))
      ]
      #v(12pt)
      #stick-woman(f-stroke)
      #v(8pt)
      #text(16pt, weight: "bold", fill: f-stroke)[WOMEN]
    ]
  )
]

#v(2em)

// Flowcharts Side-by-Side
#grid(
  columns: (1fr, 1.5fr),
  gutter: 4em,
  align: top,
  
  // Left Column: Men's Flowchart
  align(center)[
    #text(20pt, weight: "bold", fill: m-stroke)[HOW MEN DECIDE]
    #v(2em)
    #fletcher.diagram(
      node-stroke: 1.5pt,
      edge-stroke: 1.5pt,
      node-inset: 10pt,
      spacing: 3.5em,
      
      node((0,0), [*Hungry?* 🤤], corner-radius: 8pt, fill: m-node, stroke: m-stroke),
      edge("-|>"),
      
      node((0,1), [Identify nearest\ edible object 🌭], corner-radius: 8pt, fill: m-node, stroke: m-stroke),
      edge("-|>"),
      
      node((0,2), [Eat it 🍽️], corner-radius: 8pt, fill: m-node, stroke: m-stroke),
      edge("-|>"),
      
      node((0,3), [*Happy* 😌], corner-radius: 8pt, fill: success-node, stroke: success-stroke),
      edge("-|>"),
      
      node((0,4), [Fall asleep\ on couch 🛋️], corner-radius: 8pt, fill: m-node, stroke: m-stroke)
    )
  ],

  // Right Column: Women's Flowchart
  align(center)[
    #text(20pt, weight: "bold", fill: f-stroke)[HOW WOMEN DECIDE]
    #v(2em)
    #fletcher.diagram(
      node-stroke: 1.5pt,
      edge-stroke: 1.5pt,
      node-inset: 10pt,
      spacing: 3.5em,
      label-fill: rgb("fdfaf6"),
      
      node((0,0), [*Hungry?* 🤤], corner-radius: 8pt, fill: f-node, stroke: f-stroke),
      edge((0,0), (0,1), "-|>"),
      
      node((0,1), [*Say:* "Whatever you want" 😇], corner-radius: 8pt, fill: f-node, stroke: f-stroke),
      edge((0,1), (0,2), "-|>"),

      // Level 1 Reject
      node((0,2), [*He:* "Pizza?" 🍕], corner-radius: 8pt, fill: he-node, stroke: m-stroke),
      edge((0,2), (1,2), "-|>", text(10pt)[*Her:* "Too greasy."]),
      node((1,2), [Reject 🙅‍♀️], corner-radius: 8pt, fill: reject-node, stroke: reject-stroke),

      edge((1,2), (1,3), "-|>"),

      // Level 2 Reject
      node((1,3), [*He:* "Sushi?" 🍣], corner-radius: 8pt, fill: he-node, stroke: m-stroke),
      edge((1,3), (0,3), "-|>", text(10pt)[*Her:* "Had it yesterday."]),
      node((0,3), [Reject 🙅‍♀️], corner-radius: 8pt, fill: reject-node, stroke: reject-stroke),

      edge((0,3), (0,4), "-|>"),

      // Level 3 Reject
      node((0,4), [*He:* "Burgers?" 🍔], corner-radius: 8pt, fill: he-node, stroke: m-stroke),
      edge((0,4), (1,4), "-|>", text(10pt)[*Her:* "Too heavy."]),
      node((1,4), [Reject 🙅‍♀️], corner-radius: 8pt, fill: reject-node, stroke: reject-stroke),

      edge((1,4), (1,5), "-|>"),

      // Level 4 Reject
      node((1,5), [*He:* "Mexican?" 🌮], corner-radius: 8pt, fill: he-node, stroke: m-stroke),
      edge((1,5), (0,5), "-|>", text(10pt)[*Her:* "I'm bloated."]),
      node((0,5), [Reject 🙅‍♀️], corner-radius: 8pt, fill: reject-node, stroke: reject-stroke),

      edge((0,5), (0,6), "-|>"),

      // Breaking Point
      node((0,6), [*He:* (Sighs) "Then what\ DO you want??" 😫], corner-radius: 8pt, fill: he-node, stroke: m-stroke),
      edge((0,6), (0,7), "-|>"),
      
      node((0,7), [*Her:* "I don't know,\ YOU pick." 🤷‍♀️], corner-radius: 8pt, fill: f-node, stroke: 2pt + reject-stroke),

      // The Infamous Loop
      edge((0,7), (-1.2, 7), (-1.2, 1), (0,1), "-|>", stroke: 2pt + reject-stroke),
      node((-1.2, 4), rotate(-90deg, text(12pt, fill: reject-stroke, weight: "bold")[LOOP UNTIL STARVATION]), inset: 6pt, fill: rgb("fdfaf6"))
    )
  ]
)