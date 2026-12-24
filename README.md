# University Course Registration System

Semester project for IT301 - Advanced Programming Tools, Dr. Ahmed Ali Mohammed Warad, 2026-2027.

## Project description

A desktop application for course registration. Students search the course catalog, register, drop and see their timetable. The administrator manages students, courses and sections. The program checks every registration before it is saved and explains why a registration is refused.

## Main features

1. Login with two roles: administrator and student. Passwords are stored as salted hashes.
2. Add, edit, delete and search students, courses and sections.
3. Course catalog with search, a day filter and a free seats filter.
4. Registration rules: prerequisites, time clash, credit limit by GPA, and section capacity.
5. Waiting list: when a seat becomes free, the first student who still passes the rules is registered.
6. Student timetable with total credit hours.
7. Dashboard and section report. The timetable and the report can be exported to CSV.

The credit limits (12, 18 and 21 hours) are examples. They are in `CREDIT_LIMITS` in `models.py`.

## Installation requirements

- Python 3.10 or newer, with Tkinter. The Windows installer from python.org includes it.
- Required Python libraries: none. The project uses the standard library only.

## How to run

Open a terminal in the project folder:

```powershell
python main.py
```

Other commands:

```powershell
python main.py --check
python main.py --reset
python -m unittest discover -s tests -v
```

`--check` tests the database without a window. `--reset` deletes all the data and loads the sample data again.

### Sample accounts

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `admin` | `admin123` |
| Student | `2100001` to `2100004` | `student123` |

These accounts and names are fictional and only for the demonstration.

## Database setup

No setup is needed. The first run creates `data/registration.db` from `database/schema.sql` and adds the sample data.

Tables: `students`, `users`, `courses`, `prerequisites`, `completed_courses`, `sections`, `enrollments`, `waitlist`.

## Project structure

```text
main.py          starts the program
models.py        User, Student and Section classes
validators.py    checks the values that the user types
errors.py        the errors that are shown to the user
database/        schema, connection and sample data
services/        the rules: login, catalog, registration, reports
gui/             the windows
tests/           automated tests
```

The windows call the services, and the services call the database. There is no SQL in the windows.

## Team members

| Name | Planned part |
| --- | --- |
| Ali Assem | `services/registration.py`, `models.py` |
| Ziad Mohamed | `database/`, `services/auth.py` |
| Amr Hesham | `gui/` |
| Ahmed Sayed | `services/catalog.py`, `services/reports.py`, `validators.py` |

## Acknowledgement

An AI assistant wrote the first version of the code, the tests and this file. The team chose the topic.
