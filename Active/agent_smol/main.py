import tkinter as tk
from tkinter import scrolledtext, messagebox
from threading import Thread
import os

from agno.agent import Agent
from agno.tools.shell import ShellTools
from agno.tools.python import PythonTools
from agno.models.anthropic import Claude
from agno.db.sqlite import SqliteDb


SYSTEM_FILE = "system_message.txt"


# ---------- LOAD / SAVE SYSTEM MESSAGE ----------
def load_system_message():
    if os.path.exists(SYSTEM_FILE):
        with open(SYSTEM_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""


def save_system_message(text):
    with open(SYSTEM_FILE, "w", encoding="utf-8") as f:
        f.write(text)


system_message_text = load_system_message()


# ---------- AGENT ----------
agent = Agent(
    name="Agno GUI Agent",
    model=Claude(id="claude-sonnet-4-5"),  # DO NOT CHANGE MODEL
    tools=[ShellTools(), PythonTools()],
    db=SqliteDb(db_file="agno_gui.db"),
    instructions=system_message_text,  # ← set at initialization
    add_history_to_context=True,
    num_history_runs=5,
    markdown=True,
)


# ---------- SYSTEM MESSAGE WINDOW ----------
def open_system_window():
    def save_and_close():
        global system_message_text
        system_message_text = system_input.get("1.0", tk.END).strip()

        save_system_message(system_message_text)

        # 🔥 Critical fix: update agent instructions immediately
        agent.instructions = system_message_text

        messagebox.showinfo("Saved", "System message saved and applied.")
        system_window.destroy()

    system_window = tk.Toplevel(root)
    system_window.title("System Message")
    system_window.geometry("500x350")

    system_input = scrolledtext.ScrolledText(system_window, wrap=tk.WORD)
    system_input.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

    system_input.insert(tk.END, system_message_text)

    save_button = tk.Button(
        system_window,
        text="Save System Message",
        command=save_and_close
    )
    save_button.pack(pady=10)


# ---------- SEND MESSAGE ----------
def send_message():
    user_input = input_box.get("1.0", tk.END).strip()
    if not user_input:
        return

    chat_window.insert(tk.END, f"\nYou:\n{user_input}\n")
    input_box.delete("1.0", tk.END)

    def run_agent():
        # Ensure latest system prompt is applied
        if system_message_text:
            agent.instructions = system_message_text

        response = agent.run(user_input)

        chat_window.insert(tk.END, f"\nAgent:\n{response.content}\n")
        chat_window.see(tk.END)

    Thread(target=run_agent).start()


# ---------- UI ----------
root = tk.Tk()
root.title("Agno Desktop Agent")
root.geometry("700x650")

chat_window = scrolledtext.ScrolledText(root, wrap=tk.WORD)
chat_window.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

input_box = tk.Text(root, height=4)
input_box.pack(padx=10, pady=(0, 5), fill=tk.X)

button_frame = tk.Frame(root)
button_frame.pack(pady=5)

send_button = tk.Button(button_frame, text="Send", command=send_message)
send_button.pack(side=tk.LEFT, padx=5)

system_button = tk.Button(
    button_frame,
    text="System Message",
    command=open_system_window
)
system_button.pack(side=tk.LEFT, padx=5)

root.mainloop()