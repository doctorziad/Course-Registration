"""Timetable, statistics and CSV files."""

import csv

from errors import AppError
from validators import DAYS


class ReportService:
    def __init__(self, db, catalog, registration):
        self.db = db
        self.catalog = catalog
        self.registration = registration

    def timetable(self, student_id):
        """The sections of the student in week order."""
        sections = self.registration.student_sections(student_id)
        sections.sort(key=lambda item: (DAYS.index(item.day), item.start_time))
        return [section.as_row() for section in sections]

    def section_report(self):
        rows = []
        for section in self.catalog.search_sections():
            row = section.as_row()
            row['fill'] = f'{section.enrolled / section.capacity:.0%}'
            rows.append(row)
        return rows

    def summary(self):
        """The numbers of the dashboard."""
        sections = self.catalog.search_sections()
        waiting = self.db.query_one('SELECT COUNT(*) AS total FROM waitlist')
        return {
            'Students': len(self.catalog.search_students()),
            'Courses': len(self.catalog.search_courses()),
            'Sections': len(sections),
            'Registrations': sum(section.enrolled for section in sections),
            'Full sections': sum(section.free_seats <= 0 for section in sections),
            'Waiting': waiting['total'],
        }

    def export_csv(self, path, columns, rows):
        """columns is a sequence of (key, heading) pairs."""
        try:
            # utf-8-sig lets Excel show Arabic names correctly.
            with open(path, 'w', newline='', encoding='utf-8-sig') as file:
                writer = csv.writer(file)
                writer.writerow([heading for _, heading in columns])
                for row in rows:
                    writer.writerow([row[key] for key, _ in columns])
        except OSError as error:
            raise AppError(f'The file could not be saved: {error.strerror}.') from error
