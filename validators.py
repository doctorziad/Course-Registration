"""Checks and cleans every value before it reaches the database."""

import re
from datetime import datetime

from errors import ValidationError

# A tuple, because the days never change while the program runs.
DAYS = ('Saturday', 'Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday')

EMAIL_PATTERN = re.compile(r'[^@\s]+@[^@\s]+\.[^@\s]+')


def clean_text(value, label, max_length=80):
    text = ' '.join(str(value).split())
    if not text:
        raise ValidationError(f'{label} is required.')
    if len(text) > max_length:
        raise ValidationError(f'{label} must be {max_length} characters or less.')
    return text


def clean_student_id(value):
    text = str(value).strip()
    if len(text) != 7 or not (text.isascii() and text.isdigit()):
        raise ValidationError('Student ID must be exactly 7 digits.')
    return text


def clean_email(value):
    text = clean_text(value, 'Email').lower()
    if not EMAIL_PATTERN.fullmatch(text):
        raise ValidationError('Email must look like name@example.com.')
    return text


def clean_course_code(value):
    """Two letters then three digits. Slicing separates the two parts."""
    text = str(value).replace(' ', '').upper()
    letters, digits = text[:2], text[2:]
    valid = text.isascii() and letters.isalpha() and digits.isdigit()
    if len(text) != 5 or not valid:
        raise ValidationError('Course code must look like IT301.')
    return text


def clean_course_codes(value):
    """Turn 'CS101, it201' into a set, so a repeated code counts once."""
    return {clean_course_code(part) for part in str(value).split(',') if part.strip()}


def clean_number(value, label, low, high, number_type=int):
    try:
        number = number_type(str(value).strip())
    except ValueError as error:
        raise ValidationError(f'{label} must be a number.') from error
    if not low <= number <= high:
        raise ValidationError(f'{label} must be between {low} and {high}.')
    return number


def clean_time(value, label):
    """Return HH:MM with two digits, so times can be compared as text."""
    try:
        return datetime.strptime(str(value).strip(), '%H:%M').strftime('%H:%M')
    except ValueError as error:
        raise ValidationError(f'{label} must look like 09:30.') from error


def clean_day(value):
    text = str(value).strip().capitalize()
    if text not in DAYS:
        raise ValidationError('Choose a day from the list.')
    return text


def clean_password(value):
    text = str(value)
    if len(text) < 6:
        raise ValidationError('Password must be at least 6 characters.')
    return text
