import os
import re
import gc
import subprocess
import threading
from collections import Counter
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ==== Default Configurable PARAMS ====
IN_OUT_RRANGE = 500
EXPM = 2

MARGN_INC_start = 6
MARGN_INC_end = 6

USPD1_start = 10
USPD1_end = 12

USPD5_start = 10
USPD5_end = 12
stt = 0.000125
BLQ = 75
EXPCost_S = 14195
EXPCost_B = 4495

DEFAULT_INPUT_DIR = r'C:\Users\rahul\OneDrive\Desktop\INFRA\logs\logs'
DEFAULT_OUTPUT_BASE_DIR = r'C:\Users\rahul\OneDrive\Desktop\INFRA\logs\LOG_OUTPUTS'

re_strike_dte = re.compile(r'Strike1\s*(\d+)\s*Strike2\s*(\d+).*?dte\s*([\d.]+)')
re_LTP = re.compile(r'LTP\s*([\d.]+)')
re_token = re.compile(r'Token:\s*(\d+)\s+BID\s+([\d-]+),\s+ASK\s+([\d-]+)')

def generate_best_prediction(base_path):
    case1_data = []
    case5_data = []

    # Read data from Combination_Summary.txt files in output folders
    for folder_name in os.listdir(base_path):
        folder_path = os.path.join(base_path, folder_name)
        if os.path.isdir(folder_path) and (folder_name.endswith("Case1") or folder_name.endswith("Case5")):
            file_path = os.path.join(folder_path, "Combination_Summary.txt")
            if os.path.isfile(file_path):
                with open(file_path, "r") as f:
                    lines = f.readlines()
                    if len(lines) > 1:
                        first_data_line = lines[1].strip()
                        parts = [p.strip() for p in first_data_line.split("|")]
                        if len(parts) == 3:
                            combination, filled_count, cancelled = parts
                            if folder_name.endswith("Case1"):
                                case1_data.append((folder_name, combination, filled_count, cancelled))
                            else:  # Case5
                                case5_data.append((folder_name, combination, filled_count, cancelled))

    def most_used_combination(data):
        comb_counter = Counter(row[1] for row in data)
        if comb_counter:
            return comb_counter.most_common(1)[0][0]
        return None

    most_used_case1 = most_used_combination(case1_data)
    most_used_case5 = most_used_combination(case5_data)

    # Write best_prediction.txt
    output_file = os.path.join(base_path, "best_prediction.txt")
    with open(output_file, "w") as out_file:
        # Case1 entries
        out_file.write("Folder Name         | Combination  | Filled Count | Cancelled \n")
        for row in case1_data:
            out_file.write(f"{row[0]}| {row[1]:<12}| {row[2]:>11} | {row[3]:>9}\n")
        out_file.write("\nMost used Case is \n\n")
        out_file.write("Folder Name         | Combination  |\n")
        if case1_data:
            out_file.write(f"{case1_data[0][0]}| {most_used_case1:<12}|\n")
        else:
            out_file.write("No Case1 data found\n")

        out_file.write("\n\n")

        # Case5 entries
        out_file.write("Folder Name         | Combination  | Filled Count | Cancelled \n")
        for row in case5_data:
            out_file.write(f"{row[0]}| {row[1]:<12}| {row[2]:>11} | {row[3]:>9}\n")
        out_file.write("\nMost used Case is \n\n")
        out_file.write("Folder Name         | Combination  |\n")
        if case5_data:
            out_file.write(f"{case5_data[0][0]}| {most_used_case5:<12}|\n")
        else:
            out_file.write("No Case5 data found\n")

    print("best_prediction.txt created successfully.")
    return output_file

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

class LogProcessorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Log File Processor")
        self.geometry("1100x750")
        self.protocol("WM_DELETE_WINDOW", self.terminate_processing)

        # Processing control flag
        self.processing = False

        # Sidebar
        self.sidebar = tk.Frame(self, width=320, bg="#f0f0f0", relief='sunken', borderwidth=1)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)

        # Main area
        self.main_area = tk.Frame(self, bg="white")
        self.main_area.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Parameters as StringVars for entry edits (user editable)
        self.param_vars = {
            "IN_OUT_RRANGE": tk.StringVar(value=str(IN_OUT_RRANGE)),
            "EXPM": tk.StringVar(value=str(EXPM)),
            "MARGN_INC_start": tk.StringVar(value=str(MARGN_INC_start)),
            "MARGN_INC_end": tk.StringVar(value=str(MARGN_INC_end)),
            "USPD1_start": tk.StringVar(value=str(USPD1_start)),
            "USPD1_end": tk.StringVar(value=str(USPD1_end)),
            "USPD5_start": tk.StringVar(value=str(USPD5_start)),
            "USPD5_end": tk.StringVar(value=str(USPD5_end)),
            "stt": tk.StringVar(value=str(stt)),
            "BLQ": tk.StringVar(value=str(BLQ)),
            "EXPCost_S": tk.StringVar(value=str(EXPCost_S)),
            "EXPCost_B": tk.StringVar(value=str(EXPCost_B)),
        }

        self.selected_input_dir = tk.StringVar(value=DEFAULT_INPUT_DIR)
        self.selected_output_dir = tk.StringVar(value=DEFAULT_OUTPUT_BASE_DIR)
        self.file_vars = {}
        self.best_prediction_path = None

        self.create_sidebar_widgets()
        self.create_main_area_widgets()

        self.load_files_list()

    def create_sidebar_widgets(self):
        tk.Label(self.sidebar, text="Parameters (Editable)", font=("Arial", 14, "bold"), bg="#f0f0f0").pack(pady=10)

        param_frame = tk.Frame(self.sidebar, bg="#f0f0f0")
        param_frame.pack(padx=10, pady=5, fill=tk.X)

        for key in ["IN_OUT_RRANGE","EXPM",
                    "MARGN_INC_start","MARGN_INC_end",
                    "USPD1_start","USPD1_end",
                    "USPD5_start","USPD5_end",
                    "stt","BLQ","EXPCost_S","EXPCost_B"]:
            frame = tk.Frame(param_frame, bg="#f0f0f0")
            frame.pack(anchor='w', pady=4, fill=tk.X)
            tk.Label(frame, text=key+":", bg="#f0f0f0", font=("Arial", 10, "bold"), width=15, anchor='w').pack(side=tk.LEFT)
            entry = tk.Entry(frame, textvariable=self.param_vars[key], width=10)
            entry.pack(side=tk.LEFT)

        # Input Directory
        tk.Label(self.sidebar, text="Input Folder", bg="#f0f0f0", font=("Arial", 12, "bold")).pack(pady=(15, 3))
        input_dir_frame = tk.Frame(self.sidebar, bg="#f0f0f0")
        input_dir_frame.pack(fill=tk.X, padx=10)
        tk.Entry(input_dir_frame, textvariable=self.selected_input_dir, width=25, state="readonly").pack(side=tk.LEFT)
        tk.Button(input_dir_frame, text="Select", command=self.select_input_folder).pack(side=tk.LEFT, padx=5)

        # Output Directory
        tk.Label(self.sidebar, text="Output Base Folder", bg="#f0f0f0", font=("Arial", 12, "bold")).pack(pady=(15, 3))
        output_dir_frame = tk.Frame(self.sidebar, bg="#f0f0f0")
        output_dir_frame.pack(fill=tk.X, padx=10)
        tk.Entry(output_dir_frame, textvariable=self.selected_output_dir, width=25, state="readonly").pack(side=tk.LEFT)
        tk.Button(output_dir_frame, text="Select", command=self.select_output_folder).pack(side=tk.LEFT, padx=5)

        # Terminate Processing Button
        self.terminate_btn = tk.Button(self.sidebar, text="Terminate Processing", bg="#d9534f", fg="white",
                                       font=("Arial", 12, "bold"), command=self.terminate_processing)
        self.terminate_btn.pack(pady=25, padx=10, fill=tk.X)

    def create_main_area_widgets(self):
        # Files List header & select all
        top_frame = tk.Frame(self.main_area, bg="white")
        top_frame.pack(fill=tk.X, pady=10)

        tk.Label(top_frame, text="Files in Input Folder", font=("Arial", 13, "bold"), bg="white").pack(side=tk.LEFT, padx=10)
        self.select_all_var = tk.BooleanVar(value=False)
        sel_all_cb = tk.Checkbutton(top_frame, text="Select All", bg="white", variable=self.select_all_var,
                                    command=self.select_all_files)
        sel_all_cb.pack(side=tk.RIGHT, padx=10)

        # Scrollable Frame for file list with keyboard support
        self.files_list_frame = tk.Frame(self.main_area, bg="white", relief='groove', borderwidth=1)
        self.files_list_frame.pack(fill=tk.BOTH, expand=True, padx=10)

        self.canvas = tk.Canvas(self.files_list_frame, bg="white")
        self.scrollbar = ttk.Scrollbar(self.files_list_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="white")

        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        self.canvas_frame = self.canvas.create_window((0,0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Bind keyboard for scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)  # Windows
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)  # Linux scroll up
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)  # Linux scroll down

        # Process Selected Files Button
        self.process_btn = tk.Button(self.main_area, text="Process Selected Files", font=("Arial", 13, "bold"),
                                     bg="#0275d8", fg="white", command=self.start_processing)
        self.process_btn.pack(pady=12, padx=10, anchor="e")

        # Best Prediction Button (hidden initially)
        self.best_pred_btn = tk.Button(self.main_area, text="Best Prediction", font=("Arial", 13, "bold"),
                                      bg="#5cb85c", fg="white", state=tk.DISABLED, command=self.show_best_prediction)
        self.best_pred_btn.pack(pady=8, padx=10, anchor="e")

    def _on_mousewheel(self, event):
        # Cross-platform scroll event
        if event.num == 4 or event.delta > 0:
            self.canvas.yview_scroll(-1, "units")
        elif event.num == 5 or event.delta < 0:
            self.canvas.yview_scroll(1, "units")

    def select_input_folder(self):
        folder_selected = filedialog.askdirectory(initialdir=self.selected_input_dir.get(), title="Select Input Folder")
        if folder_selected:
            self.selected_input_dir.set(folder_selected)
            self.load_files_list()

    def select_output_folder(self):
        folder_selected = filedialog.askdirectory(initialdir=self.selected_output_dir.get(), title="Select Output Base Folder")
        if folder_selected:
            self.selected_output_dir.set(folder_selected)

    def load_files_list(self):
        input_dir = self.selected_input_dir.get()
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.file_vars.clear()
        self.select_all_var.set(False)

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

    def select_all_files(self):
        value = self.select_all_var.get()
        for var in self.file_vars.values():
            var.set(value)

    def terminate_processing(self):
        if self.processing:
            if messagebox.askyesno("Terminate Processing", "Stop processing files now?"):
                self.processing = False
                self.process_btn.config(state=tk.NORMAL)
                self.best_pred_btn.config(state=tk.NORMAL)
        else:
            self.destroy()

    def start_processing(self):
        if self.processing:
            messagebox.showinfo("Processing", "Already processing files. Please wait or terminate.")
            return

        try:
            # Validate parameters
            for key in self.param_vars:
                val = self.param_vars[key].get()
                # Ensure numeric where appropriate
                if key in ["IN_OUT_RRANGE", "EXPM", "MARGN_INC_start", "MARGN_INC_end", "USPD1_start",
                           "USPD1_end", "USPD5_start", "USPD5_end", "BLQ", "EXPCost_S", "EXPCost_B"]:
                    if not val.isdigit():
                        messagebox.showerror("Invalid Parameter", f"{key} must be an integer.")
                        return
                elif key in ["stt"]:
                    try:
                        float(val)
                    except:
                        messagebox.showerror("Invalid Parameter", f"{key} must be a float.")
                        return
        except Exception as e:
            messagebox.showerror("Parameter Error", f"Error validating parameters: {e}")
            return

        # Disable buttons during processing
        self.processing = True
        self.process_btn.config(state=tk.DISABLED)
        self.best_pred_btn.config(state=tk.DISABLED)
        self.terminate_btn.config(state=tk.NORMAL)

        threading.Thread(target=self._process_files_thread, daemon=True).start()

    def _process_files_thread(self):
        selected_files = [fn for fn, var in self.file_vars.items() if var.get()]
        if not selected_files:
            messagebox.showwarning("No Files Selected", "Please select at least one file to process.")
            self.processing = False
            self.process_btn.config(state=tk.NORMAL)
            return

        input_dir = self.selected_input_dir.get()
        output_base_dir = self.selected_output_dir.get()

        # Update parameter globals from UI
        global IN_OUT_RRANGE, EXPM, MARGN_INC_start, MARGN_INC_end
        global USPD1_start, USPD1_end, USPD5_start, USPD5_end, stt, BLQ, EXPCost_S, EXPCost_B

        IN_OUT_RRANGE = int(self.param_vars["IN_OUT_RRANGE"].get())
        EXPM = int(self.param_vars["EXPM"].get())
        MARGN_INC_start = int(self.param_vars["MARGN_INC_start"].get())
        MARGN_INC_end = int(self.param_vars["MARGN_INC_end"].get())
        USPD1_start = int(self.param_vars["USPD1_start"].get())
        USPD1_end = int(self.param_vars["USPD1_end"].get())
        USPD5_start = int(self.param_vars["USPD5_start"].get())
        USPD5_end = int(self.param_vars["USPD5_end"].get())
        stt = float(self.param_vars["stt"].get())
        BLQ = int(self.param_vars["BLQ"].get())
        EXPCost_S = int(self.param_vars["EXPCost_S"].get())
        EXPCost_B = int(self.param_vars["EXPCost_B"].get())

        best_pred_found = False
        best_pred_path = None

        for filename in selected_files:
            if not self.processing:
                print("Processing terminated by user.")
                break
            filepath = os.path.join(input_dir, filename)
            success, out_dir = self.process_single_log(filepath, output_base_dir)
            if success:
                # Try finding best prediction file in this output directory
                if out_dir and os.path.exists(out_dir):
                    for f in os.listdir(out_dir):
                        if "Best Prediction" in f or "best_prediction" in f or "Best_Prediction" in f:
                            best_pred_found = True
                            best_pred_path = os.path.join(out_dir, f)
            self.update()  # GUI refresh during processing

        gc.collect()

        self.processing = False
        self.process_btn.config(state=tk.NORMAL)
        self.terminate_btn.config(state=tk.NORMAL)

        if best_pred_found and best_pred_path:
            self.best_prediction_path = best_pred_path
            self.best_pred_btn.config(state=tk.NORMAL)
            messagebox.showinfo("Processing Complete", "Files processed successfully.\nBest Prediction is available.")
        else:
            self.best_pred_btn.config(state=tk.NORMAL)  # Enable button anyway to let user run generate_best_prediction fresh
            messagebox.showinfo("Processing Complete", "Files processed.\nNo Best Prediction file found but you can generate latest.")

    def process_single_log(self, filename, output_base_dir):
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
            for m_ in margn_range:
                for u_ in uspd_range:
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
                    currentcashInterest = (cash * ((u_ / 100) / 365) * dte)
                    noncashInterest = (LTP * 2 * (EXPM / 100) * ((m_ / 100) / 365) * dte)
                    fairPrice = expense_price + currentcashInterest + noncashInterest + (stt * cash if case == 1 else 0)
                    key = f"M{m_}_U{u_}"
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

    def show_best_prediction(self):
        base_path = self.selected_output_dir.get()
        pred_file = generate_best_prediction(base_path)
        if not os.path.exists(pred_file):
            messagebox.showwarning("File Not Found", "Best Prediction file was not created.")
            return

        # Display best_prediction.txt content in a new scrollable window
        win = tk.Toplevel(self)
        win.title("Best Prediction Details")
        win.geometry("800x600")

        text_area = tk.Text(win, wrap='word', font=("Consolas", 11))
        text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        scrollbar = ttk.Scrollbar(text_area, command=text_area.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        text_area.config(yscrollcommand=scrollbar.set)

        try:
            with open(pred_file, 'r', encoding='utf-8') as bf:
                content = bf.read()
        except Exception as e:
            messagebox.showerror("Read Error", f"Cannot read Best Prediction file:\n{e}")
            win.destroy()
            return

        text_area.insert("1.0", content)
        text_area.config(state=tk.DISABLED)

if __name__ == "__main__":
    app = LogProcessorApp()
    app.mainloop()
