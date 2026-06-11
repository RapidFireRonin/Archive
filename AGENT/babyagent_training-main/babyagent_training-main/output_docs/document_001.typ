#import "@preview/fletcher:0.5.5" as fletcher: diagram, node, edge

#set page(width: auto, height: auto, margin: 1cm)
#set text(font: "Arial", size: 11pt)

#diagram(
  spacing: 2.5em,
  node-stroke: 0.8pt,
  node-inset: 10pt,
  edge-stroke: 0.8pt,
  
  // Root Node
  node((0, 0), [*ELECTRONICS*], fill: rgb("#e1f5fe"), radius: 5pt, stroke: 1.5pt + rgb("#01579b")),

  // Branch: Components
  edge((0, 0), (3, 0), "->"),
  node((3, 0), [*Components*], fill: rgb("#fff3e0"), radius: 3pt),
  
  edge((3, 0), (5, 0.8), "->"),
  node((5, 0.8), [Passive \ (Resistors, Capacitors, Inductors)], shape: rect),
  
  edge((3, 0), (5, -0.8), "->"),
  node((5, -0.8), [Active \ (Diodes, Transistors, ICs)], shape: rect),

  // Branch: Circuit Theory
  edge((0, 0), (-3, 0), "->"),
  node((-3, 0), [*Theory*], fill: rgb("#e8f5e9"), radius: 3pt),
  
  edge((-3, 0), (-5, 0.8), "->"),
  node((-5, 0.8), [Ohm's Law ($V = I R$)], shape: rect),
  
  edge((-3, 0), (-5, -0.8), "->"),
  node((-5, -0.8), [Kirchhoff's Laws (KVL/KCL)], shape: rect),

  // Branch: Tools
  edge((0, 0), (0, 2), "->"),
  node((0, 2), [*Tools*], fill: rgb("#fce4ec"), radius: 3pt),
  
  edge((0, 2), (1.5, 3.2), "->"),
  node((1.5, 3.2), [Multimeter], shape: rect),
  
  edge((0, 2), (-1.5, 3.2), "->"),
  node((-1.5, 3.2), [Oscilloscope], shape: rect),
  
  edge((0, 2), (0, 3.5), "->"),
  node((0, 3.5), [Soldering Iron], shape: rect),

  // Branch: Power Sources
  edge((0, 0), (0, -2), "->"),
  node((0, -2), [*Power*], fill: rgb("#fffde7"), radius: 3pt),
  
  edge((0, -2), (1.5, -3.2), "->"),
  node((1.5, -3.2), [Direct Current (DC)], shape: rect),
  
  edge((0, -2), (-1.5, -3.2), "->"),
  node((-1.5, -3.2), [Alternating Current (AC)], shape: rect),
  
  edge((0, -2), (0, -3.5), "->"),
  node((0, -3.5), [Batteries & Cells], shape: rect),
)