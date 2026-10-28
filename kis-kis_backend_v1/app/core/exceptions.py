class DomainError(Exception):
    pass


class UserNotFoundError(DomainError):
    pass


class EmailAlreadyExistsError(DomainError):
    pass


class InvalidCredentialsError(DomainError):
    pass


class ConsentRequiredError(DomainError):
    pass


class ProcessingRestrictedError(DomainError):
    pass


class ChildNotFoundError(DomainError):
    pass


class DuplicateChildError(DomainError):
    pass


class ChatSessionNotFoundError(DomainError):
    pass


class AssignmentNotFoundError(DomainError):
    pass


class AssignmentSkipNotAllowedError(DomainError):
    pass


class NoActiveChatSessionError(DomainError):
    pass


class DatabaseError(DomainError):
    pass
