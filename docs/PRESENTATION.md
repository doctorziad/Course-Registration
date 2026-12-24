# Presentation text

Eleven slides, 8 to 10 minutes. The bullets go on the slide. The text under "Say" is for the speaker.

## 1. Title

- University Course Registration System
- IT301 - Advanced Programming Tools
- Ali Assem, Ziad Mohamed, Amr Hesham, Ahmed Sayed

**Say:** We built a desktop application that registers students in courses and checks every rule before it saves.

## 2. The problem

- Mistakes are found after the form is submitted
- Free seats are not known while choosing
- Nobody knows who takes a seat that becomes free

**Say:** On paper, an employee checks every form by hand. A student can wait and then hear that two courses are at the same time.

## 3. Our solution

- One application, one database
- The program checks the rules at once
- It shows every broken rule
- A waiting list fills free seats

**Say:** The student gets the answer immediately, and the answer explains what is wrong.

## 4. Features

- Two roles: student and administrator
- Search, add, edit and delete
- Register, drop and waiting list
- Timetable, dashboard and CSV export
- Screenshot: `screenshots/02-dashboard.jpg`

**Say:** The administrator prepares the courses. The student uses the catalog and the timetable.

## 5. The rules

- Prerequisites
- Time clash
- Credit limit by GPA: 12, 18 or 21 hours
- Capacity

**Say:** The prerequisite check is a set difference: what the course needs, minus what the student passed. The credit numbers are examples and can be changed in one place.

## 6. Technologies

- Python
- Tkinter
- SQLite
- unittest, Git and GitHub

**Say:** We need only the standard library. SQLite is one file, so there is no server to install.

## 7. Architecture

- Diagram: section 6.1 of the report
- Windows call services
- Services call the database

**Say:** There is no SQL in the windows. Because of this, we can test all the rules without opening a window.

## 8. Database

- Diagram: section 7.1 of the report
- 8 tables
- Primary keys, foreign keys, UNIQUE and CHECK

**Say:** The key of the enrollments table is the student with the section, so the same registration cannot be saved twice.

## 9. Live demo

1. Log in as administrator and show the dashboard
2. Add a student with GPA 9 and show the message, then correct it
3. Search for the student, edit it and delete it
4. Log in as 2100003 and try IT301: it is full, join the waiting list
5. Log in as 2100002 and drop IT301
6. Log in as 2100003 again: IT301 is in the timetable
7. Export the timetable

**Say:** Nobody moved the student by hand. The program checked the rules again and gave the seat.

Before the demo, close the program and run `python main.py --reset`. It deletes the data and loads the sample data again.

## 10. Testing

- 30 automated tests, all passed
- Rules, waiting list, validation, login and CSV
- Each test uses a new database
- Screenshot: `screenshots/03-tests.jpg`

**Say:** We also test the limits. For example, exactly 12 hours is allowed and 14 is refused.

## 11. Conclusion

- The rules are checked at the moment of registration
- Limits: one computer, one meeting per week, no semesters
- Next: a shared server and semesters

**Say:** Thank you. We are ready for your questions.

---

# Questions to prepare

**Why Python?** The course requires it. It also has Tkinter and SQLite support in the standard library.

**Why SQLite and not MySQL?** The program runs on one computer. SQLite is one file and needs no server. For many users at the same time we would choose a server database.

**Which data structures did you use, and why?** Lists for ordered results, tuples for values that do not change such as the days, sets for passed and required courses because of the set difference, and dictionaries for table rows and forms.

**How do you validate the input?** First `validators.py` checks the format. Then the services check the rules. Last, the database has its own CHECK, UNIQUE and foreign key rules.

**What happens if a database operation fails?** The transaction is rolled back, so nothing is half saved. The user sees a message and the program continues.

**How is the code organized?** Three layers: `gui`, `services` and `database`.

**What are the limitations?** One computer, one weekly meeting for each section, no semesters and no password change.

**How can it be extended?** Replace the windows with a web page and use a server database. The services keep the rules.
