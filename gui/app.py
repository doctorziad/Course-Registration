"""The main window: login first, then the tabs of the user."""

import logging
import tkinter as tk
from tkinter import messagebox, ttk

from gui.admin_view import CoursesTab, ReportsTab, SectionsTab, StudentsTab
from gui.student_view import CatalogTab, TimetableTab
from gui.widgets import guarded


class LoginScreen(ttk.Frame):
    def __init__(self, parent, services, on_login):
        super().__init__(parent)
        self.services = services
        self.on_login = on_login
        self.username = tk.StringVar(self)
        self.password = tk.StringVar(self)

        box = ttk.Frame(self, padding=24)
        box.place(relx=0.5, rely=0.45, anchor='center')
        ttk.Label(box, text='University Course Registration', font=('Segoe UI', 18, 'bold')).pack(
            pady=(0, 16)
        )
        ttk.Label(box, text='Username (students use their ID)').pack(anchor='w')
        name_box = ttk.Entry(box, textvariable=self.username, width=36)
        name_box.pack(pady=(2, 10))
        ttk.Label(box, text='Password').pack(anchor='w')
        password_box = ttk.Entry(box, textvariable=self.password, show='*', width=36)
        password_box.pack(pady=(2, 16))
        ttk.Button(box, text='Log in', command=self.login).pack(fill='x')

        name_box.bind('<Return>', lambda event: self.login())
        password_box.bind('<Return>', lambda event: self.login())
        name_box.focus_set()

    @guarded
    def login(self):
        user = self.services.auth.login(self.username.get(), self.password.get())
        self.on_login(user)


class HomeScreen(ttk.Frame):
    def __init__(self, parent, services, user, on_logout):
        super().__init__(parent, padding=12)
        if user.is_admin:
            name = 'Administrator'
        else:
            student = services.registration.get_student(user.student_id)
            name = f'{student.full_name} ({student.student_id})'

        header = ttk.Frame(self)
        header.pack(fill='x', pady=(0, 8))
        ttk.Label(header, text=name, font=('Segoe UI', 13, 'bold')).pack(side='left')
        ttk.Button(header, text='Log out', command=on_logout).pack(side='right')

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill='both', expand=True)
        if user.is_admin:
            self.tabs.add(ReportsTab(self.tabs, services), text='Dashboard')
            self.tabs.add(StudentsTab(self.tabs, services), text='Students')
            self.tabs.add(CoursesTab(self.tabs, services), text='Courses')
            self.tabs.add(SectionsTab(self.tabs, services), text='Sections')
        else:
            self.tabs.add(CatalogTab(self.tabs, services, user), text='Course catalog')
            self.tabs.add(TimetableTab(self.tabs, services, user), text='My timetable')
        # Opening a tab reads the database again, so the data is never old.
        self.tabs.bind('<<NotebookTabChanged>>', lambda event: self.refresh_tab())
        self.refresh_tab()

    def refresh_tab(self):
        self.tabs.nametowidget(self.tabs.select()).refresh()


class RegistrationApp(tk.Tk):
    def __init__(self, services):
        super().__init__()
        self.services = services
        self.current_screen = None
        self.title('University Course Registration System')
        self.geometry('960x600')
        self.minsize(860, 520)
        self.show_login()

    def show_screen(self, screen):
        if self.current_screen is not None:
            self.current_screen.destroy()
        self.current_screen = screen
        screen.pack(fill='both', expand=True)

    def show_login(self):
        self.show_screen(LoginScreen(self, self.services, self.show_home))

    def show_home(self, user):
        self.show_screen(HomeScreen(self, self.services, user, self.show_login))

    def report_callback_exception(self, error_type, error, trace):
        """Tkinter calls this for an error that nobody expected."""
        logging.error('Unexpected error', exc_info=(error_type, error, trace))
        messagebox.showerror('Unexpected error', 'Something went wrong. See data/app.log.')
