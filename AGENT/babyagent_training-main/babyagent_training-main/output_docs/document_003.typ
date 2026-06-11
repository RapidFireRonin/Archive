#import "@preview/cetz:0.3.1": canvas, draw

#set page(width: auto, height: auto, margin: 1cm)

#canvas({
  import draw: *

  // Style definitions
  let root-color = blue.lighten(80%)
  let branch-color = orange.lighten(80%)
  let leaf-color = green.lighten(90%)

  // Helper for drawing a "node" (circle with text)
  let mind-node(pos, label, fill-color, name) = {
    circle(pos, radius: 0.8, fill: fill-color, stroke: 1pt, name: name)
    content(name, label)
  }

  // --- Central Node ---
  mind-node((0, 0), [*Electronics*], root-color, "root")

  // --- Branch: Components ---
  let b1_pos = (3, 3)
  line("root", b1_pos, stroke: 1.5pt + gray)
  mind-node(b1_pos, [Components], branch-color, "comp")
  
  // Leaves for Components
  line("comp", (5.5, 4), stroke: 0.8pt + gray)
  content((5.5, 4), [Resistor ($R$)], anchor: "west")
  
  line("comp", (5.5, 3), stroke: 0.8pt + gray)
  content((5.5, 3), [Capacitor ($C$)], anchor: "west")
  
  line("comp", (5.5, 2), stroke: 0.8pt + gray)
  content((5.5, 2), [Inductor ($L$)], anchor: "west")

  // --- Branch: Laws ---
  let b2_pos = (3, -3)
  line("root", b2_pos, stroke: 1.5pt + gray)
  mind-node(b2_pos, [Laws], branch-color, "laws")
  
  // Leaves for Laws
  line("laws", (5.5, -2.5), stroke: 0.8pt + gray)
  content((5.5, -2.5), [Ohm's Law: $V=I R$], anchor: "west")
  
  line("laws", (5.5, -3.5), stroke: 0.8pt + gray)
  content((5.5, -3.5), [Kirchhoff's (KVL/KCL)], anchor: "west")

  // --- Branch: Quantities ---
  let b3_pos = (-3, 3)
  line("root", b3_pos, stroke: 1.5pt + gray)
  mind-node(b3_pos, [Quantities], branch-color, "quant")
  
  // Leaves for Quantities
  line("quant", (-5.5, 4), stroke: 0.8pt + gray)
  content((-5.5, 4), [Voltage ($V$)], anchor: "east")
  
  line("quant", (-5.5, 3), stroke: 0.8pt + gray)
  content((-5.5, 3), [Current ($I$)], anchor: "east")
  
  line("quant", (-5.5, 2), stroke: 0.8pt + gray)
  content((-5.5, 2), [Power ($P$)], anchor: "east")

  // --- Branch: Tools ---
  let b4_pos = (-3, -3)
  line("root", b4_pos, stroke: 1.5pt + gray)
  mind-node(b4_pos, [Tools], branch-color, "tools")
  
  // Leaves for Tools
  line("tools", (-5.5, -2.5), stroke: 0.8pt + gray)
  content((-5.5, -2.5), [Multimeter], anchor: "east")
  
  line("tools", (-5.5, -3.5), stroke: 0.8pt + gray)
  content((-5.5, -3.5), [Oscilloscope], anchor: "east")

})