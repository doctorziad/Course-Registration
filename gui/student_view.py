"""The two screens of a student: course catalog and timetable."""

import tkinter as tk
from tkinter import messagebox, ttk

from errors import SectionFullError
from gui.widgets import DataTable, export_table, guarded
from validators import DAYS

ALL_DAYS = 'All days'


class CatalogTab(ttk.Frame):
    COLUMNS = (
        ('course_code', 'Course', 70),
        ('title', 'Title', 210),
        ('section_name', 'Section', 60),
        ('day', 'Day', 90),
        ('time', 'Time', 100),
        ('room', 'Room', 60),
        ('credit_hours', 'Hours', 50),
        ('free_seats', 'Free seats', 75),
        ('requires', 'Requires', 90),
    )

    def __init__(self, parent, services, user):
        super().__init__(parent, padding=12)
        self.services = services
        self.user = user
        self.keyword = tk.StringVar(self)
        self.day = tk.StringVar(self, value=ALL_DAYS)
        self.only_free = tk.BooleanVar(self, value=False)

        bar = ttk.Frame(self)
        bar.pack(fill='x', pady=(0, 8))
        ttk.Label(bar, text='Search').pack(side='left')
        box = ttk.Entry(bar, textvariable=self.keyword, width=28)
        box.pack(side='left', padx=6)
        box.bind('<KeyRelease>', lambda event: self.refresh())
        days = ttk.Combobox(
            bar, textvariable=self.day, values=(ALL_DAYS, *DAYS), state='readonly', width=12
        )
        days.pack(side='left', padx=6)
        days.bind('<<ComboboxSelected>>', lambda event: self.refresh())
        ttk.Checkbutton(
            bar, text='Free seats only', variable=self.only_free, command=self.refresh
        ).pack(side='left', padx=6)
        ttk.Button(bar, text='Register', command=self.register).pack(side='right')

        self.table = DataTable(self, self.COLUMNS)
        self.table.pack(fill='both', expand=True)

    @guarded
    def refresh(self):
        day = '' if self.day.get() == ALL_DAYS else self.day.get()
        rows = []
        for section in self.services.catalog.search_sections(
            self.keyword.get(), day, self.only_free.get()
        ):
            row = section.as_row()
            required = self.services.registration.required_codes(section.course_code)
            row['requires'] = ', '.join(sorted(required))
            rows.append(row)
        self.table.show(rows)

    @guarded
    def register(self):
        row = self.table.selected()
        name = f"{row['course_code']}-{row['section_name']}"
        registration = self.services.registration
        try:
            registration.register(self.user.student_id, row['section_id'])
            message = f'You are registered in {name}.'
        except SectionFullError as error:
            question = f'{error}\nJoin the waiting list?'
            if not messagebox.askyesno('Section is full', question, parent=self):
                return
            registration.join_waitlist(self.user.student_id, row['section_id'])
            message = f'You are on the waiting list of {name}.'
        self.refresh()
        messagebox.showinfo('Done', message, parent=self)


class TimetableTab(ttk.Frame):
    COLUMNS = (
        ('day', 'Day', 100),
        ('time', 'Time', 110),
        ('course_code', 'Course', 80),
        ('title', 'Title', 230),
        ('section_name', 'Section', 70),
        ('room', 'Room', 70),
        ('credit_hours', 'Hours', 60),
    )

    def __init__(self, parent, services, user):
        super().__init__(parent, padding=12)
        self.services = services
        self.user = user
        self.hours = tk.StringVar(self)

        bar = ttk.Frame(self)
        bar.pack(fill='x', pady=(0, 8))
        ttk.Label(bar, textvariable=self.hours).pack(side='left')
        ttk.Button(bar, text='Export CSV', command=self.export).pack(side='right')
        ttk.Button(bar, text='Drop section', command=self.drop).pack(side='right', padx=6)
        self.table = DataTable(self, self.COLUMNS, height=8)
        self.table.pack(fill='both', expand=True)

        waiting_bar = ttk.Frame(self)
        waiting_bar.pack(fill='x', pady=(12, 8))
        ttk.Label(waiting_bar, text='Waiting list').pack(side='left')
        ttk.Button(
            waiting_bar, text='Leave waiting list', command=self.leave
        ).pack(side='right')
        self.waiting = DataTable(self, self.COLUMNS, height=4)
        self.waiting.pack(fill='both', expand=True)

    @guarded
    def refresh(self):
        registration = self.services.registration
        rows = self.services.reports.timetable(self.user.student_id)
        limit = registration.get_student(self.user.student_id).credit_limit
        total = sum(row['credit_hours'] for row in rows)
        self.hours.set(f'Credit hours: {total} of {limit}')
        self.table.show(rows)
        waiting = registration.waiting_sections(self.user.student_id)
        self.waiting.show([section.as_row() for section in waiting])

    @guarded
    def drop(self):
        row = self.table.selected()
        name = f"{row['course_code']}-{row['section_name']}"
        if messagebox.askyesno('Drop section', f'Drop {name}?', parent=self):
            self.services.registration.drop(self.user.student_id, row['section_id'])
            self.refresh()

    @guarded
    def leave(self):
        row = self.waiting.selected()
        self.services.registration.leave_waitlist(self.user.student_id, row['section_id'])
        self.refresh()

    @guarded
    def export(self):
        rows = self.services.reports.timetable(self.user.student_id)
        name = f'timetable-{self.user.student_id}.csv'
        export_table(self, self.services.reports, self.COLUMNS, rows, name)
