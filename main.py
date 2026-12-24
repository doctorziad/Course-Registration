"""Start the program.

python main.py          open the window
python main.py --check  test the database without a window
python main.py --reset  delete the data and load the sample data again
"""

import argparse
import logging
from pathlib import Path

from database.connection import Database
from database.sample_data import load_sample_data
from errors import AppError
from services import Services

DATA_FOLDER = Path(__file__).with_name('data')
DATABASE_FILE = DATA_FOLDER / 'registration.db'


def open_services(path):
    """Open the database and add the sample data on the first run."""
    db = Database(path)
    db.create_tables()
    services = Services(db)
    if db.query_one('SELECT username FROM users LIMIT 1') is None:
        load_sample_data(services)
    return db, services


def main():
    parser = argparse.ArgumentParser(description='University Course Registration System')
    parser.add_argument('--check', action='store_true', help='test without a window')
    parser.add_argument('--reset', action='store_true', help='load the sample data again')
    options = parser.parse_args()

    DATA_FOLDER.mkdir(exist_ok=True)
    logging.basicConfig(
        filename=DATA_FOLDER / 'app.log',
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(message)s',
        encoding='utf-8',
    )

    try:
        if options.reset:
            DATABASE_FILE.unlink(missing_ok=True)
        db, services = open_services(DATABASE_FILE)
    except (AppError, OSError) as error:
        logging.exception('The program could not start')
        print(f'The program could not start: {error}')
        return 1

    try:
        if options.check:
            for name, number in services.reports.summary().items():
                print(f'{name}: {number}')
        else:
            # Imported here, so --check works on a computer without a screen.
            from gui.app import RegistrationApp

            RegistrationApp(services).mainloop()
    finally:
        db.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
