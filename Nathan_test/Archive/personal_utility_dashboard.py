import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import shutil
import json
from datetime import datetime
import webbrowser

class UtilityDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Personal Utility Dashboard - Offline Edition")
        self.root.geometry("900x700")
        
        # Create notebook (tabs)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Create different utility tabs
        self.create_file_manager_tab()
        self.create_text_tools_tab()
        self.create_calculator_tab()
        self.create_notes_tab()
        self.create_system_info_tab()
        
    def create_file_manager_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="📁 File Manager")
        
        # Bulk Rename Section
        ttk.Label(tab, text="Bulk File Renamer", font=('Arial', 14, 'bold')).pack(pady=10)
        
        frame1 = ttk.Frame(tab)
        frame1.pack(pady=5, padx=20, fill='x')
        
        ttk.Button(frame1, text="Select Folder", command=self.select_folder_rename).pack(side='left', padx=5)
        self.folder_label = ttk.Label(frame1, text="No folder selected")
        self.folder_label.pack(side='left', padx=5)
        
        frame2 = ttk.Frame(tab)
        frame2.pack(pady=5, padx=20, fill='x')
        
        ttk.Label(frame2, text="Prefix:").pack(side='left')
        self.prefix_entry = ttk.Entry(frame2, width=20)
        self.prefix_entry.pack(side='left', padx=5)
        
        ttk.Label(frame2, text="Start Number:").pack(side='left', padx=(10,0))
        self.start_num_entry = ttk.Entry(frame2, width=10)
        self.start_num_entry.insert(0, "1")
        self.start_num_entry.pack(side='left', padx=5)
        
        ttk.Button(frame2, text="Rename Files", command=self.bulk_rename_files).pack(side='left', padx=10)
        
        # File Organizer Section
        ttk.Separator(tab, orient='horizontal').pack(fill='x', pady=20)
        ttk.Label(tab, text="File Organizer by Type", font=('Arial', 14, 'bold')).pack(pady=10)
        
        frame3 = ttk.Frame(tab)
        frame3.pack(pady=5, padx=20, fill='x')
        
        ttk.Button(frame3, text="Select Folder to Organize", command=self.organize_files).pack(side='left', padx=5)
        ttk.Label(frame3, text="(Creates subfolders: Images, Documents, Videos, Audio, Archives, Others)").pack(side='left')
        
        # Duplicate Finder
        ttk.Separator(tab, orient='horizontal').pack(fill='x', pady=20)
        ttk.Label(tab, text="Duplicate File Finder", font=('Arial', 14, 'bold')).pack(pady=10)
        
        frame4 = ttk.Frame(tab)
        frame4.pack(pady=5, padx=20, fill='x')
        
        ttk.Button(frame4, text="Find Duplicates", command=self.find_duplicates).pack(side='left', padx=5)
        
        self.dup_text = scrolledtext.ScrolledText(tab, height=10, width=100)
        self.dup_text.pack(pady=10, padx=20)
        
        self.selected_folder = None
        
    def create_text_tools_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="📝 Text Tools")
        
        ttk.Label(tab, text="Text Transformation Tools", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Input text
        ttk.Label(tab, text="Input Text:").pack(anchor='w', padx=20)
        self.input_text = scrolledtext.ScrolledText(tab, height=10, width=100)
        self.input_text.pack(pady=5, padx=20)
        
        # Buttons
        button_frame = ttk.Frame(tab)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="UPPERCASE", command=lambda: self.transform_text('upper')).pack(side='left', padx=5)
        ttk.Button(button_frame, text="lowercase", command=lambda: self.transform_text('lower')).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Title Case", command=lambda: self.transform_text('title')).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Count Words", command=self.count_words).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Remove Duplicates", command=self.remove_duplicate_lines).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Sort Lines", command=self.sort_lines).pack(side='left', padx=5)
        
        # Output text
        ttk.Label(tab, text="Output Text:").pack(anchor='w', padx=20, pady=(10,0))
        self.output_text = scrolledtext.ScrolledText(tab, height=10, width=100)
        self.output_text.pack(pady=5, padx=20)
        
    def create_calculator_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="🔢 Calculator")
        
        ttk.Label(tab, text="Multi-Purpose Calculator", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Basic Calculator
        calc_frame = ttk.LabelFrame(tab, text="Basic Calculator", padding=10)
        calc_frame.pack(pady=10, padx=20, fill='x')
        
        self.calc_display = ttk.Entry(calc_frame, font=('Arial', 18), justify='right')
        self.calc_display.pack(fill='x', pady=5)
        
        buttons = [
            ['7', '8', '9', '/'],
            ['4', '5', '6', '*'],
            ['1', '2', '3', '-'],
            ['0', '.', '=', '+'],
            ['C', '(', ')', 'Clear']
        ]
        
        for row in buttons:
            btn_frame = ttk.Frame(calc_frame)
            btn_frame.pack()
            for btn_text in row:
                if btn_text == '=':
                    cmd = self.calculate
                elif btn_text == 'C' or btn_text == 'Clear':
                    cmd = self.clear_calc
                else:
                    cmd = lambda x=btn_text: self.calc_click(x)
                
                ttk.Button(btn_frame, text=btn_text, width=8, command=cmd).pack(side='left', padx=2, pady=2)
        
        # Unit Converter
        conv_frame = ttk.LabelFrame(tab, text="Unit Converter", padding=10)
        conv_frame.pack(pady=10, padx=20, fill='x')
        
        conv_input_frame = ttk.Frame(conv_frame)
        conv_input_frame.pack(fill='x', pady=5)
        
        self.conv_value = ttk.Entry(conv_input_frame, width=20)
        self.conv_value.pack(side='left', padx=5)
        
        self.conv_type = ttk.Combobox(conv_input_frame, values=['Celsius to Fahrenheit', 'Fahrenheit to Celsius', 
                                                                  'KM to Miles', 'Miles to KM', 'KG to LBS', 'LBS to KG'], width=20)
        self.conv_type.pack(side='left', padx=5)
        self.conv_type.current(0)
        
        ttk.Button(conv_input_frame, text="Convert", command=self.convert_unit).pack(side='left', padx=5)
        
        self.conv_result = ttk.Label(conv_frame, text="Result: ", font=('Arial', 12))
        self.conv_result.pack(pady=5)
        
    def create_notes_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="📔 Quick Notes")
        
        ttk.Label(tab, text="Quick Notes & Tasks", font=('Arial', 14, 'bold')).pack(pady=10)
        
        button_frame = ttk.Frame(tab)
        button_frame.pack(pady=5)
        
        ttk.Button(button_frame, text="💾 Save Note", command=self.save_note).pack(side='left', padx=5)
        ttk.Button(button_frame, text="📂 Load Note", command=self.load_note).pack(side='left', padx=5)
        ttk.Button(button_frame, text="🆕 New Note", command=self.new_note).pack(side='left', padx=5)
        
        self.notes_text = scrolledtext.ScrolledText(tab, height=30, width=100, font=('Consolas', 11))
        self.notes_text.pack(pady=10, padx=20, fill='both', expand=True)
        
        # Add timestamp button
        ttk.Button(tab, text="📅 Insert Timestamp", command=self.insert_timestamp).pack(pady=5)
        
    def create_system_info_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="💻 System Info")
        
        ttk.Label(tab, text="System Information", font=('Arial', 14, 'bold')).pack(pady=10)
        
        ttk.Button(tab, text="🔄 Refresh System Info", command=self.get_system_info).pack(pady=10)
        
        self.sys_info_text = scrolledtext.ScrolledText(tab, height=30, width=100, font=('Consolas', 10))
        self.sys_info_text.pack(pady=10, padx=20, fill='both', expand=True)
        
        self.get_system_info()
    
    # File Manager Functions
    def select_folder_rename(self):
        folder = filedialog.askdirectory()
        if folder:
            self.selected_folder = folder
            self.folder_label.config(text=f"Selected: {os.path.basename(folder)}")
    
    def bulk_rename_files(self):
        if not self.selected_folder:
            messagebox.showwarning("Warning", "Please select a folder first!")
            return
        
        prefix = self.prefix_entry.get()
        if not prefix:
            messagebox.showwarning("Warning", "Please enter a prefix!")
            return
        
        try:
            start_num = int(self.start_num_entry.get())
        except:
            messagebox.showwarning("Warning", "Please enter a valid start number!")
            return
        
        files = [f for f in os.listdir(self.selected_folder) if os.path.isfile(os.path.join(self.selected_folder, f))]
        
        count = 0
        for i, filename in enumerate(files, start=start_num):
            ext = os.path.splitext(filename)[1]
            old_path = os.path.join(self.selected_folder, filename)
            new_name = f"{prefix}_{i:03d}{ext}"
            new_path = os.path.join(self.selected_folder, new_name)
            
            try:
                os.rename(old_path, new_path)
                count += 1
            except Exception as e:
                print(f"Error renaming {filename}: {e}")
        
        messagebox.showinfo("Success", f"Renamed {count} files!")
    
    def organize_files(self):
        folder = filedialog.askdirectory()
        if not folder:
            return
        
        categories = {
            'Images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp'],
            'Documents': ['.pdf', '.doc', '.docx', '.txt', '.xls', '.xlsx', '.ppt', '.pptx', '.odt'],
            'Videos': ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'],
            'Audio': ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a'],
            'Archives': ['.zip', '.rar', '.7z', '.tar', '.gz'],
            'Code': ['.py', '.js', '.html', '.css', '.java', '.cpp', '.c', '.php']
        }
        
        # Create category folders
        for category in categories:
            category_path = os.path.join(folder, category)
            os.makedirs(category_path, exist_ok=True)
        
        others_path = os.path.join(folder, 'Others')
        os.makedirs(others_path, exist_ok=True)
        
        moved = 0
        for filename in os.listdir(folder):
            file_path = os.path.join(folder, filename)
            
            if os.path.isfile(file_path):
                ext = os.path.splitext(filename)[1].lower()
                moved_file = False
                
                for category, extensions in categories.items():
                    if ext in extensions:
                        dest = os.path.join(folder, category, filename)
                        try:
                            shutil.move(file_path, dest)
                            moved += 1
                            moved_file = True
                            break
                        except Exception as e:
                            print(f"Error moving {filename}: {e}")
                
                if not moved_file and ext:
                    dest = os.path.join(others_path, filename)
                    try:
                        shutil.move(file_path, dest)
                        moved += 1
                    except Exception as e:
                        print(f"Error moving {filename}: {e}")
        
        messagebox.showinfo("Success", f"Organized {moved} files into categories!")
    
    def find_duplicates(self):
        folder = filedialog.askdirectory()
        if not folder:
            return
        
        self.dup_text.delete(1.0, tk.END)
        self.dup_text.insert(tk.END, "Searching for duplicates...\n\n")
        self.root.update()
        
        files_by_size = {}
        
        for root, dirs, files in os.walk(folder):
            for filename in files:
                filepath = os.path.join(root, filename)
                try:
                    size = os.path.getsize(filepath)
                    if size in files_by_size:
                        files_by_size[size].append(filepath)
                    else:
                        files_by_size[size] = [filepath]
                except:
                    pass
        
        duplicates = {size: paths for size, paths in files_by_size.items() if len(paths) > 1}
        
        self.dup_text.delete(1.0, tk.END)
        
        if duplicates:
            self.dup_text.insert(tk.END, f"Found {len(duplicates)} groups of potential duplicates:\n\n")
            for size, paths in duplicates.items():
                self.dup_text.insert(tk.END, f"Size: {size} bytes ({len(paths)} files)\n")
                for path in paths:
                    self.dup_text.insert(tk.END, f"  - {path}\n")
                self.dup_text.insert(tk.END, "\n")
        else:
            self.dup_text.insert(tk.END, "No duplicates found!")
    
    # Text Tools Functions
    def transform_text(self, mode):
        text = self.input_text.get(1.0, tk.END)
        if mode == 'upper':
            result = text.upper()
        elif mode == 'lower':
            result = text.lower()
        elif mode == 'title':
            result = text.title()
        
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, result)
    
    def count_words(self):
        text = self.input_text.get(1.0, tk.END)
        words = len(text.split())
        chars = len(text)
        lines = text.count('\n')
        
        result = f"Words: {words}\nCharacters: {chars}\nLines: {lines}"
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, result)
    
    def remove_duplicate_lines(self):
        text = self.input_text.get(1.0, tk.END)
        lines = text.split('\n')
        unique_lines = list(dict.fromkeys(lines))
        result = '\n'.join(unique_lines)
        
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, result)
    
    def sort_lines(self):
        text = self.input_text.get(1.0, tk.END)
        lines = text.split('\n')
        lines.sort()
        result = '\n'.join(lines)
        
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, result)
    
    # Calculator Functions
    def calc_click(self, value):
        current = self.calc_display.get()
        self.calc_display.delete(0, tk.END)
        self.calc_display.insert(0, current + str(value))
    
    def calculate(self):
        try:
            result = eval(self.calc_display.get())
            self.calc_display.delete(0, tk.END)
            self.calc_display.insert(0, str(result))
        except:
            self.calc_display.delete(0, tk.END)
            self.calc_display.insert(0, "Error")
    
    def clear_calc(self):
        self.calc_display.delete(0, tk.END)
    
    def convert_unit(self):
        try:
            value = float(self.conv_value.get())
            conv_type = self.conv_type.get()
            
            if conv_type == 'Celsius to Fahrenheit':
                result = (value * 9/5) + 32
                self.conv_result.config(text=f"Result: {result:.2f} °F")
            elif conv_type == 'Fahrenheit to Celsius':
                result = (value - 32) * 5/9
                self.conv_result.config(text=f"Result: {result:.2f} °C")
            elif conv_type == 'KM to Miles':
                result = value * 0.621371
                self.conv_result.config(text=f"Result: {result:.2f} miles")
            elif conv_type == 'Miles to KM':
                result = value * 1.60934
                self.conv_result.config(text=f"Result: {result:.2f} km")
            elif conv_type == 'KG to LBS':
                result = value * 2.20462
                self.conv_result.config(text=f"Result: {result:.2f} lbs")
            elif conv_type == 'LBS to KG':
                result = value * 0.453592
                self.conv_result.config(text=f"Result: {result:.2f} kg")
        except:
            self.conv_result.config(text="Error: Invalid input")
    
    # Notes Functions
    def save_note(self):
        file = filedialog.asksaveasfilename(defaultextension=".txt", 
                                           filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if file:
            with open(file, 'w') as f:
                f.write(self.notes_text.get(1.0, tk.END))
            messagebox.showinfo("Success", "Note saved!")
    
    def load_note(self):
        file = filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if file:
            with open(file, 'r') as f:
                self.notes_text.delete(1.0, tk.END)
                self.notes_text.insert(1.0, f.read())
    
    def new_note(self):
        if self.notes_text.get(1.0, tk.END).strip():
            if messagebox.askyesno("Confirm", "Clear current note?"):
                self.notes_text.delete(1.0, tk.END)
        else:
            self.notes_text.delete(1.0, tk.END)
    
    def insert_timestamp(self):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.notes_text.insert(tk.INSERT, f"\n[{timestamp}]\n")
    
    # System Info Functions
    def get_system_info(self):
        self.sys_info_text.delete(1.0, tk.END)
        
        info = []
        info.append("=" * 60)
        info.append("SYSTEM INFORMATION")
        info.append("=" * 60)
        info.append(f"\nTimestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        # OS Info
        import platform
        info.append("\n--- Operating System ---")
        info.append(f"OS: {platform.system()} {platform.release()}")
        info.append(f"Version: {platform.version()}")
        info.append(f"Machine: {platform.machine()}")
        info.append(f"Processor: {platform.processor()}")
        info.append(f"Architecture: {platform.architecture()[0]}")
        
        # Python Info
        info.append("\n--- Python Environment ---")
        info.append(f"Python Version: {platform.python_version()}")
        info.append(f"Python Implementation: {platform.python_implementation()}")
        
        # Disk Info
        info.append("\n--- Disk Information ---")
        try:
            import psutil
            partitions = psutil.disk_partitions()
            for partition in partitions:
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    info.append(f"\nDrive: {partition.device}")
                    info.append(f"  Mountpoint: {partition.mountpoint}")
                    info.append(f"  File System: {partition.fstype}")
                    info.append(f"  Total: {usage.total / (1024**3):.2f} GB")
                    info.append(f"  Used: {usage.used / (1024**3):.2f} GB ({usage.percent}%)")
                    info.append(f"  Free: {usage.free / (1024**3):.2f} GB")
                except:
                    pass
        except ImportError:
            info.append("(Install psutil for detailed disk info: pip install psutil)")
        
        # Current Directory
        info.append("\n--- Current Directory ---")
        info.append(f"Working Directory: {os.getcwd()}")
        
        # Environment Variables (selected)
        info.append("\n--- Selected Environment Variables ---")
        env_vars = ['USERNAME', 'COMPUTERNAME', 'USERPROFILE', 'PATH']
        for var in env_vars:
            value = os.environ.get(var, 'Not set')
            if var == 'PATH':
                info.append(f"\n{var}:")
                for path in value.split(';')[:5]:
                    info.append(f"  {path}")
                info.append("  ...")
            else:
                info.append(f"{var}: {value}")
        
        info.append("\n" + "=" * 60)
        
        self.sys_info_text.insert(1.0, '\n'.join(info))

if __name__ == "__main__":
    root = tk.Tk()
    app = UtilityDashboard(root)
    root.mainloop()