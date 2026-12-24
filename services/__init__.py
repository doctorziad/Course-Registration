"""Business layer: every rule of the system is here, not in the windows."""

from services.auth import AuthService
from services.catalog import CatalogService
from services.registration import RegistrationService
from services.reports import ReportService


class Services:
    """Builds the services once and gives them to the windows."""

    def __init__(self, db):
        self.auth = AuthService(db)
        self.registration = RegistrationService(db)
        self.catalog = CatalogService(db, self.auth, self.registration)
        self.reports = ReportService(db, self.catalog, self.registration)
