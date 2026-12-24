"""Opens SQLite and runs the SQL commands."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from errors import DatabaseError

SCHEMA_FILE = Path(__file__).with_name('schema.sql')


def explain(error):
    """Turn an SQLite message into one that a user understands."""
    text = str(error)
    if 'UNIQUE' in text:
        return 'This record already exists.'
    if 'FOREIGN KEY' in text:
        return 'Other records use this one, so it cannot be deleted.'
    if 'CHECK' in text:
        return 'The database rejected a value that is out of range.'
    return f'Database error: {text}'


class Database:
    def __init__(self, path):
        try:
            self.connection = sqlite3.connect(str(path))
            self.connection.row_factory = sqlite3.Row
            # SQLite ignores foreign keys unless this is on.
            self.connection.execute('PRAGMA foreign_keys = ON')
        except sqlite3.Error as error:
            raise DatabaseError(explain(error)) from error

    def create_tables(self):
        try:
            self.connection.executescript(SCHEMA_FILE.read_text(encoding='utf-8'))
        except (sqlite3.Error, OSError) as error:
            raise DatabaseError(explain(error)) from error

    def query(self, sql, values=()):
        """Run a SELECT. Values go in ? places and never inside the SQL text."""
        try:
            return [dict(row) for row in self.connection.execute(sql, values)]
        except sqlite3.Error as error:
            raise DatabaseError(explain(error)) from error

    def query_one(self, sql, values=()):
        rows = self.query(sql, values)
        return rows[0] if rows else None

    @contextmanager
    def transaction(self):
        """Save all the changes in the block, or none of them."""
        try:
            self.connection.execute('BEGIN IMMEDIATE')
            yield self.connection
            self.connection.commit()
        except sqlite3.Error as error:
            self.connection.rollback()
            raise DatabaseError(explain(error)) from error
        except Exception:
            self.connection.rollback()
            raise

    def close(self):
        self.connection.close()
