"""Registering, dropping and the waiting list."""

from errors import RuleError, SectionFullError
from models import Section, Student

# The number of registered students is counted, not stored,
# so it can never disagree with the enrollments table.
SECTION_SQL = '''
    SELECT s.section_id, s.course_code, c.title, c.credit_hours, s.section_name,
           s.day, s.start_time, s.end_time, s.room, s.capacity,
           (SELECT COUNT(*) FROM enrollments e
             WHERE e.section_id = s.section_id) AS enrolled
      FROM sections s
      JOIN courses c ON c.course_code = s.course_code
'''


class RegistrationService:
    def __init__(self, db):
        self.db = db

    # Reading

    def get_student(self, student_id):
        row = self.db.query_one('SELECT * FROM students WHERE student_id = ?', (student_id,))
        if row is None:
            raise RuleError('This student does not exist.')
        return Student(**row)

    def get_section(self, section_id):
        row = self.db.query_one(SECTION_SQL + ' WHERE s.section_id = ?', (section_id,))
        if row is None:
            raise RuleError('This section does not exist.')
        return Section(**row)

    def student_sections(self, student_id):
        rows = self.db.query(
            SECTION_SQL
            + ' JOIN enrollments mine ON mine.section_id = s.section_id'
            + ' WHERE mine.student_id = ?',
            (student_id,),
        )
        return [Section(**row) for row in rows]

    def waiting_sections(self, student_id):
        rows = self.db.query(
            SECTION_SQL
            + ' JOIN waitlist w ON w.section_id = s.section_id'
            + ' WHERE w.student_id = ? ORDER BY w.waitlist_id',
            (student_id,),
        )
        return [Section(**row) for row in rows]

    def completed_codes(self, student_id):
        rows = self.db.query(
            'SELECT course_code FROM completed_courses WHERE student_id = ?', (student_id,)
        )
        return {row['course_code'] for row in rows}

    def required_codes(self, course_code):
        rows = self.db.query(
            'SELECT required_code FROM prerequisites WHERE course_code = ?', (course_code,)
        )
        return {row['required_code'] for row in rows}

    # Rules

    def find_problems(self, student_id, section_id):
        """Return a list of reasons that stop the student. Empty means allowed."""
        student = self.get_student(student_id)
        section = self.get_section(section_id)
        current = self.student_sections(student_id)
        completed = self.completed_codes(student_id)
        problems = []

        if section.course_code in completed:
            problems.append(f'You already passed {section.course_code}.')
        if section.course_code in {item.course_code for item in current}:
            problems.append(f'You are already registered in {section.course_code}.')

        # Set difference: what the course needs minus what the student passed.
        missing = self.required_codes(section.course_code) - completed
        if missing:
            problems.append('Prerequisite not passed: ' + ', '.join(sorted(missing)) + '.')

        for item in current:
            if item.course_code != section.course_code and section.overlaps(item):
                problems.append(
                    f'Time clash with {item.label} '
                    f'({item.day} {item.start_time} - {item.end_time}).'
                )

        total = sum(item.credit_hours for item in current) + section.credit_hours
        if total > student.credit_limit:
            problems.append(
                f'Credit limit: this makes {total} hours '
                f'and your limit is {student.credit_limit}.'
            )
        return problems

    def _stop_if_problems(self, student_id, section_id):
        problems = self.find_problems(student_id, section_id)
        if problems:
            raise RuleError('\n'.join(problems))

    # Changing

    def _enroll(self, connection, student_id, section_id):
        connection.execute(
            'INSERT INTO enrollments (student_id, section_id) VALUES (?, ?)',
            (student_id, section_id),
        )
        connection.execute(
            'DELETE FROM waitlist WHERE student_id = ? AND section_id = ?',
            (student_id, section_id),
        )

    def register(self, student_id, section_id):
        # The checks run inside the transaction, so the last seat
        # cannot be taken between the check and the insert.
        with self.db.transaction() as connection:
            self._stop_if_problems(student_id, section_id)
            section = self.get_section(section_id)
            if section.free_seats <= 0:
                raise SectionFullError(f'{section.label} has no free seats.')
            self._enroll(connection, student_id, section_id)

    def drop(self, student_id, section_id):
        """Drop the section and return the students who got a seat."""
        with self.db.transaction() as connection:
            cursor = connection.execute(
                'DELETE FROM enrollments WHERE student_id = ? AND section_id = ?',
                (student_id, section_id),
            )
            if cursor.rowcount == 0:
                raise RuleError('The student is not registered in this section.')
            return self.fill_seats(connection, section_id)

    def join_waitlist(self, student_id, section_id):
        with self.db.transaction() as connection:
            self._stop_if_problems(student_id, section_id)
            section = self.get_section(section_id)
            if section.free_seats > 0:
                raise RuleError(f'{section.label} has a free seat. Register instead.')
            if section in self.waiting_sections(student_id):
                raise RuleError(f'You are already on the waiting list of {section.label}.')
            connection.execute(
                'INSERT INTO waitlist (student_id, section_id) VALUES (?, ?)',
                (student_id, section_id),
            )

    def leave_waitlist(self, student_id, section_id):
        with self.db.transaction() as connection:
            connection.execute(
                'DELETE FROM waitlist WHERE student_id = ? AND section_id = ?',
                (student_id, section_id),
            )

    def fill_seats(self, connection, section_id):
        """Give free seats to the waiting list, first come first served.

        The rules are checked again, because the student may have registered
        in other sections while waiting. Needs an open transaction.
        """
        waiting = self.db.query(
            'SELECT student_id FROM waitlist WHERE section_id = ? ORDER BY waitlist_id',
            (section_id,),
        )
        promoted = []
        for row in waiting:
            if self.get_section(section_id).free_seats <= 0:
                break
            if self.find_problems(row['student_id'], section_id):
                continue
            self._enroll(connection, row['student_id'], section_id)
            promoted.append(row['student_id'])
        return promoted
