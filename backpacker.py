import tkinter as tk
from tkinter import messagebox, filedialog
from dataclasses import dataclass, field
from collections import defaultdict
import json

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt


# ============================================================
# DATA MODEL
# ============================================================

@dataclass
class PackingItem:
    """
    Stores one item in the packing list.

    Weight is always stored internally in grams.
    """

    name: str = ""
    category: str = ""
    weight_grams: float = 0.0
    quantity: int = 1
    remarks: str = ""
    unit: str = "g"
    packed: bool = True

    # Indentation level.
    # 0 = normal
    # 1 = subcategory/item
    # 2 = deeper subcategory/item
    level: int = 0

    # Widgets belonging to this row.
    widgets: dict = field(default_factory=dict, repr=False)


# ============================================================
# MAIN APPLICATION
# ============================================================

class BackpackTracker(ttk.Window):

    def __init__(self):
        super().__init__(
            title="Hiking Backpack Weight Tracker",
            themename="flatly",
            resizable=(True, True)
        )

        self.geometry("1450x900")
        self.minsize(1100, 700)

        self.items = []

        # Currently selected category in pie chart
        self.selected_category = None

        # Currently selected table rows (multi-select)
        self.selected_rows = set()

        # Most recently selected row for compatibility with older code paths
        self.selected_row = None

        # Currently opened/saved file
        self.current_file = None

        # Whether the current list has unsaved changes
        self.modified = False

        # Prevent recursive updates while updating widgets
        self.updating = False

        self.create_variables()
        self.create_ui()

        # Start with an empty packing list. Items are loaded through the File menu.
        self.update_everything()

        # Ask before closing if there are unsaved changes.
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.update_window_title()

    # ========================================================
    # VARIABLES
    # ========================================================

    def create_variables(self):
        self.total_weight_var = tk.StringVar(value="Total weight: 0 g")
        self.item_count_var = tk.StringVar(value="Items: 0")

    # ========================================================
    # UI
    # ========================================================

    def create_ui(self):

        self.create_menu()

        # ----------------------------------------------------
        # Main layout
        # ----------------------------------------------------

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        main = ttk.Frame(self, padding=10)
        main.grid(row=0, column=0, sticky="nsew")

        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)
        main.rowconfigure(1, weight=2)

        # ----------------------------------------------------
        # CHART AREA
        # ----------------------------------------------------

        chart_frame = ttk.Frame(main)
        chart_frame.grid(
            row=0,
            column=0,
            sticky="nsew",
            pady=(0, 10)
        )

        chart_frame.columnconfigure(0, weight=1)
        chart_frame.columnconfigure(1, weight=1)
        chart_frame.rowconfigure(0, weight=1)

        # Left chart
        self.category_figure = Figure(
            figsize=(6, 4),
            dpi=100
        )

        self.category_ax = self.category_figure.add_subplot(111)

        self.category_canvas = FigureCanvasTkAgg(
            self.category_figure,
            master=chart_frame
        )

        self.category_canvas.get_tk_widget().grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        self.category_canvas.mpl_connect(
            "pick_event",
            self.on_pie_click
        )

        # Right chart
        self.item_figure = Figure(
            figsize=(6, 4),
            dpi=100
        )

        self.item_ax = self.item_figure.add_subplot(111)

        self.item_canvas = FigureCanvasTkAgg(
            self.item_figure,
            master=chart_frame
        )

        self.item_canvas.get_tk_widget().grid(
            row=0,
            column=1,
            sticky="nsew"
        )

        # ----------------------------------------------------
        # TABLE AREA
        # ----------------------------------------------------

        table_container = ttk.Frame(main)
        table_container.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        table_container.columnconfigure(0, weight=1)
        table_container.rowconfigure(1, weight=1)

        # Toolbar
        toolbar = ttk.Frame(table_container)
        toolbar.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 5)
        )

        toolbar.columnconfigure(10, weight=1)

        ttk.Button(
            toolbar,
            text="+ Add item",
            bootstyle="success",
            command=self.add_item
        ).grid(row=0, column=0, padx=3)

        ttk.Button(
            toolbar,
            text="← Outdent",
            command=self.outdent_selected
        ).grid(row=0, column=1, padx=3)

        ttk.Button(
            toolbar,
            text="Indent →",
            command=self.indent_selected
        ).grid(row=0, column=2, padx=3)

        ttk.Button(
            toolbar,
            text="Delete selected",
            bootstyle="danger",
            command=self.delete_selected
        ).grid(row=0, column=3, padx=3)

        ttk.Button(
            toolbar,
            text="↑ Move up",
            command=self.move_selected_up
        ).grid(row=0, column=4, padx=3)

        ttk.Button(
            toolbar,
            text="↓ Move down",
            command=self.move_selected_down
        ).grid(row=0, column=5, padx=3)

        ttk.Button(
            toolbar,
            text="Clear all",
            command=self.clear_all
        ).grid(row=0, column=6, padx=3)

        ttk.Label(
            toolbar,
            textvariable=self.total_weight_var,
            font=("Segoe UI", 12, "bold")
        ).grid(
            row=0,
            column=8,
            padx=15
        )

        ttk.Label(
            toolbar,
            textvariable=self.item_count_var
        ).grid(
            row=0,
            column=9,
            padx=10
        )

        # ----------------------------------------------------
        # TABLE WITH SCROLLBAR
        # ----------------------------------------------------

        table_frame = ttk.Frame(table_container)
        table_frame.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            table_frame,
            highlightthickness=0
        )

        self.canvas.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.canvas.yview
        )

        scrollbar.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        self.canvas.configure(
            yscrollcommand=scrollbar.set
        )

        self.rows_frame = ttk.Frame(self.canvas)

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.rows_frame,
            anchor="nw"
        )

        self.rows_frame.bind(
            "<Configure>",
            self.update_scroll_region
        )

        self.canvas.bind(
            "<Configure>",
            self.resize_canvas_window
        )

        # Mouse wheel scrolling
        self.canvas.bind_all(
            "<MouseWheel>",
            self.on_mousewheel
        )

    # ========================================================
    # MENU
    # ========================================================

    def create_menu(self):
        """Create the File menu and keyboard shortcuts."""

        menubar = tk.Menu(self)

        file_menu = tk.Menu(
            menubar,
            tearoff=False
        )

        file_menu.add_command(
            label="New",
            accelerator="Ctrl+N",
            command=self.new_file
        )

        file_menu.add_command(
            label="Open...",
            accelerator="Ctrl+O",
            command=self.open_file
        )

        file_menu.add_command(
            label="Save",
            accelerator="Ctrl+S",
            command=self.save_file
        )

        file_menu.add_command(
            label="Save As...",
            command=self.save_file_as
        )

        file_menu.add_separator()

        file_menu.add_command(
            label="Exit",
            command=self.on_close
        )

        menubar.add_cascade(
            label="File",
            menu=file_menu
        )

        self.config(menu=menubar)

        self.bind(
            "<Control-n>",
            lambda event: self.new_file()
        )
        self.bind(
            "<Control-o>",
            lambda event: self.open_file()
        )
        self.bind(
            "<Control-s>",
            lambda event: self.save_file()
        )

    # ========================================================
    # TABLE
    # ========================================================

    def create_table_header(self):

        headers = [
            ("Name", 0),
            ("Category", 1),
            ("Weight / item", 2),
            ("Total weight", 4),
            ("Quantity", 5),
            ("Packed", 6),
            ("Remarks", 7),
            ("", 8)
        ]

        for text, column in headers:

            label = ttk.Label(
                self.rows_frame,
                text=text,
                font=("Segoe UI", 10, "bold"),
                anchor="w"
            )

            label.grid(
                row=0,
                column=column,
                sticky="ew",
                padx=4,
                pady=(5, 8)
            )

        self.rows_frame.columnconfigure(0, weight=2)
        self.rows_frame.columnconfigure(1, weight=1)
        self.rows_frame.columnconfigure(2, weight=1)
        self.rows_frame.columnconfigure(4, weight=1)
        self.rows_frame.columnconfigure(5, weight=1)
        self.rows_frame.columnconfigure(6, weight=1)
        self.rows_frame.columnconfigure(7, weight=2)
        self.rows_frame.columnconfigure(8, weight=0)

    def rebuild_table(self):

        for item in self.items:
            item.widgets.clear()

        # Delete old widgets
        for widget in self.rows_frame.winfo_children():
            widget.destroy()

        self.create_table_header()

        for index, item in enumerate(self.items):

            row = index + 1

            self.create_item_row(
                item,
                index,
                row
            )

        self.refresh_selection_state()

    def create_item_row(self, item, index, row):

        # ----------------------------------------------------
        # NAME
        # ----------------------------------------------------

        name_frame = ttk.Frame(self.rows_frame)

        name_frame.grid(
            row=row,
            column=0,
            sticky="ew",
            padx=4,
            pady=2
        )

        # Indentation
        indent = item.level * 25

        spacer = ttk.Frame(
            name_frame,
            width=indent
        )

        spacer.pack(
            side="left"
        )

        name_var = tk.StringVar(
            value=item.name
        )

        name_entry = ttk.Entry(
            name_frame,
            textvariable=name_var
        )

        name_entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        name_var.trace_add(
            "write",
            lambda *args, i=index, v=name_var:
                self.on_name_change(i, v)
        )

        # ----------------------------------------------------
        # CATEGORY
        # ----------------------------------------------------

        category_var = tk.StringVar(
            value=item.category
        )

        category_entry = ttk.Entry(
            self.rows_frame,
            textvariable=category_var
        )

        category_entry.grid(
            row=row,
            column=1,
            sticky="ew",
            padx=4,
            pady=2
        )

        category_var.trace_add(
            "write",
            lambda *args, i=index, v=category_var:
                self.on_category_change(i, v)
        )

        # ----------------------------------------------------
        # WEIGHT
        # ----------------------------------------------------

        weight_frame = ttk.Frame(
            self.rows_frame
        )

        weight_frame.grid(
            row=row,
            column=2,
            sticky="ew",
            padx=4,
            pady=2
        )

        weight_frame.columnconfigure(0, weight=1)

        displayed_weight = self.get_display_weight(item)

        weight_var = tk.StringVar(
            value=self.format_number(displayed_weight)
        )

        weight_entry = ttk.Entry(
            weight_frame,
            textvariable=weight_var
        )

        weight_entry.grid(
            row=0,
            column=0,
            sticky="ew"
        )

        weight_entry.bind(
            "<FocusOut>",
            lambda event, i=index:
                self.on_weight_change(i)
        )

        weight_entry.bind(
            "<Return>",
            lambda event, i=index:
                self.on_weight_change(i)
        )

        unit_button = ttk.Button(
            weight_frame,
            text=item.unit,
            width=4,
            bootstyle="secondary-outline",
            command=lambda i=index:
                self.toggle_unit(i)
        )

        unit_button.grid(
            row=0,
            column=1,
            padx=(3, 0)
        )

        # ----------------------------------------------------
        # TOTAL WEIGHT
        # ----------------------------------------------------

        if item.packed:
            total_text = (
                self.format_number(
                    self.get_display_weight(item) * item.quantity
                ) + f" {item.unit}"
            )
        else:
            total_text = "0 g (Unpacked)"

        total_var = tk.StringVar(value=total_text)

        total_label = ttk.Label(
            self.rows_frame,
            textvariable=total_var,
            anchor="w"
        )

        total_label.grid(
            row=row,
            column=4,
            sticky="ew",
            padx=4,
            pady=2
        )

        # ----------------------------------------------------
        # QUANTITY
        # ----------------------------------------------------

        quantity_var = tk.IntVar(
            value=item.quantity
        )

        quantity_spinbox = ttk.Spinbox(
            self.rows_frame,
            from_=1,
            to=999,
            textvariable=quantity_var,
            width=8
        )

        quantity_spinbox.grid(
            row=row,
            column=5,
            sticky="ew",
            padx=4,
            pady=2
        )

        quantity_spinbox.bind(
            "<FocusOut>",
            lambda event, i=index:
                self.on_quantity_change(i)
        )

        quantity_spinbox.bind(
            "<Return>",
            lambda event, i=index:
                self.on_quantity_change(i)
        )

        # ----------------------------------------------------
        # PACKED (YES / NO)
        # ----------------------------------------------------

        packed_button = ttk.Button(
            self.rows_frame,
            text="Yes" if item.packed else "No",
            bootstyle="success" if item.packed else "secondary-outline",
            command=lambda i=index: self.toggle_packed(i)
        )

        packed_button.grid(
            row=row,
            column=6,
            sticky="ew",
            padx=4,
            pady=2
        )

        # ----------------------------------------------------
        # REMARKS
        # ----------------------------------------------------

        remarks_var = tk.StringVar(
            value=item.remarks
        )

        remarks_entry = ttk.Entry(
            self.rows_frame,
            textvariable=remarks_var
        )

        remarks_entry.grid(
            row=row,
            column=7,
            sticky="ew",
            padx=4,
            pady=2
        )

        remarks_var.trace_add(
            "write",
            lambda *args, i=index, v=remarks_var:
                self.on_remarks_change(i, v)
        )

        # ----------------------------------------------------
        # SELECT BUTTON
        # ----------------------------------------------------

        select_button = ttk.Button(
            self.rows_frame,
            text="●",
            width=3,
            bootstyle="secondary-outline",
            command=lambda i=index:
                self.select_row(i)
        )

        select_button.grid(
            row=row,
            column=8,
            padx=4
        )

        item.widgets = {
            "name": name_entry,
            "name_var": name_var,
            "category": category_entry,
            "category_var": category_var,
            "weight": weight_entry,
            "weight_var": weight_var,
            "unit": unit_button,
            "total": total_var,
            "total_label": total_label,
            "quantity": quantity_spinbox,
            "quantity_var": quantity_var,
            "packed": packed_button,
            "remarks": remarks_entry,
            "remarks_var": remarks_var,
            "select": select_button
        }

        self.apply_row_visual_state(item)
        self.refresh_selection_state()

    def toggle_packed(self, index):
        item = self.items[index]
        item.packed = not item.packed

        button = item.widgets.get("packed")
        if button:
            button.configure(
                text="Yes" if item.packed else "No",
                bootstyle="success" if item.packed else "secondary-outline"
            )

        self.apply_row_visual_state(item)
        self.mark_modified()
        self.refresh_row(index)
        self.update_charts()

    def apply_row_visual_state(self, item):
        """Dims out non-packed rows to make unpacked status clear visually."""
        widgets = item.widgets
        if not widgets:
            return

        state_fg = "black" if item.packed else "gray"

        widgets["name"].configure(foreground=state_fg)
        widgets["category"].configure(foreground=state_fg)
        widgets["weight"].configure(foreground=state_fg)
        widgets["remarks"].configure(foreground=state_fg)
        widgets["total_label"].configure(foreground=state_fg)

    # ========================================================
    # DATA CHANGES
    # ========================================================

    def on_name_change(self, index, variable):

        if self.updating:
            return

        self.items[index].name = variable.get()
        self.mark_modified()
        self.update_charts()

    def on_category_change(self, index, variable):

        if self.updating:
            return

        self.items[index].category = variable.get()
        self.mark_modified()
        self.update_charts()

    def on_remarks_change(self, index, variable):

        if self.updating:
            return

        self.items[index].remarks = variable.get()
        self.mark_modified()

    def on_weight_change(self, index):

        item = self.items[index]

        try:
            value = float(
                item.widgets["weight_var"].get().replace(",", ".")
            )

            if value < 0:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Invalid weight",
                "Please enter a valid positive number."
            )

            self.refresh_row(index)
            return

        # Convert to grams
        if item.unit == "kg":
            item.weight_grams = value * 1000
        else:
            item.weight_grams = value

        self.mark_modified()
        self.refresh_row(index)
        self.update_charts()

    def on_quantity_change(self, index):

        item = self.items[index]

        try:
            quantity = int(
                item.widgets["quantity_var"].get()
            )

            if quantity < 1:
                raise ValueError

            item.quantity = quantity

        except ValueError:

            messagebox.showerror(
                "Invalid quantity",
                "Quantity must be a whole number of at least 1."
            )

            self.refresh_row(index)
            return

        self.mark_modified()
        self.refresh_row(index)
        self.update_charts()

    # ========================================================
    # WEIGHT UNITS
    # ========================================================

    def toggle_unit(self, index):

        item = self.items[index]

        if item.unit == "g":
            item.unit = "kg"
        else:
            item.unit = "g"

        self.mark_modified()
        self.refresh_row(index)
        self.update_charts()

    def get_display_weight(self, item):

        if item.unit == "kg":
            return item.weight_grams / 1000

        return item.weight_grams

    @staticmethod
    def format_number(number):

        if number == int(number):
            return str(int(number))

        return f"{number:.3f}".rstrip("0").rstrip(".")

    # ========================================================
    # ROW OPERATIONS
    # ========================================================

    def add_item(self):

        item = PackingItem()

        self.items.append(item)
        self.mark_modified()

        self.rebuild_table()
        self.update_everything()

        # Put cursor in new name field
        self.after(
            50,
            lambda: self.focus_new_item(len(self.items) - 1)
        )

    def focus_new_item(self, index):

        if index < len(self.items):

            widget = self.items[index].widgets.get("name")

            if widget:
                widget.focus()
                widget.select_range(0, tk.END)

    def get_selected_indices(self):
        if self.selected_rows:
            return sorted(self.selected_rows)
        if self.selected_row is not None:
            return [self.selected_row]
        return []

    def refresh_selection_state(self):
        for i, item in enumerate(self.items):
            button = item.widgets.get("select")
            if button is None:
                continue
            if not button.winfo_exists():
                continue
            if i in self.selected_rows:
                button.configure(bootstyle="primary")
            else:
                button.configure(bootstyle="secondary-outline")

    def delete_selected(self):
        selected = self.get_selected_indices()

        if not selected:
            messagebox.showinfo(
                "Delete item",
                "Select at least one item using the ● button first."
            )
            return

        for index in sorted(selected, reverse=True):
            if 0 <= index < len(self.items):
                del self.items[index]

        self.selected_rows.clear()
        self.selected_row = None
        self.mark_modified()

        self.rebuild_table()
        self.update_everything()

    def clear_all(self):

        if not self.items:
            return

        answer = messagebox.askyesno(
            "Clear packing list",
            "Are you sure you want to remove all items?"
        )

        if answer:

            self.items.clear()

            self.selected_rows.clear()
            self.selected_row = None
            self.mark_modified()

            self.rebuild_table()
            self.update_everything()

    def select_row(self, index):
        if index in self.selected_rows:
            self.selected_rows.remove(index)
        else:
            self.selected_rows.add(index)

        self.selected_row = index if self.selected_rows else None

        # Keep the most recent item as the compatibility pointer
        if self.selected_rows:
            self.selected_row = max(self.selected_rows)

        self.refresh_selection_state()

    def move_selected_up(self):
        self.move_selected_items("up")

    def move_selected_down(self):
        self.move_selected_items("down")

    def move_selected_items(self, direction):
        selected = sorted(self.get_selected_indices())

        if not selected:
            return

        selected_set = set(selected)
        selected_items = [self.items[i] for i in selected]
        remaining = [
            item for i, item in enumerate(self.items)
            if i not in selected_set
        ]

        if direction == "up":
            anchor_index = None
            for i in range(selected[0] - 1, -1, -1):
                if i not in selected_set:
                    anchor_index = i
                    break

            if anchor_index is None:
                insert_at = 0
            else:
                insert_at = remaining.index(self.items[anchor_index])

        elif direction == "down":
            anchor_index = None
            for i in range(selected[-1] + 1, len(self.items)):
                if i not in selected_set:
                    anchor_index = i
                    break

            if anchor_index is None:
                insert_at = len(remaining)
            else:
                insert_at = remaining.index(self.items[anchor_index]) + 1

        else:
            return

        new_items = remaining[:insert_at] + selected_items + remaining[insert_at:]
        self.items = new_items

        self.selected_rows = set(
            range(insert_at, insert_at + len(selected_items))
        )
        self.selected_row = max(self.selected_rows) if self.selected_rows else None
        self.mark_modified()
        self.rebuild_table()
        self.update_everything()

    # ========================================================
    # INDENTATION
    # ========================================================

    def indent_selected(self):
        selected = self.get_selected_indices()

        if not selected:
            return

        for index in selected:
            if index >= len(self.items):
                continue

            self.items[index].level = min(
                self.items[index].level + 1,
                5
            )

        self.mark_modified()
        self.rebuild_table()

        self.after(
            20,
            lambda: self.refresh_selection_state()
        )

    def outdent_selected(self):
        selected = self.get_selected_indices()

        if not selected:
            return

        for index in selected:
            if index >= len(self.items):
                continue

            self.items[index].level = max(
                self.items[index].level - 1,
                0
            )

        self.mark_modified()
        self.rebuild_table()

        self.after(
            20,
            lambda: self.refresh_selection_state()
        )

    # ========================================================
    # REFRESH ROW
    # ========================================================

    def refresh_row(self, index):

        if index >= len(self.items):
            return

        item = self.items[index]

        widgets = item.widgets

        if not widgets:
            return

        self.updating = True

        try:

            displayed_weight = self.get_display_weight(item)

            widgets["weight_var"].set(
                self.format_number(displayed_weight)
            )

            widgets["unit"].configure(
                text=item.unit
            )

            if item.packed:
                total = displayed_weight * item.quantity
                widgets["total"].set(
                    f"{self.format_number(total)} {item.unit}"
                )
            else:
                widgets["total"].set("0 g (Unpacked)")

            widgets["quantity_var"].set(
                item.quantity
            )

        finally:

            self.updating = False

    # ========================================================
    # CHARTS
    # ========================================================

    def update_everything(self):

        self.rebuild_table()

        self.update_total_weight()

        self.update_charts()

    def update_total_weight(self):

        total_grams = sum(
            item.weight_grams * item.quantity
            for item in self.items
            if item.packed
        )

        if total_grams >= 1000:

            kg = total_grams / 1000

            self.total_weight_var.set(
                f"Total weight: {self.format_number(kg)} kg "
                f"({self.format_number(total_grams)} g)"
            )

        else:

            self.total_weight_var.set(
                f"Total weight: "
                f"{self.format_number(total_grams)} g"
            )

        packed_count = sum(1 for item in self.items if item.packed)
        self.item_count_var.set(
            f"Rows: {len(self.items)} ({packed_count} Packed)"
        )

    def calculate_category_weights(self):

        categories = defaultdict(float)

        for item in self.items:

            if not item.packed or item.weight_grams <= 0:
                continue

            category = item.category.strip()

            if not category:
                category = "Uncategorised"

            total = (
                item.weight_grams *
                item.quantity
            )

            categories[category] += total

        return dict(categories)

    def update_charts(self):

        self.update_total_weight()

        self.update_category_chart()

        self.update_item_chart()

    # --------------------------------------------------------
    # PIE CHART
    # --------------------------------------------------------

    def get_category_color(self, category):
        """Return Matplotlib's default category color for a category."""
        if not category:
            category = "Uncategorised"

        default_palette = plt.rcParams["axes.prop_cycle"].by_key().get("color", [])
        if not default_palette:
            default_palette = plt.get_cmap("tab10").colors

        index = sum(ord(ch) for ch in category) % len(default_palette)
        return default_palette[index]

    def update_category_chart(self):

        ax = self.category_ax

        ax.clear()

        category_weights = self.calculate_category_weights()

        if not category_weights:

            ax.text(
                0.5,
                0.5,
                "No weight data yet",
                ha="center",
                va="center",
                transform=ax.transAxes
            )

            ax.set_title(
                "Backpack weight by category"
            )

            self.category_canvas.draw_idle()

            return

        categories = list(
            category_weights.keys()
        )

        weights = list(
            category_weights.values()
        )

        colors = [
            self.get_category_color(category)
            for category in categories
        ]

        explode = [
            0.08 if category == self.selected_category else 0
            for category in categories
        ]

        wedges, texts, autotexts = ax.pie(
            weights,
            labels=categories,
            autopct="%1.1f%%",
            startangle=90,
            explode=explode,
            pctdistance=0.6,
            labeldistance=1.1,
            wedgeprops={
                "linewidth": 1,
                "edgecolor": "white"
            },
            colors=colors
        )

        for text in texts:
            text.set_fontsize(9)
        for autotext in autotexts:
            autotext.set_fontsize(8)
            autotext.set_color('white')
            autotext.set_weight('bold')

        # Make wedges clickable
        for wedge, category in zip(
            wedges,
            categories
        ):

            wedge.set_picker(True)
            wedge.category_name = category

        ax.set_title(
            "Backpack weight by category",
            fontsize=12,
            fontweight="bold"
        )

        self.category_figure.tight_layout()
        self.category_canvas.draw_idle()

    # --------------------------------------------------------
    # BAR CHART
    # --------------------------------------------------------

    def format_weight_label(self, grams):
        if grams >= 1000:
            weight_kg = grams / 1000
            if weight_kg.is_integer():
                return f"{int(weight_kg)} kg"
            return f"{weight_kg:.2f}".rstrip("0").rstrip(".") + " kg"
        return f"{int(grams)} g"

    def update_item_chart(self):

        ax = self.item_ax

        ax.clear()

        if self.selected_category is None:

            ax.text(
                0.5,
                0.5,
                "Click a category in the pie chart",
                ha="center",
                va="center",
                transform=ax.transAxes,
                fontsize=11
            )

            ax.set_title(
                "Items in selected category"
            )

            self.item_canvas.draw_idle()

            return

        selected_items = []

        for item in self.items:

            if not item.packed:
                continue

            category = item.category.strip()

            if not category:
                category = "Uncategorised"

            if category == self.selected_category:

                total_weight = (
                    item.weight_grams *
                    item.quantity
                )

                if total_weight > 0:

                    selected_items.append(
                        (
                            item.name or "Unnamed",
                            total_weight
                        )
                    )

        if not selected_items:

            ax.text(
                0.5,
                0.5,
                "No packed items in this category",
                ha="center",
                va="center",
                transform=ax.transAxes
            )

            self.item_canvas.draw_idle()

            return

        selected_items.sort(
            key=lambda x: x[1],
            reverse=True
        )

        names = [
            item[0]
            for item in selected_items
        ]

        weights = [
            item[1]
            for item in selected_items
        ]

        category_color = self.get_category_color(self.selected_category)
        bar_values = [weight / 1000 for weight in weights]

        bars = ax.barh(
            names[::-1],
            bar_values[::-1],
            color=category_color,
            edgecolor="black",
            linewidth=0.8,
            alpha=1.0
        )

        total_weight = sum(weights)
        total_label = self.format_weight_label(total_weight)

        for bar, weight in zip(bars, reversed(weights)):
            x_value = bar.get_width()
            ax.text(
                x_value + 0.02,
                bar.get_y() + bar.get_height() / 2,
                self.format_weight_label(weight),
                va="center",
                ha="left",
                fontsize=9,
                color="black",
                fontweight="bold"
            )

        ax.set_xlabel("Weight (kg)")

        ax.set_title(
            f"Items in '{self.selected_category}' — Total: {total_label}",
            fontsize=12,
            fontweight="bold"
        )

        ax.grid(
            axis="x",
            alpha=0.25
        )

        self.item_figure.tight_layout()

        self.item_canvas.draw_idle()

    # ========================================================
    # PIE CLICK
    # ========================================================

    def on_pie_click(self, event):

        wedge = event.artist

        if not hasattr(
            wedge,
            "category_name"
        ):
            return

        self.selected_category = (
            wedge.category_name
        )

        self.update_category_chart()
        self.update_item_chart()

    # ========================================================
    # FILE HANDLING
    # ========================================================

    def get_save_data(self):
        """Return the packing list in a JSON-serializable format."""
        return {
            "items": [
                {
                    "name": item.name,
                    "category": item.category,
                    "weight_grams": item.weight_grams,
                    "quantity": item.quantity,
                    "remarks": item.remarks,
                    "unit": item.unit,
                    "packed": item.packed,
                    "level": item.level,
                }
                for item in self.items
            ]
        }

    def save_file(self):
        """Save to the current file, or open Save As if there is none."""
        if self.current_file is None:
            return self.save_file_as()

        return self.write_file(self.current_file)

    def save_file_as(self):
        """Ask for a filename and save the current packing list."""
        filename = filedialog.asksaveasfilename(
            title="Save packing list",
            defaultextension=".json",
            filetypes=[
                ("Backpack files", "*.json"),
                ("All files", "*.*"),
            ],
        )

        if not filename:
            return False

        self.current_file = filename
        return self.write_file(filename)

    def write_file(self, filename):
        """Write the current packing list to JSON."""
        try:
            with open(filename, "w", encoding="utf-8") as file:
                json.dump(
                    self.get_save_data(),
                    file,
                    indent=4,
                )

            self.mark_saved()
            self.update_window_title()
            return True

        except OSError as error:
            messagebox.showerror(
                "Save error",
                f"Could not save the file:\n\n{error}",
            )
            return False

    def open_file(self):
        """Open a previously saved packing list."""
        if not self.confirm_unsaved_changes():
            return

        filename = filedialog.askopenfilename(
            title="Open packing list",
            filetypes=[
                ("Backpack files", "*.json"),
                ("All files", "*.*"),
            ],
        )

        if not filename:
            return

        try:
            with open(filename, "r", encoding="utf-8") as file:
                data = json.load(file)

            loaded_items = []

            for item_data in data.get("items", []):
                loaded_items.append(
                    PackingItem(
                        name=item_data.get("name", ""),
                        category=item_data.get("category", ""),
                        weight_grams=float(
                            item_data.get("weight_grams", 0)
                        ),
                        quantity=int(
                            item_data.get("quantity", 1)
                        ),
                        remarks=item_data.get("remarks", ""),
                        unit=item_data.get("unit", "g"),
                        packed=bool(item_data.get("packed", True)),
                        level=int(item_data.get("level", 0)),
                    )
                )

            self.items = loaded_items
            self.current_file = filename
            self.selected_rows.clear()
            self.selected_row = None
            self.selected_category = None

            self.rebuild_table()
            self.update_everything()
            self.mark_saved()
            self.update_window_title()

        except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
            messagebox.showerror(
                "Open error",
                f"Could not open the file:\n\n{error}",
            )

    def new_file(self):
        """Start a new empty packing list."""
        if not self.confirm_unsaved_changes():
            return

        self.items.clear()
        self.current_file = None
        self.selected_rows.clear()
        self.selected_row = None
        self.selected_category = None

        self.rebuild_table()
        self.update_everything()
        self.mark_saved()
        self.update_window_title()

    def mark_modified(self):
        """Mark the current packing list as having unsaved changes."""
        self.modified = True
        self.update_window_title()

    def mark_saved(self):
        """Mark the current packing list as saved."""
        self.modified = False
        self.update_window_title()

    def update_window_title(self):
        """Update the title to show the current filename and save state."""
        if self.current_file:
            filename = self.current_file.replace("\\", "/").split("/")[-1]
        else:
            filename = "Untitled"

        if self.modified:
            filename += " *"

        self.title(
            f"{filename} - Hiking Backpack Weight Tracker"
        )

    def confirm_unsaved_changes(self):
        """Return False if the user cancels a pending destructive action."""
        if not self.modified:
            return True

        answer = messagebox.askyesnocancel(
            "Unsaved changes",
            "You have unsaved changes.\n\n"
            "Would you like to save them?",
        )

        if answer is None:
            return False

        if answer:
            return self.save_file()

        return True

    def on_close(self):
        """Close the application after handling unsaved changes."""
        if not self.confirm_unsaved_changes():
            return

        self.destroy()

    # ========================================================
    # SCROLLING
    # ========================================================

    def update_scroll_region(self, event=None):

        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    def resize_canvas_window(self, event):

        self.canvas.itemconfigure(
            self.canvas_window,
            width=event.width
        )

    def on_mousewheel(self, event):

        self.canvas.yview_scroll(
            int(-1 * (event.delta / 120)),
            "units"
        )

# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":

    app = BackpackTracker()

    app.mainloop()