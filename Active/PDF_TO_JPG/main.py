import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import pypdfium2 as pdfium
from PIL import Image

def convert_pdf_to_jpg(pdf_path, output_dir, dpi=200):
    """Convert each page of a PDF to a JPG image using pypdfium2."""
    pdf = pdfium.PdfDocument(pdf_path)
    base_name = os.path.splitext(os.path.basename(pdf_path))[0]

    for i in range(len(pdf)):
        page = pdf[i]
        image = page.render(scale=dpi/72).to_pil()
        output_path = os.path.join(output_dir, f"{base_name}_page_{i+1}.jpg")
        image.save(output_path, "JPEG")
        page.close()
    pdf.close()

def select_pdf_files():
    files = filedialog.askopenfilenames(
        title="Select PDF file(s)",
        filetypes=[("PDF Files", "*.pdf")]
    )
    pdf_entry.delete(0, tk.END)
    pdf_entry.insert(0, "; ".join(files))

def select_output_folder():
    folder = filedialog.askdirectory(title="Select Output Folder")
    if folder:
        output_entry.delete(0, tk.END)
        output_entry.insert(0, folder)

def run_conversion():
    pdf_paths = pdf_entry.get().split("; ")
    output_dir = output_entry.get()

    if not pdf_paths or pdf_paths == [""]:
        messagebox.showerror("Error", "Please select at least one PDF file.")
        return
    if not output_dir:
        messagebox.showerror("Error", "Please select an output folder.")
        return

    try:
        for pdf_path in pdf_paths:
            convert_pdf_to_jpg(pdf_path, output_dir)
        messagebox.showinfo("Success", f"Conversion complete!\nFiles saved in:\n{output_dir}")
    except Exception as e:
        messagebox.showerror("Error", f"Conversion failed:\n{e}")

# --- UI setup ---
root = tk.Tk()
root.title("PDF to JPG Converter (No Poppler, No fitz)")
root.geometry("650x250")
root.resizable(False, False)

frm = ttk.Frame(root, padding=20)
frm.pack(fill="both", expand=True)

# PDF selection
ttk.Label(frm, text="Select PDF File(s):").grid(row=0, column=0, sticky="w")
pdf_entry = ttk.Entry(frm, width=70)
pdf_entry.grid(row=1, column=0, padx=(0,10))
ttk.Button(frm, text="Browse", command=select_pdf_files).grid(row=1, column=1)

# Output folder
ttk.Label(frm, text="Select Output Folder:").grid(row=2, column=0, sticky="w", pady=(15,0))
output_entry = ttk.Entry(frm, width=70)
output_entry.grid(row=3, column=0, padx=(0,10))
ttk.Button(frm, text="Browse", command=select_output_folder).grid(row=3, column=1)

# Convert button
ttk.Button(frm, text="Convert to JPG", command=run_conversion).grid(row=4, column=0, columnspan=2, pady=25)

root.mainloop()
