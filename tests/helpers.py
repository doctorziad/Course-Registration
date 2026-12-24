"""A new database in memory for every test."""

import unittest

from database.connection import Database
from database.sample_data import load_sample_data
from services import Services

MONA, OMAR, KARIM, SALMA = '2100001', '2100002', '2100003', '2100004'


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.db = Database(':memory:')
        self.addCleanup(self.db.close)
        self.db.create_tables()
        self.services = Services(self.db)
        load_sample_data(self.services)
        self.catalog = self.services.catalog
        self.registration = self.services.registration

    def section(self, course_code, section_name='S1'):
        for section in self.catalog.search_sections(course_code):
            if section.section_name == section_name:
                return section
        raise AssertionError(f'{course_code}-{section_name} is not in the sample data')

    def register(self, student_id, *courses):
        for course_code, section_name in courses:
            section = self.section(course_code, section_name)
            self.registration.register(student_id, section.section_id)

    def codes(self, student_id):
        return {item.course_code for item in self.registration.student_sections(student_id)}

    def new_student(self, **changes):
        data = {
            'student_id': '2100005',
            'full_name': 'Nour Hany',
            'email': 'nour@example.com',
            'level': '2',
            'gpa': '3.0',
            'completed': 'CS101',
            'password': 'secret1',
        }
        return {**data, **changes}
