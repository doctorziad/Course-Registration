"""The registration rules and the waiting list."""

from dataclasses import replace

from errors import RuleError, SectionFullError
from helpers import KARIM, MONA, OMAR, SALMA, AppTestCase

# 12 hours, which is the limit of Karim (GPA 1.8).
TWELVE_HOURS = (('CS102', 'S1'), ('IT201', 'S1'), ('MA101', 'S2'), ('ST101', 'S1'))


class RegistrationTests(AppTestCase):
    def test_register_uses_one_seat(self):
        before = self.section('IT201').free_seats
        self.register(KARIM, ('IT201', 'S1'))
        self.assertIn('IT201', self.codes(KARIM))
        self.assertEqual(self.section('IT201').free_seats, before - 1)

    def test_missing_prerequisite_is_rejected(self):
        with self.assertRaisesRegex(RuleError, 'Prerequisite not passed: CS101'):
            self.register(SALMA, ('CS102', 'S1'))
        self.assertEqual(self.codes(SALMA), set())

    def test_time_clash_is_rejected(self):
        self.register(KARIM, ('IT201', 'S1'))
        with self.assertRaisesRegex(RuleError, 'Time clash with IT201-S1'):
            self.register(KARIM, ('MA101', 'S1'))

    def test_sections_back_to_back_do_not_clash(self):
        first = self.section('IT201')
        second = replace(first, start_time=first.end_time, end_time='13:00')
        self.assertFalse(first.overlaps(second))

    def test_credit_limit_is_allowed_exactly_and_rejected_above(self):
        self.register(KARIM, *TWELVE_HOURS)
        with self.assertRaisesRegex(RuleError, 'Credit limit'):
            self.register(KARIM, ('EN101', 'S1'))

    def test_same_course_twice_is_rejected(self):
        self.register(MONA, ('MA101', 'S1'))
        with self.assertRaisesRegex(RuleError, 'already registered'):
            self.register(MONA, ('MA101', 'S2'))

    def test_passed_course_is_rejected(self):
        with self.assertRaisesRegex(RuleError, 'already passed'):
            self.register(MONA, ('CS102', 'S1'))

    def test_full_section_is_rejected(self):
        with self.assertRaises(SectionFullError):
            self.register(KARIM, ('IT301', 'S1'))

    def test_drop_when_not_registered_is_rejected(self):
        with self.assertRaisesRegex(RuleError, 'not registered'):
            self.registration.drop(KARIM, self.section('IT201').section_id)


class WaitlistTests(AppTestCase):
    def test_free_seat_goes_to_the_first_waiting_student(self):
        section_id = self.section('IT301').section_id
        self.registration.join_waitlist(KARIM, section_id)
        self.assertEqual(self.registration.drop(OMAR, section_id), [KARIM])
        self.assertIn('IT301', self.codes(KARIM))
        self.assertEqual(self.registration.waiting_sections(KARIM), [])

    def test_student_who_breaks_a_rule_is_skipped(self):
        section_id = self.section('IT301').section_id
        self.catalog.add_student(self.new_student())
        self.registration.join_waitlist(KARIM, section_id)
        self.registration.join_waitlist('2100005', section_id)
        self.register(KARIM, *TWELVE_HOURS)
        self.assertEqual(self.registration.drop(OMAR, section_id), ['2100005'])

    def test_wrong_waiting_list_requests_are_rejected(self):
        with self.assertRaisesRegex(RuleError, 'free seat'):
            self.registration.join_waitlist(KARIM, self.section('IT201').section_id)
        section_id = self.section('IT301').section_id
        self.registration.join_waitlist(KARIM, section_id)
        with self.assertRaisesRegex(RuleError, 'already on the waiting list'):
            self.registration.join_waitlist(KARIM, section_id)
