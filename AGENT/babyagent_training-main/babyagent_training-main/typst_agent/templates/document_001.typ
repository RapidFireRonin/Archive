#set page(
  paper: "a4",
  margin: (x: 1.8cm, y: 2cm),
  header: context align(right, text(fill: rgb("#64748B"), size: 9pt)[Technical Biology Series | Brachyura Analysis]),
  footer: context align(center, text(fill: rgb("#64748B"), size: 9pt)[Page #counter(page).display()]),
)

#set text(
  font: "Segoe UI",
  size: 11pt,
  hyphenate: false
)

#let accent = rgb("#0369A1") 
#let accent-light = rgb("#F0F9FF")
#let border-gray = rgb("#CBD5E1")

// --- TITLE SECTION ---
#block(
  fill: accent,
  width: 100%,
  inset: 20pt,
  radius: 8pt,
  align(center)[
    #text(fill: white, size: 28pt, weight: "bold")[Biology of the Brachyura]
    #v(5pt)
    #text(fill: white.darken(10%), size: 14pt, style: "italic")[A Comprehensive Mind Map and Analysis of Modern Crabs]
  ]
)

#v(2em)

// --- MIND MAP SECTION ---
#import "@preview/fletcher:0.5.5" as fletcher: diagram, node, edge

#align(center)[
  #diagram(
    spacing: 30pt,
    node-stroke: 1.5pt + accent,
    node-fill: white,
    edge-stroke: 1pt + accent.lighten(40%),
    
    // Central Node
    node((0,0), [#text(size: 16pt, weight: "bold", fill: accent)[THE CRAB]], radius: 45pt, fill: accent-light),

    // Branches
    // Anatomy
    node((2.5, 0.8), [*Anatomy*], shape: rect, radius: 4pt, fill: accent-light),
    edge((0,0), (2.5, 0.8), "--", corner: "right"),
    node((3.5, 1.2), [Exoskeleton], size: 9pt),
    edge((2.5, 0.8), (3.5, 1.2), "->"),
    node((3.5, 0.4), [10 Legs], size: 9pt),
    edge((2.5, 0.8), (3.5, 0.4), "->"),

    // Diet
    node((2.5, -0.8), [*Diet*], shape: rect, radius: 4pt, fill: accent-light),
    edge((0,0), (2.5, -0.8), "--", corner: "right"),
    node((3.5, -0.4), [Omnivores], size: 9pt),
    edge((2.5, -0.8), (3.5, -0.4), "->"),
    node((3.5, -1.2), [Scavengers], size: 9pt),
    edge((2.5, -0.8), (3.5, -1.2), "->"),

    // Habitats
    node((-2.5, 0.8), [*Habitats*], shape: rect, radius: 4pt, fill: accent-light),
    edge((0,0), (-2.5, 0.8), "--", corner: "left"),
    node((-3.5, 1.2), [Marine], size: 9pt),
    edge((-2.5, 0.8), (-3.5, 1.2), "->"),
    node((-3.5, 0.4), [Freshwater], size: 9pt),
    edge((-2.5, 0.8), (-3.5, 0.4), "->"),

    // Lifecycle
    node((-2.5, -0.8), [*Lifecycle*], shape: rect, radius: 4pt, fill: accent-light),
    edge((0,0), (-2.5, -0.8), "--", corner: "left"),
    node((-3.5, -0.4), [Zoea Larvae], size: 9pt),
    edge((-2.5, -0.8), (-3.5, -0.4), "->"),
    node((-3.5, -1.2), [Molting], size: 9pt),
    edge((-2.5, -0.8), (-3.5, -1.2), "->"),
    
    // Top: Famous Species
    node((0, -2.2), [*Taxonomy*], shape: rect, radius: 4pt, fill: accent-light),
    edge((0,0), (0, -2.2), "--"),
    node((-1.2, -2.8), [Decapoda], size: 8pt),
    edge((0, -2.2), (-1.2, -2.8), "->"),
    node((1.2, -2.8), [Brachyura], size: 8pt),
    edge((0, -2.2), (1.2, -2.8), "->"),
  )
]

#v(2em)

// --- CORE CONTENT ---
#show heading.where(level: 1): it => block(
  fill: accent,
  radius: 3pt,
  inset: (x: 10pt, y: 6pt),
  width: 100%,
  text(fill: white, size: 14pt, weight: "bold", it.body)
)

#columns(2, gutter: 20pt)[
  = Morphological Overview
  Crabs are decapod crustaceans of the infraorder *Brachyura*. They are characterized by a short, wide body covered by a thick exoskeleton composed of highly mineralized chitin.

  - *Exoskeleton:* Primarily composed of $upright("CaCO")_3$ (calcium carbonate), providing defense against predators and structural integrity.
  - *Chelae:* The first pair of legs are modified into pincers used for feeding, defense, and social signaling.
  - *Locomotion:* Most crabs walk sideways due to the articulation of their leg joints, though some can swim or walk forward.

  #colbreak()

  = Ecological Significance
  As both predators and scavengers, crabs play a vital role in the benthic ecosystem. They help cycle nutrients by consuming detritus and serve as a primary food source for higher trophic levels.

  - *Bioturbation:* Burrowing species aerate the sediment, which is crucial for mangrove and salt marsh health.
  - *Food Web:* They bridge the gap between microscopic plankton (as larvae) and large predators (as adults), including humans.
]

#v(1em)

#import "@preview/showybox:2.0.4": showybox

#showybox(
  title: "Biological Concept: Carcinization",
  frame: (
    border-color: accent,
    title-color: accent,
    body-color: accent-light,
    radius: 5pt
  ),
  shadow: (offset: 2pt)
)[
  *Carcinization* is an example of convergent evolution in which a non-crab-like crustacean evolves into a crab-like form. This has occurred independently in at least five different groups of decapod crustaceans (like King Crabs, which are actually related to Hermit Crabs), suggesting that the "crab" body plan is highly optimized for benthic survival.
]

#v(1em)

= Diverse Crab Families

#table(
  columns: (1fr, 1.5fr, 2fr),
  inset: 10pt,
  stroke: (x, y) => if y == 0 { none } else { 0.5pt + border-gray },
  fill: (col, row) => if row == 0 { accent } else if calc.odd(row) { accent-light } else { white },
  
  text(fill: white, weight: "bold")[Common Name], 
  text(fill: white, weight: "bold")[Scientific Name], 
  text(fill: white, weight: "bold")[Key Characteristic],

  [Japanese Spider Crab], [_Macrocheira kaempferi_], [Largest leg span of any arthropod (up to 3.8m).],
  [Coconut Crab], [_Birgus latro_], [World's largest terrestrial arthropod; can crack coconuts.],
  [Ghost Crab], [_Ocypode_], [Fast-moving, semi-terrestrial, and blends with beach sand.],
  [Fiddler Crab], [_Uca_], [Males possess one massively enlarged claw for signaling.],
  [Pea Crab], [_Pinnotheres pisum_], [Parasitic; lives inside the shells of oysters and mussels.]
)

#v(1em)

#block(
  fill: rgb("#F8FAFC"),
  inset: 15pt,
  radius: 5pt,
  stroke: 1pt + border-gray
)[
  #text(weight: "bold", fill: accent)[Growth and Development:]
  Crabs must undergo *ecdysis* (molting) to grow. During this phase, the crab absorbs water to expand its soft new cuticle before it hardens with $upright("CaCO")_3$. This period is the most vulnerable time in a crab's life, as they remain soft and immobile for hours or days.
]