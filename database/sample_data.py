"""Fictional records for the first run and for the tests."""

ADMIN_LOGIN = ('admin', 'admin123')
STUDENT_PASSWORD = 'student123'

# code, title, credit hours, prerequisites
COURSES = (
    ('CS101', 'Introduction to Programming', 3, ''),
    ('CS102', 'Data Structures', 3, 'CS101'),
    ('IT201', 'Database Systems', 3, 'CS101'),
    ('IT301', 'Advanced Programming Tools', 3, 'CS101'),
    ('SE301', 'Software Architecture', 3, 'CS102'),
    ('MA101', 'Mathematics', 3, ''),
    ('ST101', 'Statistics', 3, ''),
    ('EN101', 'Technical English', 2, ''),
)

# course, section, day, start, end, room, capacity
SECTIONS = (
    ('CS101', 'S1', 'Saturday', '12:00', '14:00', 'A1', 30),
    ('CS102', 'S1', 'Saturday', '09:00', '11:00', 'A1', 30),
    ('IT201', 'S1', 'Sunday', '09:00', '11:00', 'A1', 30),
    ('MA101', 'S1', 'Sunday', '10:00', '12:00', 'B1', 40),
    ('IT301', 'S1', 'Monday', '09:00', '11:00', 'LAB1', 2),
    ('MA101', 'S2', 'Tuesday', '09:00', '11:00', 'B1', 40),
    ('ST101', 'S1', 'Wednesday', '09:00', '11:00', 'B1', 40),
    ('EN101', 'S1', 'Wednesday', '12:00', '13:30', 'C1', 25),
    ('SE301', 'S1', 'Thursday', '09:00', '11:00', 'A1', 30),
)

# id, name, level, gpa, completed courses
STUDENTS = (
    ('2100001', 'Mona Adel', 3, 3.4, 'CS101, CS102'),
    ('2100002', 'Omar Samy', 3, 2.5, 'CS101'),
    ('2100003', 'Karim Nabil', 2, 1.8, 'CS101'),
    ('2100004', 'Salma Tarek', 1, 3.1, ''),
)

# These two fill IT301-S1, so the waiting list can be shown at once.
FULL_SECTION = ('IT301', 'S1')
REGISTERED = ('2100001', '2100002')


def load_sample_data(services):
    """Use the services, so sample records pass the same checks as real ones."""
    catalog = services.catalog
    services.auth.create_admin(*ADMIN_LOGIN)

    for code, title, hours, required in COURSES:
        catalog.add_course({
            'course_code': code,
            'title': title,
            'credit_hours': hours,
            'requires': required,
        })

    keys = ('course_code', 'section_name', 'day', 'start_time', 'end_time', 'room', 'capacity')
    for values in SECTIONS:
        catalog.add_section(dict(zip(keys, values)))

    for student_id, name, level, gpa, completed in STUDENTS:
        catalog.add_student({
            'student_id': student_id,
            'full_name': name,
            'email': f'{student_id}@example.com',
            'level': level,
            'gpa': gpa,
            'completed': completed,
            'password': STUDENT_PASSWORD,
        })

    for section in catalog.search_sections():
        if (section.course_code, section.section_name) == FULL_SECTION:
            for student_id in REGISTERED:
                services.registration.register(student_id, section.section_id)
