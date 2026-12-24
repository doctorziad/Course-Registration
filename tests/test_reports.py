"""Timetable, dashboard numbers and CSV files."""

import csv
import tempfile
from pathlib import Path

from errors import AppError
from helpers import KARIM, AppTestCase

COLUMNS = (('course_code', 'Course'), ('day', 'Day'))


class ReportTests(AppTestCase):
    def test_timetable_is_in_week_order(self):
        self.register(KARIM, ('ST101', 'S1'), ('CS102', 'S1'), ('IT201', 'S1'))
        days = [row['day'] for row in self.services.reports.timetable(KARIM)]
        self.assertEqual(days, ['Saturday', 'Sunday', 'Wednesday'])

    def test_summary_counts_the_sample_data(self):
        self.assertEqual(self.services.reports.summary(), {
            'Students': 4,
            'Courses': 8,
            'Sections': 9,
            'Registrations': 2,
            'Full sections': 1,
            'Waiting': 0,
        })

    def test_csv_file_has_the_same_rows(self):
        self.register(KARIM, ('IT201', 'S1'))
        rows = self.services.reports.timetable(KARIM)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'timetable.csv'
            self.services.reports.export_csv(path, COLUMNS, rows)
            with open(path, newline='', encoding='utf-8-sig') as file:
                saved = list(csv.reader(file))
        self.assertEqual(saved, [['Course', 'Day'], ['IT201', 'Sunday']])

    def test_csv_to_a_missing_folder_gives_a_clear_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'missing' / 'file.csv'
            with self.assertRaisesRegex(AppError, 'could not be saved'):
                self.services.reports.export_csv(path, COLUMNS, [])
