import os
import subprocess
from pathlib import Path
from google import genai

# --- Configuration ---
OUTPUT_FOLDER = Path("output_docs")
OUTPUT_FOLDER.mkdir(exist_ok=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = "gemini-3-flash-preview"

MAX_RETRIES = 3

# --- Initialize Gemini Client ---
client = genai.Client(api_key=GEMINI_API_KEY)

# --- System Prompt ---
SYSTEM_PROMPT = """
You are an expert Typst document author. When given a description, you produce
complete, valid, compilable Typst source code — nothing else. No markdown fences,
no explanation, no preamble. Just raw .typ source.

You have access to the full Typst package ecosystem via `#import "@preview/..."`.
Commonly useful packages you may use when appropriate:

  - cetz:         2D/3D drawings, diagrams, graphs
                  #import "@preview/cetz:0.3.2": canvas, draw

  - cetz-plot:    Plotting on top of cetz
                  #import "@preview/cetz-plot:0.1.1": plot, chart

  - fletcher:     Commutative diagrams and flow graphs
                  #import "@preview/fletcher:0.5.5" as fletcher: diagram, node, edge

  - touying:      Presentation slides
                  #import "@preview/touying:0.6.1": *

  - tablex:       Advanced tables
                  #import "@preview/tablex:0.0.9": tablex, cellx

  - codly:        Beautiful code blocks with syntax highlighting
                  #import "@preview/codly:1.2.0": *

  - showybox:     Styled callout/info boxes
                  #import "@preview/showybox:2.0.4": showybox

  - physica:      Physics notation and math helpers
                  #import "@preview/physica:0.9.5": *

  - chronos:      Sequence / timing diagrams
                  #import "@preview/chronos:0.2.0"

  - pinit:        Pin annotations on content
                  #import "@preview/pinit:0.2.2": *

Only import packages you actually use. If a diagram, chart, or illustration would
improve the document, use cetz or another appropriate package to produce it in Typst
rather than omitting it.

When you receive a compile error, reason about what went wrong and emit a fully
corrected version of the entire document.
""".strip()

# --- Compile and return (success, stdout+stderr) ---
def compile_typst(typst_path: Path) -> tuple[bool, str]:
    result = subprocess.run(
        ["typst", "compile", str(typst_path)],
        capture_output=True,
        text=True,
    )
    output = (result.stdout + result.stderr).strip()
    return result.returncode == 0, output

# --- Main generation + self-correction loop ---
def generate_document(description: str, counter: int) -> Path | None:
    filename = f"document_{counter:03d}.typ"
    typst_path = OUTPUT_FOLDER / filename
    pdf_path = typst_path.with_suffix(".pdf")

    messages = [{"role": "user", "parts": [{"text": description}]}]

    for attempt in range(1, MAX_RETRIES + 1):
        print(f"  [Gemini] Generating (attempt {attempt}/{MAX_RETRIES})...")

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=messages,
            config={"system_instruction": SYSTEM_PROMPT},
        )

        typst_code = response.text.strip()

        # Strip accidental markdown fences
        if typst_code.startswith("```"):
            lines = typst_code.splitlines()
            typst_code = "\n".join(
                line for line in lines
                if not line.startswith("```")
            ).strip()

        typst_path.write_text(typst_code, encoding="utf-8")
        print(f"  [Saved]  {typst_path}")

        success, compiler_output = compile_typst(typst_path)

        if success:
            print(f"  [OK]     PDF → {pdf_path}")
            return pdf_path

        print(f"  [Error]  Compile failed:\n{compiler_output}")

        if attempt < MAX_RETRIES:
            # Feed the error back so Gemini can self-correct
            messages.append({"role": "model", "parts": [{"text": typst_code}]})
            messages.append({
                "role": "user",
                "parts": [{
                    "text": (
                        f"That produced a compile error:\n\n{compiler_output}\n\n"
                        "Please output the complete corrected Typst document."
                    )
                }],
            })

    print(f"  [Failed] Could not produce a valid document after {MAX_RETRIES} attempts.")
    return None

# --- Main agent loop ---
def main():
    print("=== Typst Agent (Gemini) ===")
    print(f"Output folder : {OUTPUT_FOLDER.resolve()}")
    print(f"Model         : {MODEL_NAME}")
    print("Type 'exit' to quit.\n")

    counter = 1
    while True:
        try:
            description = input("Describe document: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break

        if not description:
            continue
        if description.lower() in ("exit", "quit"):
            break

        result = generate_document(description, counter)
        if result:
            print(f"  → {result.resolve()}\n")
        counter += 1

if __name__ == "__main__":
    main()