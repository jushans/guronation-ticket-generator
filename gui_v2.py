"""
Raffle Ticket Generator v2 — GUI
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os

from generator_v2 import generate_from_excel, A4, FOLIO

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Raffle Ticket Generator v2")
        self.geometry("540x720")
        self.resizable(False, False)

        # Excel
        ctk.CTkLabel(self, text="Excel file  (A = name, B = institution, C = ticket no)").pack(anchor="w", padx=20, pady=(16, 0))
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=4)
        self.excel_var = ctk.StringVar()
        ctk.CTkEntry(row, textvariable=self.excel_var, width=360).pack(side="left")
        ctk.CTkButton(row, text="Browse", width=80, command=self.browse_excel).pack(side="left", padx=8)

        # Template
        ctk.CTkLabel(self, text="Template PNG").pack(anchor="w", padx=20, pady=(12, 0))
        row2 = ctk.CTkFrame(self, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=4)
        self.template_var = ctk.StringVar(value="templates/noribbon-rband/emerald.png")
        ctk.CTkEntry(row2, textvariable=self.template_var, width=360).pack(side="left")
        ctk.CTkButton(row2, text="Browse", width=80, command=self.browse_template).pack(side="left", padx=8)

        # QR
        self.qr_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(self, text="Add QR code", variable=self.qr_var, command=self.toggle_qr).pack(anchor="w", padx=20, pady=(12, 0))

        self.qr_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.qr_frame.pack(fill="x", padx=20, pady=4)
        ctk.CTkLabel(self.qr_frame, text="Link").pack(side="left")
        self.link_var = ctk.StringVar(value="https://bit.ly/G2026e-invites")
        self.link_entry = ctk.CTkEntry(self.qr_frame, textvariable=self.link_var, width=340)
        self.link_entry.pack(side="left", padx=8)
        self.qr_frame.pack_forget()

        # Paper + grid
        row3 = ctk.CTkFrame(self, fg_color="transparent")
        row3.pack(fill="x", padx=20, pady=8)
        ctk.CTkLabel(row3, text="Paper").pack(side="left")
        self.paper_var = ctk.StringVar(value="A4")
        ctk.CTkOptionMenu(row3, variable=self.paper_var, values=["A4", "Folio"], width=100).pack(side="left", padx=8)
        ctk.CTkLabel(row3, text="Cols").pack(side="left", padx=(12, 0))
        self.cols_var = ctk.StringVar(value="3")
        ctk.CTkEntry(row3, textvariable=self.cols_var, width=40).pack(side="left", padx=4)
        ctk.CTkLabel(row3, text="Rows").pack(side="left", padx=(8, 0))
        self.rows_var = ctk.StringVar(value="2")
        ctk.CTkEntry(row3, textvariable=self.rows_var, width=40).pack(side="left", padx=4)

        # Number length
        row4 = ctk.CTkFrame(self, fg_color="transparent")
        row4.pack(fill="x", padx=20, pady=4)
        ctk.CTkLabel(row4, text="Ticket number digits").pack(side="left")
        self.length_var = ctk.StringVar(value="5")
        ctk.CTkEntry(row4, textvariable=self.length_var, width=50).pack(side="left", padx=8)

        # Output
        ctk.CTkLabel(self, text="Output PDF").pack(anchor="w", padx=20, pady=(12, 0))
        row5 = ctk.CTkFrame(self, fg_color="transparent")
        row5.pack(fill="x", padx=20, pady=4)
        self.output_var = ctk.StringVar(value="raffle_tickets.pdf")
        ctk.CTkEntry(row5, textvariable=self.output_var, width=360).pack(side="left")
        ctk.CTkButton(row5, text="Browse", width=80, command=self.browse_output).pack(side="left", padx=8)

        # Progress
        self.progress = ctk.CTkProgressBar(self, width=480)
        self.progress.pack(padx=20, pady=(16, 4))
        self.progress.set(0)
        self.status = ctk.CTkLabel(self, text="Ready")
        self.status.pack()

        # Button
        ctk.CTkButton(self, text="Generate PDF", width=200, command=self.do_generate).pack(pady=16)

    def browse_excel(self):
        path = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx *.xls"), ("All", "*.*")])
        if path:
            self.excel_var.set(path)

    def browse_template(self):
        path = filedialog.askopenfilename(filetypes=[("PNG", "*.png"), ("All", "*.*")])
        if path:
            self.template_var.set(path)

    def browse_output(self):
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if path:
            self.output_var.set(path)

    def toggle_qr(self):
        if self.qr_var.get():
            self.qr_frame.pack(fill="x", padx=20, pady=4, after=self.qr_frame.master.winfo_children()[6])
        else:
            self.qr_frame.pack_forget()

    def _paper(self):
        return FOLIO if self.paper_var.get() == "Folio" else A4

    def _update_progress(self, current, total):
        self.progress.set(current / total)
        self.status.configure(text=f"Generating {current}/{total}")
        self.update_idletasks()

    def do_generate(self):
        if not self.excel_var.get():
            messagebox.showerror("Error", "Pick an Excel file")
            return
        self.progress.set(0)
        self.status.configure(text="Starting…")
        threading.Thread(target=self._generate, daemon=True).start()

    def _generate(self):
        try:
            out = generate_from_excel(
                excel_path=self.excel_var.get(),
                template_path=self.template_var.get(),
                qr_link=self.link_var.get(),
                include_qr=self.qr_var.get(),
                page_size=self._paper(),
                cols=int(self.cols_var.get()),
                rows=int(self.rows_var.get()),
                output_file=self.output_var.get(),
                number_length=int(self.length_var.get()),
                progress_callback=lambda c, t: self.after(0, self._update_progress, c, t),
            )
            self.after(0, lambda: self.status.configure(text=f"Done → {os.path.basename(out)}"))
            self.after(0, lambda: messagebox.showinfo("Done", f"Saved {out}"))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Error", str(e)))
            self.after(0, lambda: self.status.configure(text="Error"))


if __name__ == "__main__":
    app = App()
    app.mainloop()