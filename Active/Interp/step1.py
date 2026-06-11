import tkinter as tk
from tkinter import messagebox

def main():
    root = tk.Tk()
    root.withdraw()  # hide main window
    messagebox.showinfo('Notification', 'HEY')
    root.destroy()

if __name__ == '__main__':
    main()
