"""Parts that more than one screen uses."""

import functools
import tkinter as tk
from dataclasses import dataclass
from tkinter import filedialog, messagebox, ttk

from errors import AppError, ValidationError


def guarded(method):
    """Show an AppError in a message box, so the program keeps running."""

    @functools.wraps(method)
    def wrapper(self, *args):
        try:
            return method(self, *args)
        except AppError as error:
            messagebox.showerror('Not done', str(error), parent=self)
            return None

    return wrapper


class DataTable(ttk.Frame):
    """A table with a scrollbar. columns holds (key, heading, width) tuples."""

    def __init__(self, parent, columns, height=12):
        super().__init__(parent)
        self.column_keys = [key for key, _, _ in columns]
        self.row_data = {}
        self.tree = ttk.Treeview(
            self, columns=self.column_keys, show='headings', selectmode='browse', height=height
        )
        for key, heading, width in columns:
            self.tree.heading(key, text=heading, anchor='w')
            self.tree.column(key, width=width, anchor='w')
        scrollbar = ttk.Scrollbar(self, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.tree.pack(side='left', fill='both', expand=True)

    def show(self, rows):
        self.tree.delete(*self.tree.get_children())
        self.row_data = {str(number): row for number, row in enumerate(rows)}
        for item_id, row in self.row_data.items():
            values = [row[key] for key in self.column_keys]
            self.tree.insert('', 'end', iid=item_id, values=values)

    def selected(self):
        chosen = self.tree.selection()
        if not chosen:
            raise ValidationError('Select a row first.')
        return self.row_data[chosen[0]]


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    choices: tuple = ()
    locked: bool = False


class FormDialog(tk.Toplevel):
    """A small window that asks for values. It stays open after an error."""

    def __init__(self, parent, title, fields, values, on_save):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.on_save = on_save
        self.inputs = {}

        body = ttk.Frame(self, padding=16)
        body.pack()
        for number, field in enumerate(fields):
            variable = tk.StringVar(self, value=str(values.get(field.key, '')))
            self.inputs[field.key] = variable
            ttk.Label(body, text=field.label).grid(row=number, column=0, sticky='w', pady=4)
            if field.choices and not field.locked:
                box = ttk.Combobox(
                    body, textvariable=variable, values=field.choices, state='readonly', width=32
                )
            else:
                box = ttk.Entry(body, textvariable=variable, width=35)
                if field.key == 'password':
                    box.configure(show='*')
                if field.locked:
                    box.configure(state='disabled')
            box.grid(row=number, column=1, padx=(12, 0), pady=4)

        buttons = ttk.Frame(body)
        buttons.grid(row=len(fields), column=0, columnspan=2, sticky='e', pady=(12, 0))
        ttk.Button(buttons, text='Cancel', command=self.destroy).pack(side='right')
        ttk.Button(buttons, text='Save', command=self.save).pack(side='right', padx=6)

        self.bind('<Return>', lambda event: self.save())
        self.bind('<Escape>', lambda event: self.destroy())
        self.wait_visibility()
        self.grab_set()

    def save(self):
        values = {key: variable.get() for key, variable in self.inputs.items()}
        try:
            self.on_save(values)
        except AppError as error:
            messagebox.showerror('Not saved', str(error), parent=self)
            return
        self.destroy()


def export_table(parent, reports, columns, rows, file_name):
    """Ask where to save, then write the CSV file."""
    if not rows:
        raise ValidationError('There is nothing to export.')
    path = filedialog.asksaveasfilename(
        parent=parent,
        initialfile=file_name,
        defaultextension='.csv',
        filetypes=[('CSV file', '*.csv')],
    )
    if path:
        reports.export_csv(path, [(key, heading) for key, heading, _ in columns], rows)
        messagebox.showinfo('Exported', f'Saved to {path}', parent=parent)
