"""Graphical (Tkinter) interface for the Personal Budget Tracker."""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date as _date

import budget_logic as logic


class TransactionDialog(tk.Toplevel):
    """Modal dialog used for both adding and editing transactions."""

    FIELDS = (
        ("type", "Type"),
        ("amount", "Amount"),
        ("category", "Category"),
        ("description", "Description"),
        ("date", "Date (YYYY-MM-DD)"),
    )

    def __init__(self, master, title="Add Transaction", transaction=None):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.transient(master)
        self.result = None

        source = transaction or {}
        self.vars = {
            "type": tk.StringVar(value=source.get("type", "expense")),
            "amount": tk.StringVar(value="" if "amount" not in source else str(source["amount"])),
            "category": tk.StringVar(value=source.get("category", "")),
            "description": tk.StringVar(value=source.get("description", "")),
            "date": tk.StringVar(value=source.get("date", _date.today().isoformat())),
        }

        body = tk.Frame(self, padx=12, pady=12)
        body.pack(fill=tk.BOTH, expand=True)

        for row, (key, label) in enumerate(self.FIELDS):
            tk.Label(body, text=label + ":", anchor=tk.W).grid(
                row=row, column=0, sticky="w", pady=4)
            if key == "type":
                widget = ttk.Combobox(body, textvariable=self.vars[key],
                                      values=logic.VALID_TYPES,
                                      state="readonly", width=28)
            else:
                widget = tk.Entry(body, textvariable=self.vars[key], width=30)
            widget.grid(row=row, column=1, sticky="ew", pady=4)

        buttons = tk.Frame(body)
        buttons.grid(row=len(self.FIELDS), column=0, columnspan=2,
                     sticky="e", pady=(10, 0))
        tk.Button(buttons, text="Cancel", width=10,
                  command=self.destroy).pack(side=tk.RIGHT, padx=4)
        tk.Button(buttons, text="OK", width=10,
                  command=self._on_ok).pack(side=tk.RIGHT)

        self.bind("<Return>", lambda event: self._on_ok())
        self.bind("<Escape>", lambda event: self.destroy())

        self.update_idletasks()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.wait_window(self)

    def _on_ok(self):
        """Validate the fields and close the dialog if everything is valid."""
        values = {key: var.get().strip() for key, var in self.vars.items()}
        is_valid, error = logic.validate_transaction(
            values["type"], values["amount"], values["category"],
            values["description"], values["date"])
        if not is_valid:
            messagebox.showerror("Invalid input", error, parent=self)
            return
        self.result = values
        self.destroy()


class SearchDialog(tk.Toplevel):
    """Small modal dialog that filters the transaction table."""

    def __init__(self, master, on_search):
        super().__init__(master)
        self.title("Search Transactions")
        self.resizable(False, False)
        self.transient(master)
        self.on_search = on_search

        body = tk.Frame(self, padx=12, pady=12)
        body.pack(fill=tk.BOTH, expand=True)

        tk.Label(body, text="Search term:", anchor=tk.W).grid(row=0, column=0, sticky="w", pady=4)
        self.term = tk.StringVar()
        entry = tk.Entry(body, textvariable=self.term, width=28)
        entry.grid(row=0, column=1, pady=4)
        entry.focus_set()

        tk.Label(body, text="Search in:", anchor=tk.W).grid(row=1, column=0, sticky="w", pady=4)
        self.field = tk.StringVar(value="Category")
        ttk.Combobox(body, textvariable=self.field, state="readonly", width=26,
                     values=("Category", "Description", "Type", "Date", "All fields")
                     ).grid(row=1, column=1, pady=4)

        buttons = tk.Frame(body)
        buttons.grid(row=2, column=0, columnspan=2, sticky="e", pady=(10, 0))
        tk.Button(buttons, text="Close", width=10, command=self.destroy).pack(side=tk.RIGHT, padx=4)
        tk.Button(buttons, text="Search", width=10, command=self._search).pack(side=tk.RIGHT)

        self.bind("<Return>", lambda event: self._search())
        self.bind("<Escape>", lambda event: self.destroy())

        self.update_idletasks()
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def _search(self):
        """Pass the search criteria back to the main window."""
        mapping = {
            "Category": "category", "Description": "description",
            "Type": "type", "Date": "date", "All fields": "all",
        }
        self.on_search(self.term.get(), mapping.get(self.field.get(), "category"))
        self.destroy()


class BudgetTrackerGUI:
    """Graphical user interface for the budget tracker."""

    COLUMNS = ("date", "type", "category", "description", "amount")
    HEADINGS = {"date": "Date", "type": "Type", "category": "Category",
                "description": "Description", "amount": "Amount"}
    WIDTHS = {"date": 100, "type": 80, "category": 140,
              "description": 320, "amount": 110}

    def __init__(self, root, filepath=logic.DEFAULT_FILE):
        """Initialise the GUI with the given Tkinter root window."""
        self.root = root
        self.filepath = filepath
        self.root.title("Personal Budget Tracker")
        self.root.geometry("900x520")
        self.root.minsize(720, 420)

        self.transactions = logic.load_transactions(self.filepath)
        self.displayed = list(self.transactions)
        self._sort_state = {}

        self.create_widgets()
        self.refresh_table()
        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)

    def create_widgets(self):
        """Create and arrange all GUI components."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Save", command=self.save_and_confirm)
        file_menu.add_command(label="Reload", command=self.reload_data)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_exit)

        toolbar = tk.Frame(self.root, padx=6, pady=6)
        toolbar.pack(side=tk.TOP, fill=tk.X)
        buttons = (
            ("Add", self.add_dialog),
            ("Edit", self.edit_dialog),
            ("Delete", self.delete_selected),
            ("Search", self.search_dialog),
            ("Clear Search", self.clear_search),
            ("Summary", self.show_summary),
        )
        for label, command in buttons:
            tk.Button(toolbar, text=label, width=12,
                      command=command).pack(side=tk.LEFT, padx=2)

        table_frame = tk.Frame(self.root)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

        self.tree = ttk.Treeview(table_frame, columns=self.COLUMNS,
                                 show="headings", selectmode="browse")
        for column in self.COLUMNS:
            self.tree.heading(column, text=self.HEADINGS[column],
                              command=lambda c=column: self.sort_by(c))
            self.tree.column(column, width=self.WIDTHS[column],
                             anchor=tk.E if column == "amount" else tk.W)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL,
                                  command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.tag_configure("income", foreground="#1a7f37")
        self.tree.tag_configure("expense", foreground="#b3261e")
        self.tree.bind("<Double-1>", lambda event: self.edit_dialog())

        self.status = tk.Label(self.root, text="", anchor=tk.W, padx=6, pady=4,
                               relief=tk.SUNKEN, borderwidth=1)
        self.status.pack(side=tk.BOTTOM, fill=tk.X)

    def refresh_table(self):
        """Reload the transaction table with current data."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        for record in self.displayed:
            self.tree.insert(
                "", tk.END, iid=str(record["id"]),
                values=(record.get("date", ""), record.get("type", ""),
                        record.get("category", ""), record.get("description", ""),
                        logic.format_currency(record.get("amount", 0))),
                tags=(record.get("type", ""),))

        income, expenses, balance, _ = logic.calculate_summary(self.transactions)
        shown = f"Showing {len(self.displayed)} of {len(self.transactions)}"
        self.status.config(
            text=(f"{shown}   |   Income: {logic.format_currency(income)}"
                  f"   |   Expenses: {logic.format_currency(expenses)}"
                  f"   |   Balance: {logic.format_currency(balance)}"))

    def sort_by(self, column):
        """Sort the visible rows by the clicked column (toggles direction)."""
        descending = self._sort_state.get(column, False)
        self.displayed = logic.sort_transactions(self.displayed, column, reverse=descending)
        self._sort_state[column] = not descending
        self.refresh_table()

    def _selected_transaction(self):
        """Return the currently selected transaction, or None."""
        selection = self.tree.selection()
        if not selection:
            return None
        return logic.find_transaction(self.transactions, selection[0])

    def add_dialog(self):
        """Open the add dialog and store the new transaction."""
        dialog = TransactionDialog(self.root, "Add Transaction")
        if dialog.result is None:
            return
        record = logic.add_transaction(self.transactions, dialog.result)
        self.displayed = list(self.transactions)
        self.refresh_table()
        self.save_data()
        self.status.config(text=f"Transaction {record['id']} added.   " + self.status.cget("text"))

    def edit_dialog(self):
        """Open the edit dialog for the selected transaction."""
        record = self._selected_transaction()
        if record is None:
            messagebox.showinfo("Edit", "Please select a transaction to edit.")
            return
        dialog = TransactionDialog(self.root, f"Edit Transaction {record['id']}", record)
        if dialog.result is None:
            return
        logic.edit_transaction(self.transactions, record["id"], dialog.result)
        self.displayed = list(self.transactions)
        self.refresh_table()
        self.save_data()

    def delete_selected(self):
        """Delete the selected transaction after confirmation."""
        record = self._selected_transaction()
        if record is None:
            messagebox.showinfo("Delete", "Please select a transaction to delete.")
            return
        confirmed = messagebox.askyesno(
            "Confirm delete",
            f"Delete transaction {record['id']} "
            f"({record.get('category', '')}, {logic.format_currency(record.get('amount', 0))})?")
        if not confirmed:
            return
        logic.delete_transaction(self.transactions, record["id"])
        self.displayed = list(self.transactions)
        self.refresh_table()
        self.save_data()

    def search_dialog(self):
        """Open the search dialog and filter the table with the results."""
        SearchDialog(self.root, self.apply_search)

    def apply_search(self, term, field):
        """Filter the displayed transactions using the search criteria."""
        self.displayed = logic.search_transactions(self.transactions, term, field)
        self.refresh_table()

    def clear_search(self):
        """Remove any active search filter."""
        self.displayed = list(self.transactions)
        self.refresh_table()

    def show_summary(self):
        """Display totals and the spending-by-category breakdown."""
        income, expenses, balance, categories = logic.calculate_summary(self.transactions)

        window = tk.Toplevel(self.root)
        window.title("Summary")
        window.transient(self.root)
        window.resizable(False, False)

        frame = tk.Frame(window, padx=14, pady=14)
        frame.pack(fill=tk.BOTH, expand=True)

        rows = (("Total income", income), ("Total expenses", expenses), ("Balance", balance))
        for row, (label, value) in enumerate(rows):
            tk.Label(frame, text=label + ":", anchor=tk.W).grid(
                row=row, column=0, sticky="w", pady=2)
            tk.Label(frame, text=logic.format_currency(value), anchor=tk.E,
                     font=("TkDefaultFont", 10, "bold")).grid(
                row=row, column=1, sticky="e", padx=(24, 0), pady=2)

        ttk.Separator(frame, orient=tk.HORIZONTAL).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=8)
        tk.Label(frame, text="Spending by category", anchor=tk.W).grid(
            row=4, column=0, columnspan=2, sticky="w")

        tree = ttk.Treeview(frame, columns=("category", "total"),
                            show="headings", height=8)
        tree.heading("category", text="Category")
        tree.heading("total", text="Total")
        tree.column("category", width=180, anchor=tk.W)
        tree.column("total", width=110, anchor=tk.E)
        for name, total in sorted(categories.items(), key=lambda kv: kv[1], reverse=True):
            tree.insert("", tk.END, values=(name, logic.format_currency(total)))
        tree.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(4, 8))

        tk.Button(frame, text="Close", width=10, command=window.destroy).grid(
            row=6, column=0, columnspan=2, sticky="e")

        try:
            window.grab_set()
        except tk.TclError:
            pass

    def save_data(self):
        """Write the current transactions to disk. Returns True on success."""
        if logic.save_transactions(self.transactions, self.filepath):
            return True
        messagebox.showerror("Save failed", f"Could not write to {self.filepath}.")
        return False

    def save_and_confirm(self):
        """Save and report the result (used by the File > Save menu item)."""
        if self.save_data():
            messagebox.showinfo(
                "Saved", f"{len(self.transactions)} transaction(s) saved to {self.filepath}.")

    def reload_data(self):
        """Reload transactions from disk, discarding unsaved changes."""
        if not messagebox.askyesno("Reload", "Discard unsaved changes and reload from disk?"):
            return
        self.transactions = logic.load_transactions(self.filepath)
        self.displayed = list(self.transactions)
        self.refresh_table()

    def on_exit(self):
        """Save data and close the application."""
        self.save_data()
        self.root.destroy()


def main():
    """Start the GUI application."""
    root = tk.Tk()
    BudgetTrackerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
