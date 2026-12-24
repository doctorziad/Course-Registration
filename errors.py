"""The errors that the application shows to the user."""


class AppError(Exception):
    """Base class: the window catches it and shows its message."""


class ValidationError(AppError):
    """The user typed a value that is missing or has a wrong format."""


class RuleError(AppError):
    """A registration rule does not allow the action."""


class SectionFullError(RuleError):
    """The section has no free seat, so the waiting list is offered."""


class DatabaseError(AppError):
    """SQLite refused the command."""
