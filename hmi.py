import tkinter as tk
from simulation import PencilProductionLine


class PencilLineHMI:
    def __init__(self, root: tk.Tk, line: PencilProductionLine) -> None:
        self.root = root
        self.line = line
        self.root.title("Automated Pencil Production Line - HMI")
        self.root.geometry("1040x600")
        self.root.configure(bg="#f4f6f9")

        # Top Header & Control Bar
        top_bar = tk.Frame(root, bg="#1e293b", padx=16, pady=10)
        top_bar.pack(fill="x")

        tk.Label(
            top_bar,
            text="PENCIL PRODUCTION LINE  |  4-STAGE ASSEMBLY HMI",
            font=("Arial", 13, "bold"),
            bg="#1e293b",
            fg="white",
        ).pack(side="left")

        btn_box = tk.Frame(top_bar, bg="#1e293b")
        btn_box.pack(side="right")

        tk.Button(
            btn_box,
            text="START",
            width=10,
            font=("Arial", 10, "bold"),
            bg="#16a34a",
            fg="white",
            relief="flat",
            command=self.line.start,
        ).pack(side="left", padx=4)

        tk.Button(
            btn_box,
            text="STOP",
            width=10,
            font=("Arial", 10, "bold"),
            bg="#dc2626",
            fg="white",
            relief="flat",
            command=self.line.stop,
        ).pack(side="left", padx=4)

        tk.Button(
            btn_box,
            text="RESET",
            width=10,
            font=("Arial", 10, "bold"),
            bg="#2563eb",
            fg="white",
            relief="flat",
            command=self.line.reset,
        ).pack(side="left", padx=4)

        # Status & KPI Strip
        kpi_bar = tk.Frame(root, bg="#ffffff", padx=16, pady=8, highlightbackground="#cbd5e1", highlightthickness=1)
        kpi_bar.pack(fill="x", padx=14, pady=(10, 6))

        self.state_badge = tk.Label(kpi_bar, text="STATE: STOPPED", font=("Arial", 11, "bold"), fg="#475569", bg="#ffffff")
        self.state_badge.pack(side="left", padx=(0, 20))

        self.temp_lbl = tk.Label(kpi_bar, text="Curing Temp: 70.0 °C", font=("Arial", 11, "bold"), fg="#0f172a", bg="#ffffff")
        self.temp_lbl.pack(side="left", padx=(0, 20))

        self.total_lbl = tk.Label(kpi_bar, text="Total: 0", font=("Arial", 11, "bold"), fg="#0f172a", bg="#ffffff")
        self.total_lbl.pack(side="left", padx=(0, 14))

        self.good_lbl = tk.Label(kpi_bar, text="Good (PASS): 0", font=("Arial", 11, "bold"), fg="#15803d", bg="#ffffff")
        self.good_lbl.pack(side="left", padx=(0, 14))

        self.bad_lbl = tk.Label(kpi_bar, text="Defective (REJECT): 0", font=("Arial", 11, "bold"), fg="#b91c1c", bg="#ffffff")
        self.bad_lbl.pack(side="left")

        # Main Production Line Canvas
        self.canvas = tk.Canvas(
            root,
            width=1010,
            height=350,
            bg="#ffffff",
            highlightbackground="#cbd5e1",
            highlightthickness=1,
        )
        self.canvas.pack(padx=14, pady=6)

        # Bottom Event & Defect / Fault Bar
        bottom_box = tk.Frame(root, bg="#ffffff", padx=16, pady=10, highlightbackground="#cbd5e1", highlightthickness=1)
        bottom_box.pack(fill="x", padx=14, pady=(4, 12))

        self.event_lbl = tk.Label(
            bottom_box,
            text="Event: Line initialized",
            font=("Arial", 10),
            fg="#1e293b",
            bg="#ffffff",
            anchor="w",
        )
        self.event_lbl.pack(fill="x")

        self.defect_lbl = tk.Label(
            bottom_box,
            text="Last Defect Reason: None",
            font=("Arial", 10, "bold"),
            fg="#b91c1c",
            bg="#ffffff",
            anchor="w",
        )
        self.defect_lbl.pack(fill="x", pady=(3, 0))

        self.fault_lbl = tk.Label(
            bottom_box,
            text="",
            font=("Arial", 11, "bold"),
            fg="#dc2626",
            bg="#ffffff",
            anchor="w",
        )
        self.fault_lbl.pack(fill="x", pady=(3, 0))

        self._loop()

    def _loop(self) -> None:
        self.line.tick()
        self._update_labels()
        self._draw_production_line()
        self.root.after(450, self._loop)

    def _update_labels(self) -> None:
        st = self.line.state
        st_color = "#15803d" if st == "RUNNING" else ("#dc2626" if st == "FAULTED" else "#475569")
        self.state_badge.config(text=f"STATE: {st}", fg=st_color)
        self.temp_lbl.config(text=f"Curing Temp (Stage 2): {self.line.curing_temp} °C")
        self.total_lbl.config(text=f"Total: {self.line.total_produced}")
        self.good_lbl.config(text=f"Good (PASS): {self.line.good_parts}")
        self.bad_lbl.config(text=f"Defective (REJECT): {self.line.defective_parts}")
        self.event_lbl.config(text=f"Status: {self.line.last_event}")
        self.defect_lbl.config(text=f"Last Defect Reason: {self.line.last_defect}")
        self.fault_lbl.config(
            text=f"MACHINE FAULT: {self.line.fault_message}" if self.line.fault_message else ""
        )

    def _draw_production_line(self) -> None:
        c = self.canvas
        c.delete("all")

        stages = [
            ("STAGE 1", "Core & Body", "Wood + Graphite", 35),
            ("STAGE 2", "Coating & Cure", f"Lacquer ({self.line.curing_temp}°C)", 235),
            ("STAGE 3", "Ferrule Crimp", "Metal Holder", 435),
            ("STAGE 4", "Eraser & QC", "Rubber + Inspect", 635),
        ]

        # Conveyor rail
        c.create_rectangle(25, 165, 815, 183, fill="#e2e8f0", outline="#94a3b8")

        # Draw 4 stage boxes
        for idx, (st_num, title, sub, x) in enumerate(stages, start=1):
            is_active = self.line.active_stage == idx and self.line.state == "RUNNING"
            fill_col = "#dbeafe" if is_active else "#f8fafc"
            outline_col = "#2563eb" if is_active else "#64748b"
            width_px = 3 if is_active else 1

            c.create_rectangle(x, 45, x + 165, 150, fill=fill_col, outline=outline_col, width=width_px)
            c.create_text(x + 82, 65, text=st_num, font=("Arial", 9, "bold"), fill="#2563eb")
            c.create_text(x + 82, 88, text=title, font=("Arial", 11, "bold"), fill="#0f172a")
            c.create_text(x + 82, 112, text=sub, font=("Arial", 9), fill="#334155")

            # Arrow down to conveyor
            c.create_line(x + 82, 150, x + 82, 165, arrow=tk.LAST, fill="#475569", width=2)

            if idx < 4:
                c.create_line(x + 165, 98, x + 200, 98, arrow=tk.LAST, fill="#64748b", width=2)

        # Output outputs on the right: GOOD BIN and REJECT BIN
        c.create_line(815, 174, 845, 174, fill="#475569", width=2)
        c.create_line(845, 95, 845, 255, fill="#475569", width=2)

        # GOOD output
        c.create_line(845, 95, 870, 95, arrow=tk.LAST, fill="#16a34a", width=2)
        c.create_rectangle(870, 55, 990, 135, fill="#dcfce7", outline="#16a34a", width=2)
        c.create_text(930, 82, text="GOOD PARTS", font=("Arial", 10, "bold"), fill="#15803d")
        c.create_text(930, 108, text=f"{self.line.good_parts}", font=("Arial", 15, "bold"), fill="#14532d")

        # REJECT BIN output
        c.create_line(845, 255, 870, 255, arrow=tk.LAST, fill="#dc2626", width=2)
        c.create_rectangle(870, 215, 990, 295, fill="#fee2e2", outline="#dc2626", width=2)
        c.create_text(930, 242, text="REJECT BIN", font=("Arial", 10, "bold"), fill="#b91c1c")
        c.create_text(930, 268, text=f"{self.line.defective_parts}", font=("Arial", 15, "bold"), fill="#7f1d1d")

        # Draw current pencil moving along the line
        unit = self.line.current_unit
        if unit is not None:
            stage_x = {1: 117, 2: 317, 3: 517, 4: 717}
            if unit.outcome == "PASS":
                px, py = 930, 174
            elif unit.outcome == "REJECT":
                px, py = 930, 315
            else:
                px = stage_x.get(unit.stage, 117)
                py = 225

            self._draw_pencil_assembly(c, px, py, unit)

    def _draw_pencil_assembly(self, c: tk.Canvas, cx: int, cy: int, unit) -> None:
        # Label above pencil
        tag_text = f"Pencil #{unit.pencil_id}"
        if unit.is_defective:
            tag_text += " [DEFECT]"
        c.create_text(cx, cy - 22, text=tag_text, font=("Arial", 9, "bold"), fill="#dc2626" if unit.is_defective else "#0f172a")

        # Stage 1: Wooden body + graphite core tip
        body_color = "#eab308" if unit.has_coating else "#d97706"
        if unit.has_body_and_core:
            c.create_rectangle(cx - 55, cy - 7, cx + 35, cy + 7, fill=body_color, outline="#78350f", width=1)
            # Graphite core line inside
            c.create_line(cx - 55, cy, cx + 35, cy, fill="#1e293b", width=2)
            # Pencil tip cone
            c.create_polygon(cx + 35, cy - 7, cx + 52, cy, cx + 35, cy + 7, fill="#fde68a", outline="#78350f")
            c.create_polygon(cx + 46, cy - 2, cx + 52, cy, cx + 46, cy + 2, fill="#111827")

        # Stage 3: Metal ferrule (eraser holder)
        if unit.has_ferrule:
            c.create_rectangle(cx - 67, cy - 8, cx - 55, cy + 8, fill="#94a3b8", outline="#334155", width=1)

        # Stage 4: Eraser plug
        if unit.has_eraser:
            c.create_rectangle(cx - 79, cy - 7, cx - 67, cy + 7, fill="#f472b6", outline="#9d174d", width=1)

        # Part checklist under pencil
        parts_status = (
            f"Body/Core:{'Y' if unit.has_body_and_core else 'N'} | "
            f"Coat:{'Y' if unit.has_coating else 'N'} | "
            f"Ferrule:{'Y' if unit.has_ferrule else 'N'} | "
            f"Eraser:{'Y' if unit.has_eraser else 'N'}"
        )
        c.create_text(cx, cy + 24, text=parts_status, font=("Arial", 8), fill="#334155")


if __name__ == "__main__":
    root = tk.Tk()
    line = PencilProductionLine()
    app = PencilLineHMI(root, line)
    root.mainloop()