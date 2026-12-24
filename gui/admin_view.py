"""The screens of the registration administrator."""

import tkinter as tk
from tkinter import messagebox, ttk

from gui.widgets import DataTable, Field, FormDialog, export_table, guarded
from validators import DAYS


class RecordTab(ttk.Frame):
    """Search, add, edit and delete. The three tabs below inherit from it."""

    COLUMNS = ()
    NOUN = 'record'

    def __init__(self, parent, services):
        super().__init__(parent, padding=12)
        self.services = services
        self.keyword = tk.StringVar(self)

        bar = ttk.Frame(self)
        bar.pack(fill='x', pady=(0, 8))
        ttk.Label(bar, text='Search').pack(side='left')
        box = ttk.Entry(bar, textvariable=self.keyword, width=28)
        box.pack(side='left', padx=6)
        box.bind('<KeyRelease>', lambda event: self.refresh())
        for text, command in (
            ('Delete', self.delete_selected),
            ('Edit', self.edit_selected),
            ('Add', self.add_new),
        ):
            ttk.Button(bar, text=text, command=command).pack(side='right', padx=(6, 0))

        self.table = DataTable(self, self.COLUMNS)
        self.table.pack(fill='both', expand=True)

    # Each tab writes its own version of these five methods.

    def find(self, keyword):
        raise NotImplementedError

    def fields(self, is_new):
        raise NotImplementedError

    def create(self, values):
        raise NotImplementedError

    def update_record(self, row, values):
        raise NotImplementedError

    def remove(self, row):
        raise NotImplementedError

    @guarded
    def refresh(self):
        self.table.show(self.find(self.keyword.get()))

    @guarded
    def add_new(self):
        def save(values):
            self.create(values)
            self.refresh()

        FormDialog(self, f'Add {self.NOUN}', self.fields(True), {}, save)

    @guarded
    def edit_selected(self):
        row = self.table.selected()

        def save(values):
            self.update_record(row, values)
            self.refresh()

        FormDialog(self, f'Edit {self.NOUN}', self.fields(False), row, save)

    @guarded
    def delete_selected(self):
        row = self.table.selected()
        question = f'Delete this {self.NOUN}? This cannot be undone.'
        if messagebox.askyesno('Delete', question, parent=self):
            self.remove(row)
            self.refresh()


class StudentsTab(RecordTab):
    NOUN = 'student'
    COLUMNS = (
        ('student_id', 'ID', 80),
        ('full_name', 'Name', 180),
        ('email', 'Email', 200),
        ('level', 'Level', 50),
        ('gpa', 'GPA', 50),
        ('completed', 'Passed courses', 200),
    )

    def find(self, keyword):
        return self.services.catalog.search_students(keyword)

    def fields(self, is_new):
        fields = [
            Field('student_id', 'Student ID (7 digits)', locked=not is_new),
            Field('full_name', 'Name'),
            Field('email', 'Email'),
            Field('level', 'Level', choices=(1, 2, 3, 4)),
            Field('gpa', 'GPA (0 to 4)'),
            Field('completed', 'Passed courses (CS101, CS102)'),
        ]
        if is_new:
            fields.append(Field('password', 'Password'))
        return fields

    def create(self, values):
        self.services.catalog.add_student(values)

    def update_record(self, row, values):
        self.services.catalog.update_student(row['student_id'], values)

    def remove(self, row):
        self.services.catalog.delete_student(row['student_id'])


class CoursesTab(RecordTab):
    NOUN = 'course'
    COLUMNS = (
        ('course_code', 'Code', 90),
        ('title', 'Title', 300),
        ('credit_hours', 'Credit hours', 100),
        ('requires', 'Prerequisites', 200),
    )

    def find(self, keyword):
        return self.services.catalog.search_courses(keyword)

    def fields(self, is_new):
        return [
            Field('course_code', 'Code (like IT301)', locked=not is_new),
            Field('title', 'Title'),
            Field('credit_hours', 'Credit hours'),
            Field('requires', 'Prerequisites (CS101, CS102)'),
        ]

    def create(self, values):
        self.services.catalog.add_course(values)

    def update_record(self, row, values):
        self.services.catalog.update_course(row['course_code'], values)

    def remove(self, row):
        self.services.catalog.delete_course(row['course_code'])


class SectionsTab(RecordTab):
    NOUN = 'section'
    COLUMNS = (
        ('course_code', 'Course', 80),
        ('section_name', 'Section', 70),
        ('title', 'Title', 220),
        ('day', 'Day', 90),
        ('time', 'Time', 110),
        ('room', 'Room', 70),
        ('enrolled', 'Registered', 80),
        ('capacity', 'Capacity', 70),
    )

    def find(self, keyword):
        return [section.as_row() for section in self.services.catalog.search_sections(keyword)]

    def fields(self, is_new):
        codes = tuple(row['course_code'] for row in self.services.catalog.search_courses())
        return [
            Field('course_code', 'Course', choices=codes, locked=not is_new),
            Field('section_name', 'Section (like S1)'),
            Field('day', 'Day', choices=DAYS),
            Field('start_time', 'Start (09:00)'),
            Field('end_time', 'End (11:00)'),
            Field('room', 'Room'),
            Field('capacity', 'Capacity'),
        ]

    def create(self, values):
        self.services.catalog.add_section(values)

    def update_record(self, row, values):
        promoted = self.services.catalog.update_section(row['section_id'], values)
        if promoted:
            text = 'Registered from the waiting list: ' + ', '.join(promoted)
            messagebox.showinfo('Waiting list', text, parent=self)

    def remove(self, row):
        self.services.catalog.delete_section(row['section_id'])


class ReportsTab(ttk.Frame):
    COLUMNS = (
        ('course_code', 'Course', 80),
        ('section_name', 'Section', 70),
        ('title', 'Title', 240),
        ('enrolled', 'Registered', 90),
        ('capacity', 'Capacity', 80),
        ('free_seats', 'Free seats', 80),
        ('fill', 'Filled', 70),
    )

    def __init__(self, parent, services):
        super().__init__(parent, padding=12)
        self.services = services
        self.numbers = ttk.Frame(self)
        self.numbers.pack(fill='x', pady=(0, 12))
        ttk.Button(self, text='Export CSV', command=self.export).pack(anchor='e', pady=(0, 8))
        self.table = DataTable(self, self.COLUMNS)
        self.table.pack(fill='both', expand=True)

    @guarded
    def refresh(self):
        for old in self.numbers.winfo_children():
            old.destroy()
        for position, (name, number) in enumerate(self.services.reports.summary().items()):
            card = ttk.Frame(self.numbers, padding=8, relief='groove')
            card.grid(row=0, column=position, padx=4, sticky='nsew')
            self.numbers.columnconfigure(position, weight=1)
            ttk.Label(card, text=number, font=('Segoe UI', 18, 'bold')).pack()
            ttk.Label(card, text=name).pack()
        self.table.show(self.services.reports.section_report())

    @guarded
    def export(self):
        rows = self.services.reports.section_report()
        export_table(self, self.services.reports, self.COLUMNS, rows, 'section-report.csv')
