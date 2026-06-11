import os
import subprocess
import json
import requests
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file, Response, stream_with_context
from google import genai

app = Flask(__name__)

# ── Output folder ──────────────────────────────────────────────────────────────
OUTPUT_FOLDER = Path(r"C:\Users\Garrett\Desktop\AGENT\babyagent_training-main\babyagent_training-main\typst_agent\templates")
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

# ── API / model config ─────────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MAX_RETRIES = 3

# Ollama — must be running locally: `ollama serve`
# Pull the model first:  ollama pull gemma4:e4b
# Verify it's available: ollama list
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "gemma4:e4b"

GEMINI_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite-preview",
    "gemini-3.1-pro-preview",
]

# ── Enhanced system prompt ─────────────────────────────────────────────────────
SYSTEM_PROMPT = """
You are a world-class Typst document designer and technical writer.
Your task: produce COMPLETE, VALID, COMPILABLE Typst source code — nothing else.
No markdown fences, no explanation, no preamble. Just raw .typ source.

════════════════════════════════════════
DESIGN PHILOSOPHY
════════════════════════════════════════
- Aim for documents that look professionally typeset, not like plain text.
- Use visual hierarchy: vary font sizes, weights, and spacing intentionally.
- Add colour sparingly but purposefully (accent headings, callout boxes, table headers).
- Use whitespace generously — tight margins and cramped text look amateurish.
- Prefer structured layouts (multi-column, sidebar, grid) when they suit the content.
- For data: prefer tables with styled headers over plain prose lists.
- For processes/flows: prefer diagrams (cetz or fletcher) over bullet lists.
- For code: always use codly with syntax highlighting.
- Every document should feel *designed*, not just written.

════════════════════════════════════════
THOROUGHNESS RULES
════════════════════════════════════════
- Produce substantial, detailed content — never a skeleton or placeholder.
- If the request is open-ended, invent realistic, plausible, well-researched content.
- Include all relevant sections a professional document of that type would contain.
- For reports: executive summary, body sections, conclusions, and references.
- For presentations: cover slide, agenda, content slides, and a closing slide.
- For technical docs: overview, installation/setup, usage examples, API reference, troubleshooting.
- Fill every section with real sentences, not "lorem ipsum" or "content here".

════════════════════════════════════════
PINNED PACKAGE VERSIONS — use EXACTLY these import strings
════════════════════════════════════════

  #import "@preview/cetz:0.3.2": canvas, draw
  #import "@preview/cetz-plot:0.1.1": plot, chart
  #import "@preview/fletcher:0.5.5" as fletcher: diagram, node, edge
  #import "@preview/touying:0.6.1": *
  #import "@preview/tablex:0.0.9": tablex, cellx
  #import "@preview/codly:1.2.0": *
  #import "@preview/showybox:2.0.4": showybox
  #import "@preview/physica:0.9.5": *
  #import "@preview/chronos:0.2.0"
  #import "@preview/pinit:0.2.2": *

Only import packages you actually use. Never use a different version number.

════════════════════════════════════════
VISUAL STYLING PATTERNS TO USE
════════════════════════════════════════

Accent colour scheme (define at the top and reuse):
  #let accent = rgb("#2563EB")       // blue-600
  #let accent-light = rgb("#DBEAFE") // blue-100
  #let muted = rgb("#6B7280")        // gray-500

Styled section headings:
  #show heading.where(level: 1): it => block(
    fill: accent, radius: 3pt, inset: (x: 8pt, y: 5pt),
    text(fill: white, weight: "bold", it.body)
  )

Callout / info box using showybox:
  #showybox(title: "Key Insight", frame: (border-color: accent, title-color: accent))[
    Your callout text here.
  ]

Styled table:
  #table(
    columns: (auto, 1fr, auto),
    fill: (_, row) => if row == 0 { accent } else if calc.odd(row) { accent-light } else { white },
    stroke: 0.5pt + rgb("#CBD5E1"),
    text(fill: white)[Header 1], text(fill: white)[Header 2], text(fill: white)[Header 3],
    [Cell], [Cell], [Cell],
  )

Two-column layout:
  #columns(2, gutter: 1.5em)[
    Left column content.
    #colbreak()
    Right column content.
  ]

════════════════════════════════════════
CRITICAL RULES — violations cause compile errors
════════════════════════════════════════

CETZ (0.3.2):
  - All drawing must happen inside a canvas() call.
  - Use only NAMED absolute coordinates as plain arrays: (0,0), (1,2).
  - NEVER do arithmetic on positions outside a draw call.
  - NEVER use `style(styles => …)` — use draw.set-style() instead.
  - Correct rect syntax: draw.rect((x1,y1), (x2,y2))

FLETCHER (0.5.5):
  - `style(styles => …)` does NOT exist. Never use it.
  - Node positions are plain coordinates: node((0,0), [Label])
  - Edge syntax: edge((0,0), (1,0), "->")
  - Do NOT pass `-` as an edge mark; use "->", "<-", "<->", "--", or "".
  - NEVER pass `id:` as a named argument to node() — it does not exist in 0.5.5.
      WRONG:  node((0,0), [Label], id: <foo>)
      CORRECT: node((0,0), [Label])
  - To reference nodes in edges, use their coordinate directly, not a label.

CODLY (1.2.0) — valid initialisation only:
  - To enable codly, call: #show: codly-init.with()
  - Valid codly() args: languages, number-format, number-align, zebra-fill,
    stroke, fill, radius, padding, smart-indent, breakable, offset.
  - NEVER use: header-fill, display-icons, icon, or any arg not in the list above.
  - Correct minimal usage:
      #show: codly-init.with()
      #codly(languages: (python: (name: "Python", color: rgb("#3572A5"))))
      ```python
      print("hello")
      ```

TYPST MARKUP — bold and emphasis:
  - Typst uses SINGLE stars for bold: *bold text*
  - Double stars `**text**` are NOT valid Typst — they produce "no text within stars" warnings and broken output.
  - Italic uses underscores: _italic text_
  - NEVER use markdown-style **double stars** anywhere in the document.
      WRONG:  **strong anion**
      CORRECT: *strong anion*

GENERAL:
  - `#set text(...)` and `#set page(...)` go at the TOP before any content.
  - Do not use `#style(…)` at the document level.
  - When in doubt, use simpler constructs. A working plain document beats a broken fancy one.

CONTEXT EXPRESSIONS (very common source of errors):
  - counter(), here(), query(), and page() are ALWAYS context-dependent.
  - NEVER call them bare. Always wrap in `context`:
      WRONG:  align(right, counter(page).display())
      CORRECT: align(right, context counter(page).display())
  - For page numbers in headers/footers use:
      #set page(footer: context align(right, counter(page).display()))
  - For total page count:
      context [ Page #counter(page).display() of #counter(page).final().first() ]
  - locate() was removed in Typst 0.13 — use `context` directly instead.

MATH MODE — multi-letter identifiers (extremely common error):
  - In Typst math, every bare token is parsed as a SINGLE-LETTER variable or
    a known math symbol. Multi-letter names are INVALID unless quoted or wrapped.
  - WRONG:  $NAD^+$         → error: unknown variable: NAD
  - WRONG:  $Na^+ / K^+$    → error: unknown variable: Na
  - WRONG:  $NADH$, $ATP$, $ADP$, $CO2$, $pH$, $mM$ — all broken bare.
  - CORRECT: wrap every multi-letter chemical/scientific token in upright():
      $upright("NAD")^+$
      $upright("NADH")$
      $upright("Na")^+ \/ upright("K")^+$
      $upright("ATP") -> upright("ADP") + upright("P")_i$
      $upright("CO")_2$, $upright("O")_2$, $upright("H")_2 upright("O")$
  - For inline plain text inside a math expression use double quotes:
      $"some label" = x + y$
  - Single Latin letters are fine bare: $x$, $k$, $n$, $t$
  - Greek letters are fine bare: $alpha$, $beta_2$, $Delta G$
  - Subscript/superscript numbers are fine: $x_1$, $k_"on"$
  - GOLDEN RULE: if a math token is 2+ Latin letters → upright("...")

════════════════════════════════════════
SELF-CORRECTION
════════════════════════════════════════
When you receive a compile error, carefully read the error message and file/line
reference, identify the root cause, and emit a COMPLETE corrected document.
Do not reuse the broken construct. Simplify or replace it entirely if needed.
""".strip()

document_counter = {"value": 1}


def strip_fences(code: str) -> str:
    if code.startswith("```"):
        lines = code.splitlines()
        return "\n".join(l for l in lines if not l.startswith("```")).strip()
    return code


def compile_typst(typst_path: Path):
    result = subprocess.run(
        ["typst", "compile", str(typst_path)],
        capture_output=True,
        text=True,
    )
    output = (result.stdout + result.stderr).strip()
    return result.returncode == 0, output


def generate_with_gemini(description: str, model: str, typst_path: Path):
    client = genai.Client(api_key=GEMINI_API_KEY)
    messages = [{"role": "user", "parts": [{"text": description}]}]

    for attempt in range(1, MAX_RETRIES + 1):
        yield f"data: {json.dumps({'type': 'status', 'message': f'Generating with {model} (attempt {attempt}/{MAX_RETRIES})…'})}\n\n"

        response = client.models.generate_content(
            model=model,
            contents=messages,
            config={"system_instruction": SYSTEM_PROMPT},
        )
        typst_code = strip_fences(response.text.strip())
        typst_path.write_text(typst_code, encoding="utf-8")

        yield f"data: {json.dumps({'type': 'status', 'message': 'Compiling Typst…'})}\n\n"
        success, compiler_output = compile_typst(typst_path)

        if success:
            pdf_path = typst_path.with_suffix(".pdf")
            yield f"data: {json.dumps({'type': 'success', 'message': 'PDF compiled successfully!', 'pdf': str(pdf_path), 'typ': str(typst_path)})}\n\n"
            return

        yield f"data: {json.dumps({'type': 'error', 'message': f'Compile error (attempt {attempt}):\\n{compiler_output}'})}\n\n"

        if attempt < MAX_RETRIES:
            messages.append({"role": "model", "parts": [{"text": typst_code}]})
            messages.append({
                "role": "user",
                "parts": [{"text": f"Compile error:\n\n{compiler_output}\n\nOutput the complete corrected Typst document."}],
            })

    yield f"data: {json.dumps({'type': 'failed', 'message': f'Failed after {MAX_RETRIES} attempts.'})}\n\n"


def generate_with_ollama(description: str, typst_path: Path):
    prompt = f"{SYSTEM_PROMPT}\n\nUser request: {description}"
    messages = [{"role": "user", "content": prompt}]

    for attempt in range(1, MAX_RETRIES + 1):
        yield f"data: {json.dumps({'type': 'status', 'message': f'Generating with Ollama/{OLLAMA_MODEL} (attempt {attempt}/{MAX_RETRIES})…'})}\n\n"

        try:
            resp = requests.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={"model": OLLAMA_MODEL, "messages": messages, "stream": False},
                timeout=180,  # bumped for large local models
            )
            resp.raise_for_status()
            data = resp.json()
            typst_code = strip_fences(data["message"]["content"].strip())
        except requests.exceptions.ConnectionError:
            yield f"data: {json.dumps({'type': 'failed', 'message': 'Cannot connect to Ollama. Is `ollama serve` running on port 11434?'})}\n\n"
            return
        except Exception as e:
            yield f"data: {json.dumps({'type': 'failed', 'message': f'Ollama error: {e}'})}\n\n"
            return

        typst_path.write_text(typst_code, encoding="utf-8")

        yield f"data: {json.dumps({'type': 'status', 'message': 'Compiling Typst…'})}\n\n"
        success, compiler_output = compile_typst(typst_path)

        if success:
            pdf_path = typst_path.with_suffix(".pdf")
            yield f"data: {json.dumps({'type': 'success', 'message': 'PDF compiled successfully!', 'pdf': str(pdf_path), 'typ': str(typst_path)})}\n\n"
            return

        yield f"data: {json.dumps({'type': 'error', 'message': f'Compile error (attempt {attempt}):\\n{compiler_output}'})}\n\n"

        if attempt < MAX_RETRIES:
            messages.append({"role": "assistant", "content": typst_code})
            messages.append({
                "role": "user",
                "content": f"Compile error:\n\n{compiler_output}\n\nOutput the complete corrected Typst document.",
            })

    yield f"data: {json.dumps({'type': 'failed', 'message': f'Failed after {MAX_RETRIES} attempts.'})}\n\n"


@app.route("/")
def index():
    return render_template("index.html", gemini_models=GEMINI_MODELS, ollama_model=OLLAMA_MODEL)


@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json()
    description = data.get("description", "").strip()
    model = data.get("model", GEMINI_MODELS[0])

    if not description:
        return jsonify({"error": "No description provided"}), 400

    counter = document_counter["value"]
    document_counter["value"] += 1
    filename = f"document_{counter:03d}.typ"
    typst_path = OUTPUT_FOLDER / filename

    def stream():
        if model == "ollama":
            yield from generate_with_ollama(description, typst_path)
        else:
            yield from generate_with_gemini(description, model, typst_path)

    return Response(stream_with_context(stream()), mimetype="text/event-stream")


@app.route("/download")
def download():
    path = request.args.get("path")
    if not path:
        return "No path", 400
    p = Path(path)
    if not p.exists():
        return "File not found", 404
    return send_file(p.resolve(), as_attachment=True)


@app.route("/source")
def source():
    path = request.args.get("path")
    if not path:
        return "No path", 400
    p = Path(path)
    if not p.exists():
        return "File not found", 404
    return p.read_text(encoding="utf-8"), 200, {"Content-Type": "text/plain"}


if __name__ == "__main__":
    app.run(debug=True, port=5000)