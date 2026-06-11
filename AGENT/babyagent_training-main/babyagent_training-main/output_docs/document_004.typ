#set page(paper: "a4", margin: 2cm)
#set text(font: "IBM Plex Sans", size: 11pt)

#show heading: set text(fill: rgb("#2c3e50"))

#align(center)[
  #text(size: 24pt, weight: "bold")[Leading Automated External Defibrillators (AEDs)]
  #v(0.5em)
  #line(length: 100%, stroke: 1pt + rgb("#3498db"))
]

#let check = text(fill: green.darken(20%), weight: "bold")[✔]
#let cross = text(fill: red.darken(20%), weight: "bold")[✘]

#table(
  columns: (auto, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr),
  inset: 10pt,
  align: (left, center, center, center, center, center, center),
  fill: (x, y) => if y == 0 { rgb("#3498db") } else if calc.odd(y) { rgb("#f2f6f9") },
  stroke: (x, y) => if y == 0 { (bottom: 1.5pt + white) } else { (bottom: 0.5pt + gray) },
  table.header(
    [Feature], [Philips HeartStart FRx], [ZOLL AED Plus], [Physio-Control CR2], [HeartSine Samaritan 350P], [Defibtech Lifeline], [Stryker HeartSine 500P]
  ),
  [Real-time CPR feedback], [Yes], [Yes], [Yes], [No], [No], [Yes (Voice)],
  [Pediatric Mode], [Key required], [Pads required], [Button], [Pad-Pak], [Key required], [Pad-Pak],
  [IP Rating (Dust/Water)], [IP55], [IP55], [IP55], [IP56], [IP54], [IP56],
  [Battery Life (Standby)], [4 Years], [5 Years], [4 Years], [4 Years], [5 Years], [4 Years],
  [Ease of Use Rating], [Excellent], [Good], [Excellent], [Very Good], [Good], [Excellent]
)

#v(2em)

= Product Overviews

#grid(
  columns: (1fr, 1fr),
  column-gutter: 2em,
  [
    === Philips HeartStart FRx
    Designed for rugged environments. It features a unique "Infant/Child Key" that prevents the need for separate pediatric pads, making it highly reliable in emergencies.
  ],
  [
    === ZOLL AED Plus
    The gold standard for CPR feedback. It uses Real CPR Help technology to guide rescuers on compression depth and rate, ensuring high-quality life-saving intervention.
  ],
  [
    === Physio-Control (Stryker) CR2
    Utilizes cprINSIGHT analysis technology which allows the device to analyze the heart rhythm while the rescuer continues chest compressions, minimizing pauses.
  ],
  [
    === HeartSine Samaritan 350P
    Compact, lightweight, and durable. It features a unique Pad-Pak system where the battery and electrodes are integrated into a single cartridge, simplifying maintenance.
  ],
  [
    === Defibtech Lifeline
    Known for its simple, bright design and one-button operation. Its distinct, clear voice prompts make it an excellent choice for lay responders in public spaces.
  ],
  [
    === HeartSine Samaritan 500P
    Similar to the 350P, but adds integrated visual and voice prompts that provide specific feedback on the force of compressions, helpful for training and real-time guidance.
  ]
)

#v(2em)
#align(center)[
  #rect(fill: rgb("#fcf8e3"), stroke: 1pt + rgb("#faebcc"), radius: 4pt, width: 90%)[
    *Disclaimer:* Always consult the manufacturer's user manual and ensure your AED is properly maintained and registered with local EMS authorities.
  ]
]