"""The main objects of the system."""

from dataclasses import asdict, dataclass

# (minimum GPA, credit hours allowed), highest GPA first.
# These numbers are examples: a real college sets its own.
CREDIT_LIMITS = ((3.0, 21), (2.0, 18), (0.0, 12))


@dataclass(frozen=True)
class User:
    username: str
    role: str
    student_id: str | None

    @property
    def is_admin(self):
        return self.role == 'admin'


@dataclass(frozen=True)
class Student:
    student_id: str
    full_name: str
    email: str
    level: int
    gpa: float

    @property
    def credit_limit(self):
        for minimum_gpa, hours in CREDIT_LIMITS:
            if self.gpa >= minimum_gpa:
                return hours
        return 0


@dataclass(frozen=True)
class Section:
    section_id: int
    course_code: str
    title: str
    credit_hours: int
    section_name: str
    day: str
    start_time: str
    end_time: str
    room: str
    capacity: int
    enrolled: int

    @property
    def free_seats(self):
        return self.capacity - self.enrolled

    @property
    def label(self):
        return f'{self.course_code}-{self.section_name}'

    def overlaps(self, other):
        """Two sections clash when each one starts before the other ends."""
        return (
            self.day == other.day
            and self.start_time < other.end_time
            and other.start_time < self.end_time
        )

    def as_row(self):
        """A dictionary that the tables and the CSV files can use."""
        row = asdict(self)
        row['time'] = f'{self.start_time} - {self.end_time}'
        row['free_seats'] = self.free_seats
        return row
