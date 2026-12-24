CREATE TABLE IF NOT EXISTS students (
    student_id TEXT PRIMARY KEY CHECK (length(student_id) = 7),
    full_name  TEXT NOT NULL,
    email      TEXT NOT NULL UNIQUE,
    level      INTEGER NOT NULL CHECK (level BETWEEN 1 AND 4),
    gpa        REAL NOT NULL CHECK (gpa BETWEEN 0 AND 4)
);

CREATE TABLE IF NOT EXISTS users (
    username      TEXT PRIMARY KEY,
    salt          TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('admin', 'student')),
    student_id    TEXT UNIQUE REFERENCES students (student_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS courses (
    course_code  TEXT PRIMARY KEY,
    title        TEXT NOT NULL,
    credit_hours INTEGER NOT NULL CHECK (credit_hours BETWEEN 1 AND 6)
);

-- Many to many: a course can require many courses.
CREATE TABLE IF NOT EXISTS prerequisites (
    course_code   TEXT NOT NULL REFERENCES courses (course_code) ON DELETE CASCADE,
    required_code TEXT NOT NULL REFERENCES courses (course_code) ON DELETE RESTRICT,
    PRIMARY KEY (course_code, required_code),
    CHECK (course_code <> required_code)
);

-- Courses that the student already passed.
CREATE TABLE IF NOT EXISTS completed_courses (
    student_id  TEXT NOT NULL REFERENCES students (student_id) ON DELETE CASCADE,
    course_code TEXT NOT NULL REFERENCES courses (course_code) ON DELETE RESTRICT,
    PRIMARY KEY (student_id, course_code)
);

CREATE TABLE IF NOT EXISTS sections (
    section_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code  TEXT NOT NULL REFERENCES courses (course_code) ON DELETE RESTRICT,
    section_name TEXT NOT NULL,
    day          TEXT NOT NULL,
    start_time   TEXT NOT NULL,
    end_time     TEXT NOT NULL,
    room         TEXT NOT NULL,
    capacity     INTEGER NOT NULL CHECK (capacity >= 1),
    UNIQUE (course_code, section_name),
    CHECK (start_time < end_time)
);

-- The primary key makes a duplicate registration impossible.
CREATE TABLE IF NOT EXISTS enrollments (
    student_id    TEXT NOT NULL REFERENCES students (student_id) ON DELETE RESTRICT,
    section_id    INTEGER NOT NULL REFERENCES sections (section_id) ON DELETE RESTRICT,
    registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (student_id, section_id)
);

-- waitlist_id grows with every row, so the smallest one is first in line.
CREATE TABLE IF NOT EXISTS waitlist (
    waitlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  TEXT NOT NULL REFERENCES students (student_id) ON DELETE CASCADE,
    section_id  INTEGER NOT NULL REFERENCES sections (section_id) ON DELETE CASCADE,
    UNIQUE (student_id, section_id)
);
