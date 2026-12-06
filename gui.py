"""
Raffle Ticket Generator — GUI
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os

from generator_eff import (
    generate_tickets,
    get_ticket_image,
    make_numbered_ticket,
    A4,
    FOLIO,
    NUMBER_POSITIONS,
    TICKET_BBOX,
)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Raffle Ticket Generator")
        self.geometry("520x680")
        self.resizable(False, False)

        # --- Template ---
        ctk.CTkLabel(self, text="Template PNG").pack(anchor="w", padx=20, pady=(16, 0))
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=4)
        self.template_var = ctk.StringVar(value="templates/ribbon/2.png")
        ctk.CTkEntry(row, textvariable=self.template_var, width=360).pack(side="left")
        ctk.CTkButton(row, text="Browse", width=80, command=self.browse_template).pack(side="left", padx=8)

        # --- Numbers ---
        ctk.CTkLabel(self, text="Numbers  (e.g. 1, 2, 44  or  1-100)").pack(anchor="w", padx=20, pady=(12, 0))
        self.numbers_var = ctk.StringVar(value="1, 2, 44")
        ctk.CTkEntry(self, textvariable=self.numbers_var, width=460).pack(padx=20, pady=4)

        # --- Prefix + Length ---
        row2 = ctk.CTkFrame(self, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=4)
        ctk.CTkLabel(row2, text="Prefix").pack(side="left")
        self.prefix_var = ctk.StringVar(value="")
        ctk.CTkEntry(row2, textvariable=self.prefix_var, width=100).pack(side="left", padx=8)
        ctk.CTkLabel(row2, text="Leading zeros").pack(side="left", padx=(16, 0))
        self.length_var = ctk.StringVar(value="5")
        ctk.CTkEntry(row2, textvariable=self.length_var, width=50).pack(side="left", padx=8)

        # --- Font sizes ---
        row3 = ctk.CTkFrame(self, fg_color="transparent")
        row3.pack(fill="x", padx=20, pady=4)
        ctk.CTkLabel(row3, text="Font band").pack(side="left")
        self.font_band = ctk.StringVar(value="40")
        ctk.CTkEntry(row3, textvariable=self.font_band, width=50).pack(side="left", padx=8)
        ctk.CTkLabel(row3, text="Font stubs").pack(side="left", padx=(16, 0))
        self.font_stub = ctk.StringVar(value="30")
        ctk.CTkEntry(row3, textvariable=self.font_stub, width=50).pack(side="left", padx=8)

        # --- Paper + Grid ---
        row4 = ctk.CTkFrame(self, fg_color="transparent")
        row4.pack(fill="x", padx=20, pady=8)
        ctk.CTkLabel(row4, text="Paper").pack(side="left")
        self.paper_var = ctk.StringVar(value="A4")
        ctk.CTkOptionMenu(row4, variable=self.paper_var, values=["A4", "Folio"], width=100).pack(side="left", padx=8)
        ctk.CTkLabel(row4, text="Cols").pack(side="left", padx=(12, 0))
        self.cols_var = ctk.StringVar(value="3")
        ctk.CTkEntry(row4, textvariable=self.cols_var, width=40).pack(side="left", padx=4)
        ctk.CTkLabel(row4, text="Rows").pack(side="left", padx=(8, 0))
        self.rows_var = ctk.StringVar(value="2")
        ctk.CTkEntry(row4, textvariable=self.rows_var, width=40).pack(side="left", padx=4)

        # --- Rotate ---
        self.rotate_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self, text="Rotate tickets 90°", variable=self.rotate_var).pack(anchor="w", padx=20, pady=8)

        # --- Output ---
        ctk.CTkLabel(self, text="Output PDF").pack(anchor="w", padx=20, pady=(8, 0))
        row5 = ctk.CTkFrame(self, fg_color="transparent")
        row5.pack(fill="x", padx=20, pady=4)
        self.output_var = ctk.StringVar(value="raffle_tickets.pdf")
        ctk.CTkEntry(row5, textvariable=self.output_var, width=360).pack(side="left")
        ctk.CTkButton(row5, text="Browse", width=80, command=self.browse_output).pack(side="left", padx=8)

        # --- Progress ---
        self.progress = ctk.CTkProgressBar(self, width=460)
        self.progress.pack(padx=20, pady=(16, 4))
        self.progress.set(0)
        self.status = ctk.CTkLabel(self, text="Ready")
        self.status.pack()

        # --- Buttons ---
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(pady=16)
        ctk.CTkButton(btn_row, text="Preview", width=140, command=self.do_preview).pack(side="left", padx=8)
        ctk.CTkButton(btn_row, text="Generate PDF", width=140, command=self.do_generate).pack(side="left", padx=8)

    def browse_template(self):
        path = filedialog.askopenfilename(filetypes=[("PNG", "*.png"), ("All", "*.*")])
        if path:
            self.template_var.set(path)

    def browse_output(self):
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if path:
            self.output_var.set(path)

    def _paper(self):
        return FOLIO if self.paper_var.get() == "Folio" else A4

    def _update_progress(self, current, total):
        self.progress.set(current / total)
        self.status.configure(text=f"Generating {current}/{total}")
        self.update_idletasks()

    def do_preview(self):
        try:
            base = get_ticket_image(self.template_var.get(), TICKET_BBOX)
            sample = make_numbered_ticket(base, "00001", NUMBER_POSITIONS)
            sample.save("preview_ticket.png")
            self.status.configure(text="Saved preview_ticket.png")
            messagebox.showinfo("Preview", "Saved preview_ticket.png")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def do_generate(self):
        self.progress.set(0)
        self.status.configure(text="Starting…")
        threading.Thread(target=self._generate, daemon=True).start()

    def _generate(self):
        try:
            # Temporarily override font sizes
            import generator
            generator.FONT_SIZE_BAND = int(self.font_band.get())
            generator.FONT_SIZE_STUB = int(self.font_stub.get())

            out = generate_tickets(
                template_path=self.template_var.get(),
                number_text=self.numbers_var.get(),
                number_length=int(self.length_var.get()),
                prefix=self.prefix_var.get(),
                page_size=self._paper(),
                cols=int(self.cols_var.get()),
                rows=int(self.rows_var.get()),
                rotate_ticket=self.rotate_var.get(),
                output_file=self.output_var.get(),
                progress_callback=lambda c, t: self.after(0, self._update_progress, c, t),
            )
            self.after(0, lambda: self.status.configure(text=f"Done → {out}"))
            self.after(0, lambda: messagebox.showinfo("Done", f"Saved {out}"))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Error", str(e)))
            self.after(0, lambda: self.status.configure(text="Error"))


if __name__ == "__main__":
    app = App()
    app.mainloop()
