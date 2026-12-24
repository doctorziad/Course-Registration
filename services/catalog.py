"""Add, edit, delete and search students, courses and sections."""

from errors import RuleError, ValidationError
from models import Section
from services.registration import SECTION_SQL
from validators import (
    clean_course_code,
    clean_course_codes,
    clean_day,
    clean_email,
    clean_number,
    clean_password,
    clean_student_id,
    clean_text,
    clean_time,
)


class CatalogService:
    def __init__(self, db, auth, registration):
        self.db = db
        self.auth = auth
        self.registration = registration

    def _known_codes(self, text):
        """Read course codes typed by the user and refuse unknown ones."""
        codes = clean_course_codes(text)
        known = {row['course_code'] for row in self.db.query('SELECT course_code FROM courses')}
        unknown = codes - known
        if unknown:
            raise ValidationError('Unknown course: ' + ', '.join(sorted(unknown)) + '.')
        return codes

    # Students

    def search_students(self, keyword=''):
        pattern = f'%{keyword.strip()}%'
        rows = self.db.query(
            'SELECT * FROM students WHERE student_id LIKE ? OR full_name LIKE ? '
            'ORDER BY student_id',
            (pattern, pattern),
        )
        for row in rows:
            codes = self.registration.completed_codes(row['student_id'])
            row['completed'] = ', '.join(sorted(codes))
        return rows

    def _student_values(self, data):
        return (
            clean_text(data['full_name'], 'Name'),
            clean_email(data['email']),
            clean_number(data['level'], 'Level', 1, 4),
            clean_number(data['gpa'], 'GPA', 0, 4, float),
        )

    def _save_completed(self, connection, student_id, codes):
        connection.execute('DELETE FROM completed_courses WHERE student_id = ?', (student_id,))
        connection.executemany(
            'INSERT INTO completed_courses (student_id, course_code) VALUES (?, ?)',
            [(student_id, code) for code in sorted(codes)],
        )

    def add_student(self, data):
        student_id = clean_student_id(data['student_id'])
        values = self._student_values(data)
        password = clean_password(data['password'])
        completed = self._known_codes(data['completed'])
        with self.db.transaction() as connection:
            connection.execute(
                'INSERT INTO students (student_id, full_name, email, level, gpa) '
                'VALUES (?, ?, ?, ?, ?)',
                (student_id, *values),
            )
            self.auth.insert_user(connection, student_id, password, 'student', student_id)
            self._save_completed(connection, student_id, completed)

    def update_student(self, student_id, data):
        values = self._student_values(data)
        completed = self._known_codes(data['completed'])
        with self.db.transaction() as connection:
            connection.execute(
                'UPDATE students SET full_name = ?, email = ?, level = ?, gpa = ? '
                'WHERE student_id = ?',
                (*values, student_id),
            )
            self._save_completed(connection, student_id, completed)

    def delete_student(self, student_id):
        """The database refuses this while the student is registered in a section."""
        with self.db.transaction() as connection:
            connection.execute('DELETE FROM students WHERE student_id = ?', (student_id,))

    # Courses

    def search_courses(self, keyword=''):
        pattern = f'%{keyword.strip()}%'
        rows = self.db.query(
            'SELECT * FROM courses WHERE course_code LIKE ? OR title LIKE ? ORDER BY course_code',
            (pattern, pattern),
        )
        for row in rows:
            row['requires'] = ', '.join(sorted(self.registration.required_codes(row['course_code'])))
        return rows

    def _course_values(self, data):
        return (
            clean_text(data['title'], 'Title'),
            clean_number(data['credit_hours'], 'Credit hours', 1, 6),
        )

    def _save_required(self, connection, course_code, codes):
        connection.execute('DELETE FROM prerequisites WHERE course_code = ?', (course_code,))
        connection.executemany(
            'INSERT INTO prerequisites (course_code, required_code) VALUES (?, ?)',
            [(course_code, code) for code in sorted(codes)],
        )

    def _stop_if_circle(self, course_code, required):
        """Refuse A needs B while B needs A, also through other courses."""
        to_visit = list(required)
        visited = set()
        while to_visit:
            code = to_visit.pop()
            if code == course_code:
                raise RuleError(f'{course_code} cannot require itself, directly or not.')
            if code not in visited:
                visited.add(code)
                to_visit.extend(self.registration.required_codes(code))

    def add_course(self, data):
        course_code = clean_course_code(data['course_code'])
        values = self._course_values(data)
        required = self._known_codes(data['requires'])
        with self.db.transaction() as connection:
            connection.execute(
                'INSERT INTO courses (course_code, title, credit_hours) VALUES (?, ?, ?)',
                (course_code, *values),
            )
            self._save_required(connection, course_code, required)

    def update_course(self, course_code, data):
        values = self._course_values(data)
        required = self._known_codes(data['requires'])
        self._stop_if_circle(course_code, required)
        with self.db.transaction() as connection:
            connection.execute(
                'UPDATE courses SET title = ?, credit_hours = ? WHERE course_code = ?',
                (*values, course_code),
            )
            self._save_required(connection, course_code, required)

    def delete_course(self, course_code):
        with self.db.transaction() as connection:
            connection.execute('DELETE FROM courses WHERE course_code = ?', (course_code,))

    # Sections

    def search_sections(self, keyword='', day='', only_free=False):
        pattern = f'%{keyword.strip()}%'
        rows = self.db.query(
            SECTION_SQL
            + ' WHERE (s.course_code LIKE ? OR c.title LIKE ?)'
            + ' ORDER BY s.course_code, s.section_name',
            (pattern, pattern),
        )
        sections = [Section(**row) for row in rows]
        if day:
            sections = [section for section in sections if section.day == day]
        if only_free:
            sections = [section for section in sections if section.free_seats > 0]
        return sections

    def _section_values(self, data):
        start = clean_time(data['start_time'], 'Start time')
        end = clean_time(data['end_time'], 'End time')
        if start >= end:
            raise ValidationError('End time must be after start time.')
        return {
            'section_name': clean_text(data['section_name'], 'Section', 10).upper(),
            'day': clean_day(data['day']),
            'start_time': start,
            'end_time': end,
            'room': clean_text(data['room'], 'Room', 20).upper(),
            'capacity': clean_number(data['capacity'], 'Capacity', 1, 500),
        }

    def _stop_if_room_busy(self, values, section_id=None):
        rows = self.db.query(
            'SELECT course_code, section_name FROM sections '
            'WHERE room = ? AND day = ? AND start_time < ? AND end_time > ? '
            'AND section_id <> ?',
            (
                values['room'],
                values['day'],
                values['end_time'],
                values['start_time'],
                section_id or 0,
            ),
        )
        if rows:
            other = f"{rows[0]['course_code']}-{rows[0]['section_name']}"
            raise RuleError(f"Room {values['room']} is used by {other} at this time.")

    def add_section(self, data):
        course_code = clean_course_code(data['course_code'])
        self._known_codes(course_code)
        values = self._section_values(data)
        with self.db.transaction() as connection:
            self._stop_if_room_busy(values)
            connection.execute(
                'INSERT INTO sections (course_code, section_name, day, start_time, '
                'end_time, room, capacity) VALUES (?, ?, ?, ?, ?, ?, ?)',
                (course_code, *values.values()),
            )

    def update_section(self, section_id, data):
        """Save the section and return the waiting students who got a seat."""
        values = self._section_values(data)
        with self.db.transaction() as connection:
            current = self.registration.get_section(section_id)
            moved = any(
                values[key] != getattr(current, key) for key in ('day', 'start_time', 'end_time')
            )
            if moved and current.enrolled:
                raise RuleError('Students are registered, so the time cannot change.')
            if values['capacity'] < current.enrolled:
                raise RuleError(f'{current.enrolled} students are already registered.')
            self._stop_if_room_busy(values, section_id)
            connection.execute(
                'UPDATE sections SET section_name = ?, day = ?, start_time = ?, '
                'end_time = ?, room = ?, capacity = ? WHERE section_id = ?',
                (*values.values(), section_id),
            )
            return self.registration.fill_seats(connection, section_id)

    def delete_section(self, section_id):
        with self.db.transaction() as connection:
            connection.execute('DELETE FROM sections WHERE section_id = ?', (section_id,))
