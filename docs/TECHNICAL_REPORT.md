# University Course Registration System

**Technical report**

| | |
| --- | --- |
| Course | IT301 - Advanced Programming Tools |
| Instructor | Dr. Ahmed Ali Mohammed Warad |
| Department | Software Engineering, Third Year |
| Academic year | 2026-2027 |
| Team | Ali Assem, Ziad Mohamed, Amr Hesham, Ahmed Sayed |
| Source code | https://github.com/doctorziad/Course-Registration |

---

## 1. Introduction

This report describes a desktop application for university course registration. It is written in Python, uses Tkinter for the windows and SQLite for the data.

The application has two kinds of users. A student searches the course catalog, registers in sections, drops them and sees a weekly timetable. An administrator manages the students, the courses and the sections, and reads the reports.

The main work of the program is not storing records. It is deciding whether a registration is allowed. Before it saves anything, it checks the prerequisites, the timetable, the credit hours and the free seats. When a rule is broken, it tells the student every reason, not only the first one.

The idea and the main rules come from UniReg, a requirements and design project that the same team prepared for another course. The code in this repository was written for IT301.

## 2. Problem statement

### 2.1 Background

When registration is done on paper, a student fills in a form and an employee checks it by hand. The employee has to compare the form with the passed courses, the timetable and the number of seats in each section.

### 2.2 The problem

This way of working has four problems:

1. A mistake is found late. The student learns about a time clash or a missing prerequisite after the form is submitted, and starts again.
2. The number of free seats is not known at the moment of choosing.
3. When a student leaves a full section, nobody knows who should take the seat.
4. The same information is written in more than one place, so the copies can disagree.

This description is an assumption of the team about paper registration in general. It was not measured in a specific university.

### 2.3 Target users

- **Students**, who need a quick answer: can I take this section, and if not, why?
- **Registration administrators**, who prepare the courses and the sections and follow how full they are.

### 2.4 Proposed solution

One application with one database. The rules are checked by the program at the moment of registration, and a waiting list gives a free seat to the first student who is allowed to take it.

## 3. Project objectives

1. Provide create, read, update, delete and search for students, courses and sections.
2. Refuse every registration that breaks a rule, and show the reason.
3. Make duplicate registrations impossible in the database itself.
4. Give a free seat to the first allowed student on the waiting list, without work from the administrator.
5. Produce a student timetable and a section report, and export both to CSV.
6. Check the rules with automated tests.

## 4. Functional requirements

| ID | Requirement | User |
| --- | --- | --- |
| FR-01 | Log in with a username and a password | Both |
| FR-02 | Add, edit, delete and search students | Administrator |
| FR-03 | Add, edit, delete and search courses, with their prerequisites | Administrator |
| FR-04 | Add, edit, delete and search sections, with day, time, room and capacity | Administrator |
| FR-05 | Search the catalog by course, filter it by day and by free seats | Student |
| FR-06 | Register in a section | Student |
| FR-07 | Drop a section | Student |
| FR-08 | Join and leave the waiting list of a full section | Student |
| FR-09 | See a weekly timetable with the total credit hours | Student |
| FR-10 | See a dashboard and a report of all sections | Administrator |
| FR-11 | Export the timetable (student) and the section report (administrator) to CSV | Both |

### 4.1 Registration rules

| Rule | The registration is refused when |
| --- | --- |
| Passed course | the student already passed the course |
| Same course | the student is already registered in another section of the course |
| Prerequisite | a required course is not passed yet |
| Time clash | the section overlaps another section of the student |
| Credit limit | the total hours go above the limit of the student |
| Capacity | the section has no free seat (the waiting list is offered) |

The credit limit depends on the GPA:

| GPA | Hours allowed |
| --- | --- |
| 3.0 and above | 21 |
| 2.0 to less than 3.0 | 18 |
| Less than 2.0 | 12 |

These numbers are examples. A real college can change them in one place, `CREDIT_LIMITS` in `models.py`.

### 4.2 Use case diagram

```mermaid
flowchart LR
    student([Student])
    admin([Administrator])

    subgraph system [University Course Registration System]
        login((Log in))
        search((Search the catalog))
        register((Register in a section))
        check((Check the rules))
        waiting((Join the waiting list))
        drop((Drop a section))
        timetable((View and export the timetable))
        students((Manage students))
        courses((Manage courses))
        sections((Manage sections))
        report((View and export the section report))
    end

    student --- login
    student --- search
    student --- register
    student --- drop
    student --- timetable
    admin --- login
    admin --- students
    admin --- courses
    admin --- sections
    admin --- report
    register -. include .-> check
    waiting -. extend .-> register
```

## 5. Non-functional requirements

| Quality | How the system supports it |
| --- | --- |
| Usability | One window with tabs. Every refusal has a clear message. A form stays open after an error, so the user does not type the values again. |
| Reliability | Changes are saved in transactions. If one step fails, none of the steps is saved. |
| Data integrity | Primary keys, foreign keys, `UNIQUE` and `CHECK` rules in the database. |
| Security | Passwords are stored as salted hashes. SQL commands use parameters. |
| Maintainability | Three layers. The windows contain no SQL and no rules. |
| Portability | Only the Python standard library is needed, so there is nothing to install after Python. |

## 6. System architecture

### 6.1 Layers

```mermaid
flowchart TD
    subgraph presentation [Presentation layer - gui/]
        app[app.py: login and tabs]
        studentview[student_view.py]
        adminview[admin_view.py]
        widgets[widgets.py: table, form]
    end
    subgraph business [Business layer - services/]
        auth[auth.py]
        registration[registration.py]
        catalog[catalog.py]
        reports[reports.py]
    end
    subgraph data [Data layer - database/]
        connection[connection.py]
        schema[schema.sql]
        file[(registration.db)]
    end
    app --> studentview
    app --> adminview
    studentview --> widgets
    adminview --> widgets
    presentation --> business
    business --> connection
    schema --> connection
    connection --> file
```

Each layer talks only to the layer below it:

- **Presentation.** Shows data and collects input. It calls a service and shows the result.
- **Business.** Contains every rule. It does not know that Tkinter exists, so the tests can use it without a window.
- **Data.** Opens SQLite and runs the commands.

Three files are shared: `models.py` (the classes), `validators.py` (input checks) and `errors.py` (the errors that the user sees).

### 6.2 What happens when a student registers

```mermaid
sequenceDiagram
    actor S as Student
    participant W as CatalogTab
    participant R as RegistrationService
    participant D as Database
    S->>W: selects a section and presses Register
    W->>R: register(student_id, section_id)
    R->>D: BEGIN IMMEDIATE
    R->>D: read student, section and current sections
    R->>R: find_problems()
    alt a rule is broken
        R->>D: ROLLBACK
        R-->>W: RuleError with all the reasons
        W-->>S: error message
    else the section is full
        R->>D: ROLLBACK
        R-->>W: SectionFullError
        W-->>S: Join the waiting list?
    else allowed
        R->>D: INSERT INTO enrollments
        R->>D: COMMIT
        W-->>S: You are registered
    end
```

The checks run inside the transaction. `BEGIN IMMEDIATE` locks the database for writing, so another copy of the program cannot take the last seat between the check and the insert.

### 6.3 Technologies

| Part | Choice | Reason |
| --- | --- | --- |
| Language | Python 3.10 or newer | Required by the course |
| Windows | Tkinter with `ttk` | Comes with Python and is enough for forms and tables |
| Database | SQLite | One file, no server to install, supports foreign keys and transactions |
| Tests | `unittest` | Part of the standard library |
| Version control | Git and GitHub | Shared code and history |

## 7. Database design

### 7.1 ER diagram

```mermaid
erDiagram
    STUDENTS ||--o| USERS : "logs in with"
    STUDENTS ||--o{ COMPLETED_COURSES : passed
    COURSES ||--o{ COMPLETED_COURSES : "is passed in"
    COURSES ||--o{ PREREQUISITES : requires
    COURSES ||--o{ PREREQUISITES : "is required by"
    COURSES ||--o{ SECTIONS : has
    STUDENTS ||--o{ ENROLLMENTS : makes
    SECTIONS ||--o{ ENROLLMENTS : contains
    STUDENTS ||--o{ WAITLIST : "waits in"
    SECTIONS ||--o{ WAITLIST : "is waited for"

    STUDENTS {
        text student_id PK
        text full_name
        text email UK
        integer level
        real gpa
    }
    USERS {
        text username PK
        text salt
        text password_hash
        text role
        text student_id FK
    }
    COURSES {
        text course_code PK
        text title
        integer credit_hours
    }
    PREREQUISITES {
        text course_code PK, FK
        text required_code PK, FK
    }
    COMPLETED_COURSES {
        text student_id PK, FK
        text course_code PK, FK
    }
    SECTIONS {
        integer section_id PK
        text course_code FK
        text section_name
        text day
        text start_time
        text end_time
        text room
        integer capacity
    }
    ENROLLMENTS {
        text student_id PK, FK
        integer section_id PK, FK
        text registered_at
    }
    WAITLIST {
        integer waitlist_id PK
        text student_id FK
        integer section_id FK
    }
```

### 7.2 Tables

| Table | Purpose |
| --- | --- |
| `students` | Personal data, level and GPA |
| `users` | Login name, password hash and role. The administrator has no `student_id` |
| `courses` | Code, title and credit hours |
| `prerequisites` | Which course requires which course (many to many) |
| `completed_courses` | Which student passed which course (many to many) |
| `sections` | One weekly meeting of a course: day, time, room and capacity |
| `enrollments` | Which student is registered in which section (many to many) |
| `waitlist` | Students who wait for a seat, in order |

### 7.3 Design decisions

**The number of registered students is not stored.** It is counted from `enrollments` every time. A stored number could become wrong if one update is forgotten.

**The primary key of `enrollments` is the pair (student, section).** The same registration cannot be saved twice, even if the program has a mistake.

**`waitlist_id` gives the order.** It grows with every new row, so the smallest number is the first in line.

**Deleting is limited.** A student with registrations, a section with students and a course with sections cannot be deleted (`ON DELETE RESTRICT`). Rows that have no meaning alone, such as the login of a deleted student, are deleted with it (`ON DELETE CASCADE`).

**Foreign keys are turned on.** SQLite ignores foreign keys unless `PRAGMA foreign_keys = ON` runs for each connection. The `Database` class does this when it opens the file.

### 7.4 Operations

| Operation | Example in the code |
| --- | --- |
| Create | `CatalogService.add_student`, `RegistrationService.register` |
| Read | `CatalogService.search_sections`, `RegistrationService.student_sections` |
| Update | `CatalogService.update_course`, `CatalogService.update_section` |
| Delete | `CatalogService.delete_student`, `RegistrationService.drop` |
| Search | `CatalogService.search_students` by ID or name |
| Validation | `validators.py` first, then the rules of the database |

All values are sent as parameters and never joined to the SQL text:

```python
self.db.query('SELECT * FROM students WHERE student_id = ?', (student_id,))
```

## 8. Implementation

### 8.1 Source code

| File | Content |
| --- | --- |
| `main.py` | Starts the program and reads the options `--check` and `--reset` |
| `models.py` | `User`, `Student` and `Section` |
| `validators.py` | Checks and cleans every typed value |
| `errors.py` | `AppError` and the errors that inherit from it |
| `database/` | Tables, connection, transactions and sample data |
| `services/auth.py` | Login and password hashing |
| `services/registration.py` | Rules, registering, dropping and the waiting list |
| `services/catalog.py` | Students, courses and sections |
| `services/reports.py` | Timetable, dashboard numbers and CSV |
| `gui/` | Login, student tabs and administrator tabs |
| `tests/` | Automated tests |

### 8.2 Checking the rules

`find_problems` collects all the reasons in a list. An empty list means that the student is allowed. The prerequisite rule is a set difference:

```python
missing = self.required_codes(section.course_code) - completed
```

If a course requires `{CS101, CS102}` and the student passed `{CS101}`, the result is `{CS102}`.

### 8.3 Time clash

Two sections clash when they are on the same day and each one starts before the other ends:

```python
self.day == other.day
and self.start_time < other.end_time
and other.start_time < self.end_time
```

Times are always saved with two digits, such as `09:00`. This makes it correct to compare them as text. A section that starts exactly when another one ends is not a clash.

### 8.4 Waiting list

When a student drops a section, or the administrator increases its capacity, `fill_seats` goes through the waiting list in order. It checks the rules again for each student, because the student may have registered in other sections while waiting. A student who now breaks a rule is skipped and keeps the place in the list.

The drop and the new registration are in the same transaction, so the seat is never lost between them.

### 8.5 Prerequisite circles

If CS102 requires CS101, then CS101 must not require CS102, also not through a third course. `_stop_if_circle` follows the prerequisites with a `while` loop and remembers the visited courses in a set. If it arrives back at the first course, the change is refused.

### 8.6 Errors

| Error | Raised when |
| --- | --- |
| `ValidationError` | a typed value is missing or wrong |
| `RuleError` | a registration rule refuses the action |
| `SectionFullError` | the section is full, so the waiting list can be offered |
| `DatabaseError` | SQLite refuses the command |

All of them inherit from `AppError`. The windows catch `AppError` and show its message. An unexpected error is written to `data/app.log`, and the user sees a general message.

### 8.7 Passwords

The program does not store passwords. It stores the result of PBKDF2 with SHA-256, 100,000 rounds and a random salt for each user. Two users with the same password have different hashes.

### 8.8 Python concepts

| Concept | Where it is used |
| --- | --- |
| Variables and data types | Text, integers, decimals and booleans in the models and the windows |
| Input and output | Forms, tables and message boxes in `gui/` |
| Conditional statements | The rules in `find_problems` |
| Loops | `for` in `fill_seats`, `while` in `_stop_if_circle` |
| Functions | The checks in `validators.py` |
| List | The problems that stop a registration |
| Tuple | `DAYS` and `CREDIT_LIMITS`, which do not change |
| Set | Passed and required courses |
| Dictionary | Table rows and form values |
| String processing | Slicing in `clean_course_code`, `split` in `clean_course_codes` |
| Exception handling | `errors.py`, `transaction` and the `guarded` decorator |
| File handling | Reading `schema.sql`, writing CSV files |
| Object-oriented programming | Service classes, data classes, and three tabs that inherit from `RecordTab` |

## 9. Testing and results

### 9.1 Automated tests

Each test starts with a new database in memory, so the tests do not affect each other or the real data.

| File | Tests | What it checks |
| --- | --- | --- |
| `tests/test_registration.py` | 12 | Registration rules and waiting list |
| `tests/test_catalog.py` | 14 | Add, edit, delete, search, validation and login |
| `tests/test_reports.py` | 4 | Timetable order, dashboard numbers and CSV |
| **Total** | **30** | |

Result of the run on 24 December 2026 on Windows:

```text
Ran 30 tests in 6.107s

OK
```

![Test results in the terminal](screenshots/03-tests.jpg)

### 9.2 Important cases

| Case | Expected result | Result |
| --- | --- | --- |
| Missing prerequisite | Refused, nothing saved | Passed |
| Two sections at the same time | Refused | Passed |
| One section starts when the other ends | Allowed | Passed |
| Exactly 12 hours with a limit of 12 | Allowed | Passed |
| 14 hours with a limit of 12 | Refused | Passed |
| Full section | Refused | Passed |
| Student drops a full section | First waiting student is registered | Passed |
| First waiting student now breaks a rule | Skipped, the next student is registered | Passed |
| Email already used | Refused, no student and no login saved | Passed |
| SQL text typed in the search box | Treated as normal text | Passed |
| CSV saved in a folder that does not exist | Clear error message | Passed |

### 9.3 Manual test of the windows

The automated tests do not open the windows, so these steps were done by hand on 24 December 2026.

| Step | Result |
| --- | --- |
| Start the program | The login window opens |
| Log in as administrator | The dashboard shows 4 students, 8 courses, 9 sections, 2 registrations, 1 full section and 0 waiting |
| Karim (2100003) asks for IT301, which is full | He joins the waiting list. His timetable shows 0 of 12 hours |
| Omar (2100002) drops IT301 | Karim is registered without any other action. His timetable shows 3 of 12 hours |
| Add a student with GPA 9 | Refused: "GPA must be between 0 and 4." |
| Correct the GPA to 3 and save | The student is added |
| Search for "test" | Only the new student is shown |
| Change the GPA to 3.5, then delete the student | Both changes appear in the table |
| Export the timetable to CSV | The file opens in Excel with the correct row |

One problem was found by hand: a student who asked twice for the same waiting list saw only "This record already exists." The message now says that the student is already on the waiting list, and a test checks it.

### 9.4 Screenshots

**Login**

![Login window](screenshots/01-login.jpg)

**Dashboard of the administrator**

![Dashboard](screenshots/02-dashboard.jpg)

**Karim waits for IT301**

![Waiting list](screenshots/04-waiting-list.jpg)

**Karim gets the seat after Omar drops the section**

![Seat from the waiting list](screenshots/05-seat-from-waiting-list.jpg)

**A wrong GPA is refused**

![Validation message](screenshots/06-wrong-gpa.jpg)

**Search for a student**

![Search](screenshots/07-search-student.jpg)

**The exported timetable in Excel**

![CSV file](screenshots/08-csv-in-excel.jpg)

## 10. Challenges and limitations

### 10.1 Difficult points in the design

| Difficulty | Solution |
| --- | --- |
| A waiting student can become not allowed while waiting | The rules are checked again before the seat is given |
| Two copies of the program can ask for the last seat | The check and the insert are in one locked transaction |
| SQLite does not use foreign keys by default | They are turned on for every connection |
| Prerequisites can form a circle | The program follows the chain before saving |

### 10.2 Limitations

1. The database is a file on one computer. Students cannot use the system from their own devices.
2. A section has one meeting per week.
3. There are no semesters. The data describes one registration period.
4. A user cannot change the password from the program.
5. If the administrator lowers the GPA of a student, the current registrations stay, even if they are above the new limit.
6. There is no advisor approval and no email notification.

## 11. Conclusion

The project delivers a working registration system with a graphical interface and a relational database. The program refuses registrations that break a rule and explains why, and the waiting list works without the administrator.

The separation into three layers is the most useful decision for the future. The windows could be replaced by a web page while most of the services and the database design stay the same. Good next steps are semesters, more than one meeting per week, changing the password, and a shared server database.

## 12. References

1. Python Software Foundation, *tkinter - Python interface to Tcl/Tk*, https://docs.python.org/3/library/tkinter.html
2. Python Software Foundation, *sqlite3 - DB-API 2.0 interface for SQLite databases*, https://docs.python.org/3/library/sqlite3.html
3. Python Software Foundation, *unittest - Unit testing framework*, https://docs.python.org/3/library/unittest.html
4. Python Software Foundation, *hashlib - Secure hashes and message digests*, https://docs.python.org/3/library/hashlib.html
5. SQLite, *Foreign Key Support*, https://www.sqlite.org/foreignkeys.html
6. SQLite, *Transaction*, https://www.sqlite.org/lang_transaction.html

## Appendix A. Planned parts of the team

| Member | Part |
| --- | --- |
| Ali Assem | Registration rules and models |
| Ziad Mohamed | Database and login |
| Amr Hesham | Windows |
| Ahmed Sayed | Catalog, reports and validation |

## Appendix B. Use of AI

An AI assistant wrote the first version of the code, the tests, the README, this report and the presentation text. The team chose the topic, ran the tests and checked the windows by hand.
