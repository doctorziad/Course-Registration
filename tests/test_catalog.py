"""Add, edit, delete, search, validation and login."""

from errors import DatabaseError, RuleError, ValidationError
from helpers import KARIM, MONA, SALMA, AppTestCase


class StudentTests(AppTestCase):
    def test_add_and_update_student(self):
        self.catalog.add_student(self.new_student())
        self.catalog.update_student('2100005', self.new_student(full_name='Nour Ali', gpa='2.2'))
        row = self.catalog.search_students('2100005')[0]
        self.assertEqual((row['full_name'], row['gpa']), ('Nour Ali', 2.2))

    def test_duplicate_student_is_rejected(self):
        with self.assertRaisesRegex(DatabaseError, 'already exists'):
            self.catalog.add_student(self.new_student(student_id=MONA))

    def test_failed_add_saves_nothing(self):
        with self.assertRaises(DatabaseError):
            self.catalog.add_student(self.new_student(email=f'{MONA}@example.com'))
        self.assertEqual(self.catalog.search_students('2100005'), [])
        with self.assertRaises(ValidationError):
            self.services.auth.login('2100005', 'secret1')

    def test_wrong_values_are_rejected(self):
        cases = (
            {'student_id': '123'},
            {'full_name': '   '},
            {'email': 'no-at-sign'},
            {'level': '9'},
            {'gpa': 'abc'},
            {'gpa': '4.5'},
            {'completed': 'XX999'},
            {'password': '123'},
        )
        for change in cases:
            with self.subTest(change=change), self.assertRaises(ValidationError):
                self.catalog.add_student(self.new_student(**change))

    def test_delete_student_also_deletes_the_login(self):
        self.catalog.delete_student(SALMA)
        self.assertEqual(self.catalog.search_students(SALMA), [])
        with self.assertRaises(ValidationError):
            self.services.auth.login(SALMA, 'student123')

    def test_registered_student_cannot_be_deleted(self):
        with self.assertRaisesRegex(DatabaseError, 'cannot be deleted'):
            self.catalog.delete_student(MONA)

    def test_search_treats_sql_as_normal_text(self):
        self.assertEqual(len(self.catalog.search_students('mona')), 1)
        self.assertEqual(self.catalog.search_students("' OR 1=1 --"), [])


class CourseAndSectionTests(AppTestCase):
    def section_data(self, course_code, **changes):
        return {**self.section(course_code).as_row(), **changes}

    def test_prerequisite_circle_is_rejected(self):
        data = {'title': 'Introduction', 'credit_hours': '3', 'requires': 'SE301'}
        with self.assertRaisesRegex(RuleError, 'cannot require itself'):
            self.catalog.update_course('CS101', data)

    def test_capacity_below_registered_students_is_rejected(self):
        section_id = self.section('IT301').section_id
        with self.assertRaisesRegex(RuleError, 'already registered'):
            self.catalog.update_section(section_id, self.section_data('IT301', capacity=1))

    def test_more_capacity_registers_the_waiting_student(self):
        section_id = self.section('IT301').section_id
        self.registration.join_waitlist(KARIM, section_id)
        promoted = self.catalog.update_section(section_id, self.section_data('IT301', capacity=3))
        self.assertEqual(promoted, [KARIM])

    def test_busy_room_is_rejected(self):
        data = self.section_data('IT201', section_name='S9', start_time='10:00', end_time='12:00')
        with self.assertRaisesRegex(RuleError, 'Room A1 is used by IT201-S1'):
            self.catalog.add_section(data)

    def test_end_before_start_is_rejected(self):
        data = self.section_data('IT201', section_name='S9', start_time='12:00', end_time='10:00')
        with self.assertRaises(ValidationError):
            self.catalog.add_section(data)


class LoginTests(AppTestCase):
    def test_roles(self):
        self.assertTrue(self.services.auth.login('admin', 'admin123').is_admin)
        student = self.services.auth.login(MONA, 'student123')
        self.assertFalse(student.is_admin)
        self.assertEqual(student.student_id, MONA)

    def test_wrong_password_is_rejected(self):
        with self.assertRaisesRegex(ValidationError, 'Wrong username or password'):
            self.services.auth.login('admin', 'wrong-password')
