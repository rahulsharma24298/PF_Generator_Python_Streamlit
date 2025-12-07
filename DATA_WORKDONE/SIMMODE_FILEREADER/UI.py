import os
import re
import gc
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ==== Configurable PARAMS ====
IN_OUT_RRANGE = 500
EXPM = 2

MARGN_INC_start = 6
MARGN_INC_end = 6

USPD1_start = 12
USPD1_end = 12

USPD5_start = 12
USPD5_end = 12
stt = 0.000125
BLQ = 75
EXPCost_S = 14195
EXPCost_B = 4495

# Default paths
DEFAULT_INPUT_DIR = r'C:\Users\rahul\OneDrive\Desktop\INFRA\logs\logs'
DEFAULT_OUTPUT_BASE_DIR = r'C:\Users\rahul\OneDrive\Desktop\INFRA\logs\LOG_OUTPUTS'

################################################################################
# Processing logic adapted from your code

re_strike_dte = re.compile(r'Strike1\s*(\d+)\s*Strike2\s*(\d+).*?dte\s*([\d.]+)')
re_LTP = re.compile(r'LTP\s*([\d.]+)')
re_token = re.compile(r'Token:\s*(\d+)\s+BID\s+([\d-]+),\s+ASK\s+([\d-]+)')

def select_case_and_extract(filename):
    case_type = None
    strike1 = strike2 = dte = None
    with open(filename, 'r', encoding='utf-8') as f:
        for line in f:
            if "OPCL param.second OPEN" in line:
                case_type = 1
            elif "OPCL param.second CLOSE" in line:
                case_type = 5
            if strike1 is None or strike2 is None or dte is None:
                m = re_strike_dte.search(line)
                if m:
                    strike1 = float(m.group(1)) / 100
                    strike2 = float(m.group(2)) / 100
                    dte = float(m.group(3))
            if case_type is not None and strike1 is not None and strike2 is not None and dte is not None:
                break
    return case_type, strike1, strike2, dte

def parse_file_once(filename):
    LTP_records = []
    spread_indices = []
    with open(filename, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            m_ltp = re_LTP.search(line)
            if m_ltp:
                LTP_records.append((i, float(m_ltp.group(1)) / 100))
            if "calculateSpread called with mkt_prices:" in line:
                spread_indices.append(i)
    return LTP_records, spread_indices

def get_latest_LTP(line_no, LTP_records):
    for ln, ltp in reversed(LTP_records):
        if ln < line_no:
            return ltp
    return None

def process_single_log(filename, output_base_dir):
    case, strike1, strike2, dte = select_case_and_extract(filename)
    if case not in (1, 5):
        print(f"Skipping file {os.path.basename(filename)} - Unrecognized case: {case}")
        return False, None
    if None in (strike1, strike2, dte):
        print(f"Skipping file {os.path.basename(filename)} - Missing strike or dte data")
        return False, None
    LTP_records, spread_indices = parse_file_once(filename)
    cash = abs(strike1 - strike2)
    basename = os.path.splitext(os.path.basename(filename))[0]
    output_dir = os.path.join(output_base_dir, f"{basename}_Case{case}")
    os.makedirs(output_dir, exist_ok=True)
    comb_stats = {}
    with open(filename, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    uspd_range = range(USPD1_start, USPD1_end + 1) if case == 1 else range(USPD5_start, USPD5_end + 1)
    margn_range = range(MARGN_INC_start, MARGN_INC_end + 1)
    for idx in spread_indices:
        tokens = []
        for j in range(idx + 1, min(idx + 12, len(lines))):
            m = re_token.search(lines[j])
            if m:
                tokens.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
            if len(tokens) >= 4:
                break
        if len(tokens) < 4:
            continue
        LTP = get_latest_LTP(idx, LTP_records)
        if LTP is None:
            continue
        for m in margn_range:
            for u in uspd_range:
                bid = [t[1] / 100 for t in tokens[:4]]
                ask = [t[2] / 100 for t in tokens[:4]]
                diff = abs(strike1 - strike2)
                if case == 1:
                    val = abs((bid[1] + bid[3]) - (ask[0] + ask[2]))
                    mkt_spread = diff - val
                else:
                    val = abs((bid[0] + bid[2]) - (ask[1] + ask[3]))
                    mkt_spread = val - diff
                if case == 1:
                    prices = [
                        (tokens[0][2], EXPCost_B),
                        (tokens[1][1], EXPCost_S),
                        (tokens[2][2], EXPCost_B),
                        (tokens[3][1], EXPCost_S)
                    ]
                else:
                    prices = [
                        (tokens[0][1], EXPCost_S),
                        (tokens[1][2], EXPCost_B),
                        (tokens[2][1], EXPCost_S),
                        (tokens[3][2], EXPCost_B)
                    ]
                expense_price = sum([(p / 100 * cost) / 10000000 for p, cost in prices])
                currentcashInterest = (cash * ((u / 100) / 365) * dte)
                noncashInterest = (LTP * 2 * (EXPM / 100) * ((m / 100) / 365) * dte)
                fairPrice = expense_price + currentcashInterest + noncashInterest + (stt * cash if case == 1 else 0)
                key = f"M{m}_U{u}"
                comb_stats.setdefault(key, [0, 0])
                if mkt_spread > fairPrice:
                    comb_stats[key][0] += 1
                else:
                    comb_stats[key][1] += 1
    if comb_stats:
        summary_path = os.path.join(output_dir, "Combination_Summary.txt")
        with open(summary_path, "w", encoding="utf-8") as sf:
            sf.write("Combination | Filled Count | Cancelled\n")
            sorted_combs = sorted(comb_stats.items(), key=lambda x: x[1][0], reverse=True)
            for comb, counts in sorted_combs:
                sf.write(f"{comb:12} | {counts[0]:12} | {counts[1]:9}\n")
        print(f"Processed {basename} (Case {case}) successfully.")
        return True, output_dir
    else:
        print(f"No valid data found for {basename} (Case {case})")
        return False, None

################################################################################
# GUI Application

class LogProcessorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Log File Processor")
        self.geometry("950x700")
        self.protocol("WM_DELETE_WINDOW", self.on_exit)

        # Parameters side bar frame
        self.sidebar = tk.Frame(self, width=280, bg="#f0f0f0", relief='sunken', borderwidth=1)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)

        # Main area frame
        self.main_area = tk.Frame(self, bg="white")
        self.main_area.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.selected_input_dir = tk.StringVar(value=DEFAULT_INPUT_DIR)
        self.selected_output_dir = tk.StringVar(value=DEFAULT_OUTPUT_BASE_DIR)

        self.file_vars = {}  # filename -> tk.BooleanVar()
        self.processed_output_dirs = []  # List of output folders created after processing

        self.create_sidebar_widgets()
        self.create_main_area_widgets()

        self.load_files_list()  # Load files from default input folder
        self.update_output_folders_dropdown()

    def create_sidebar_widgets(self):
        # Title
        tk.Label(self.sidebar, text="Parameters", font=("Arial", 14, "bold"), bg="#f0f0f0").pack(pady=10)

        # Display params (read-only here, can add customization if needed)
        param_frame = tk.Frame(self.sidebar, bg="#f0f0f0")
        param_frame.pack(padx=10, pady=5, fill=tk.X)

        def make_param_label(name, value):
            frame = tk.Frame(param_frame, bg="#f0f0f0")
            frame.pack(anchor='w', pady=2, fill=tk.X)
            tk.Label(frame, text=name+":", bg="#f0f0f0", font=("Arial", 10, "bold")).pack(side=tk.LEFT)
            tk.Label(frame, text=str(value), bg="#f0f0f0", font=("Arial", 10)).pack(side=tk.LEFT)
        # Show static param values
        make_param_label("IN_OUT_RRANGE", IN_OUT_RRANGE)
        make_param_label("EXPM", EXPM)
        make_param_label("MARGN_INC_start", MARGN_INC_start)
        make_param_label("MARGN_INC_end", MARGN_INC_end)
        make_param_label("USPD1_start", USPD1_start)
        make_param_label("USPD1_end", USPD1_end)
        make_param_label("USPD5_start", USPD5_start)
        make_param_label("USPD5_end", USPD5_end)
        make_param_label("stt", stt)
        make_param_label("BLQ", BLQ)
        make_param_label("EXPCost_S", EXPCost_S)
        make_param_label("EXPCost_B", EXPCost_B)

        # Input Directory Selection
        tk.Label(self.sidebar, text="Input Folder", bg="#f0f0f0", font=("Arial", 12, "bold")).pack(pady=(15,3))
        input_dir_frame = tk.Frame(self.sidebar, bg="#f0f0f0")
        input_dir_frame.pack(fill=tk.X, padx=10)
        tk.Entry(input_dir_frame, textvariable=self.selected_input_dir, width=30, state="readonly").pack(side=tk.LEFT)
        tk.Button(input_dir_frame, text="Select", command=self.select_input_folder).pack(side=tk.LEFT, padx=5)

        # Output Directory Selection
        tk.Label(self.sidebar, text="Output Base Folder", bg="#f0f0f0", font=("Arial", 12, "bold")).pack(pady=(15,3))
        output_dir_frame = tk.Frame(self.sidebar, bg="#f0f0f0")
        output_dir_frame.pack(fill=tk.X, padx=10)
        tk.Entry(output_dir_frame, textvariable=self.selected_output_dir, width=30, state="readonly").pack(side=tk.LEFT)
        tk.Button(output_dir_frame, text="Select", command=self.select_output_folder).pack(side=tk.LEFT, padx=5)

        # Exit Button
        tk.Button(self.sidebar, text="Exit", bg="#d9534f", fg="white", font=("Arial", 12, "bold"), command=self.on_exit).pack(pady=25, padx=10, fill=tk.X)

    def create_main_area_widgets(self):
        # Files List with Select All checkbox
        top_frame = tk.Frame(self.main_area, bg="white")
        top_frame.pack(fill=tk.X, pady=10)

        tk.Label(top_frame, text="Files in Input Folder", font=("Arial", 12, "bold"), bg="white").pack(side=tk.LEFT, padx=10)
        self.select_all_var = tk.BooleanVar()
        select_all_cb = tk.Checkbutton(top_frame, text="Select All", bg="white", variable=self.select_all_var, command=self.select_all_files)
        select_all_cb.pack(side=tk.RIGHT, padx=10)

        # Files list frame
        self.files_list_frame = tk.Frame(self.main_area, bg="white", relief='groove', borderwidth=1)
        self.files_list_frame.pack(fill=tk.BOTH, expand=True, padx=10)

        # Scrollable canvas for checkboxes (for many files)
        self.canvas = tk.Canvas(self.files_list_frame, bg="white")
        self.scrollbar = tk.Scrollbar(self.files_list_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="white")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Process Button
        self.process_btn = tk.Button(self.main_area, text="Process Selected Files", font=("Arial", 12, "bold"),
                                     bg="#0275d8", fg="white", command=self.start_processing)
        self.process_btn.pack(pady=10, padx=10, anchor="e")

        # Separator
        ttk.Separator(self.main_area, orient='horizontal').pack(fill='x')

        # Output folders dropdown and files list for each processed output folder
        bottom_frame = tk.Frame(self.main_area, bg="white")
        bottom_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        tk.Label(bottom_frame, text="Processed Outputs", font=("Arial", 12, "bold"), bg="white").pack(anchor="w")

        dropdown_frame = tk.Frame(bottom_frame, bg="white")
        dropdown_frame.pack(anchor="w", pady=5)

        tk.Label(dropdown_frame, text="Select Output Folder: ", bg="white").pack(side=tk.LEFT)
        self.output_folders_var = tk.StringVar()
        self.output_folders_dropdown = ttk.Combobox(dropdown_frame, textvariable=self.output_folders_var,
                                                    state='readonly', width=40)
        self.output_folders_dropdown.pack(side=tk.LEFT, padx=5)
        self.output_folders_dropdown.bind("<<ComboboxSelected>>", self.load_output_folder_files)

        self.output_files_listbox = tk.Listbox(bottom_frame, height=10)
        self.output_files_listbox.pack(fill=tk.BOTH, expand=True)
        self.output_files_listbox.bind("<Double-Button-1>", self.open_selected_output_file)

        # Best Prediction Button (initially hidden)
        self.best_prediction_path = None
        self.best_pred_btn = tk.Button(bottom_frame, text="Best Prediction", font=("Arial", 12, "bold"),
                                      bg="#5cb85c", fg="white", state=tk.DISABLED,
                                      command=self.open_best_prediction)
        self.best_pred_btn.pack(pady=5, anchor="se")

    # Folder selection dialogs
    def select_input_folder(self):
        folder_selected = filedialog.askdirectory(initialdir=self.selected_input_dir.get(), title="Select Input Folder")
        if folder_selected:
            self.selected_input_dir.set(folder_selected)
            self.load_files_list()

    def select_output_folder(self):
        folder_selected = filedialog.askdirectory(initialdir=self.selected_output_dir.get(), title="Select Output Base Folder")
        if folder_selected:
            self.selected_output_dir.set(folder_selected)
            self.update_output_folders_dropdown()

    # Load files list from input folder with checkboxes
    def load_files_list(self):
        input_dir = self.selected_input_dir.get()
        # Clear old widgets and vars
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.file_vars.clear()
        self.select_all_var.set(False)

        # List .log files only
        try:
            files = sorted([f for f in os.listdir(input_dir) if f.lower().endswith('.log')])
        except Exception as e:
            files = []
            messagebox.showerror("Error", f"Failed to list files in input directory:\n{e}")

        for filename in files:
            var = tk.BooleanVar()
            cb = tk.Checkbutton(self.scrollable_frame, text=filename, bg="white", anchor='w', variable=var)
            cb.pack(fill=tk.X, padx=5, pady=2)
            self.file_vars[filename] = var

    # Select or deselect all files
    def select_all_files(self):
        val = self.select_all_var.get()
        for var in self.file_vars.values():
            var.set(val)

    # Start processing selected files
    def start_processing(self):
        selected_files = [filename for filename, var in self.file_vars.items() if var.get()]
        if not selected_files:
            messagebox.showwarning("No Files Selected", "Please select at least one file to process.")
            return

        input_dir = self.selected_input_dir.get()
        output_base_dir = self.selected_output_dir.get()

        self.process_btn.config(state=tk.DISABLED)
        self.update()
        processed_any = False
        new_output_dirs = []

        # Process files one by one, update UI after each
        for filename in selected_files:
            filepath = os.path.join(input_dir, filename)
            success, out_dir = process_single_log(filepath, output_base_dir)
            if success:
                processed_any = True
                if out_dir not in self.processed_output_dirs:
                    self.processed_output_dirs.append(out_dir)
                    new_output_dirs.append(out_dir)
                self.update_output_folders_dropdown()
                self.output_folders_var.set(out_dir)
                self.load_output_folder_files()
                self.update()

        gc.collect()

        if processed_any:
            # Look for best prediction file in outputs
            self.find_best_prediction_file()
            messagebox.showinfo("Processing Complete", "Selected files processed successfully.")
        else:
            messagebox.showinfo("Processing Result", "No files were processed successfully.")
        self.process_btn.config(state=tk.NORMAL)

    # Update output folders dropdown list
    def update_output_folders_dropdown(self):
        # Refresh existing folder list by scanning output base dir
        base_dir = self.selected_output_dir.get()
        if not os.path.exists(base_dir):
            self.processed_output_dirs = []
            self.output_folders_dropdown['values'] = []
            self.output_files_listbox.delete(0, tk.END)
            return
        folders = []
        for entry in os.listdir(base_dir):
            folder_full = os.path.join(base_dir, entry)
            if os.path.isdir(folder_full):
                folders.append(folder_full)
        # Add new folders found that are not in list already
        for folder in folders:
            if folder not in self.processed_output_dirs:
                self.processed_output_dirs.append(folder)
        # Sort to show nicely
        self.processed_output_dirs.sort()
        self.output_folders_dropdown['values'] = self.processed_output_dirs
        if self.processed_output_dirs:
            # select first by default if none selected
            if not self.output_folders_var.get() or self.output_folders_var.get() not in self.processed_output_dirs:
                self.output_folders_var.set(self.processed_output_dirs[0])
                self.load_output_folder_files()

    # Load files for selected output folder into listbox
    def load_output_folder_files(self, event=None):
        folder = self.output_folders_var.get()
        self.output_files_listbox.delete(0, tk.END)
        if not folder or not os.path.exists(folder):
            return
        try:
            files = sorted(os.listdir(folder))
            for f in files:
                # Show all files
                self.output_files_listbox.insert(tk.END, f)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to list files in output folder:\n{e}")

    # Open selected file in output files listbox when double-clicked
    def open_selected_output_file(self, event=None):
        folder = self.output_folders_var.get()
        selection = self.output_files_listbox.curselection()
        if not selection or not folder:
            return
        filename = self.output_files_listbox.get(selection[0])
        file_path = os.path.join(folder, filename)
        if os.path.exists(file_path):
            try:
                # Open with default associated application
                if os.name == 'nt':
                    os.startfile(file_path)
                elif os.name == 'posix':
                    subprocess.run(['xdg-open', file_path])
                else:
                    messagebox.showinfo("Unsupported OS", "Cannot open files on this OS.")
            except Exception as e:
                messagebox.showerror("Open File Error", f"Failed to open file:\n{e}")
        else:
            messagebox.showwarning("File Not Found", "Selected file does not exist.")

    # Locate best prediction file from processed output folders
    def find_best_prediction_file(self):
        # Assuming "Best Prediction" file is in output folders - search for keywords in file names
        self.best_prediction_path = None
        for folder in self.processed_output_dirs:
            if not os.path.exists(folder):
                continue
            for f in os.listdir(folder):
                if "Best Prediction" in f or "Best_Prediction" in f or "best_prediction" in f:
                    self.best_prediction_path = os.path.join(folder, f)
                    break
            if self.best_prediction_path:
                break
        if self.best_prediction_path and os.path.exists(self.best_prediction_path):
            self.best_pred_btn.config(state=tk.NORMAL)
        else:
            # No best prediction file found
            self.best_pred_btn.config(state=tk.DISABLED)

    # Open best prediction file
    def open_best_prediction(self):
        if self.best_prediction_path and os.path.exists(self.best_prediction_path):
            try:
                if os.name == 'nt':
                    os.startfile(self.best_prediction_path)
                elif os.name == 'posix':
                    subprocess.run(['xdg-open', self.best_prediction_path])
                else:
                    messagebox.showinfo("Unsupported OS", "Cannot open files on this OS.")
            except Exception as e:
                messagebox.showerror("Open File Error", f"Failed to open file:\n{e}")
        else:
            messagebox.showwarning("File Not Found", "Best Prediction file not found.")

    # Exit application immediately - terminate UI and run mode
    def on_exit(self):
        if messagebox.askokcancel("Exit", "Do you want to exit the application?"):
            self.destroy()

if __name__ == "__main__":
    app = LogProcessorApp()
    app.mainloop()
