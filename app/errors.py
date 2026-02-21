"""Custom exceptions for API error handling."""


class APIError(Exception):
    """Base API exception."""
    
    def __init__(self, message, code=None, status_code=500, details=None):
        super().__init__(message)
        self.message = message
        self.code = code or self.__class__.__name__
        self.status_code = status_code
        self.details = details or {}


class ValidationError(APIError):
    """400 Bad Request - validation error."""
    
    def __init__(self, message, details=None):
        super().__init__(
            message,
            code="VALIDATION_ERROR",
            status_code=400,
            details=details
        )


class NotFoundError(APIError):
    """404 Not Found error."""
    
    def __init__(self, resource_type, resource_id=None):
        message = f"{resource_type} not found"
        if resource_id:
            message = f"{resource_type} with id {resource_id} not found"
        super().__init__(
            message,
            code="NOT_FOUND",
            status_code=404
        )


class UnauthorizedError(APIError):
    """401 Unauthorized error."""
    
    def __init__(self, message="Unauthorized"):
        super().__init__(
            message,
            code="UNAUTHORIZED",
            status_code=401
        )


class ForbiddenError(APIError):
    """403 Forbidden error."""
    
    def __init__(self, message="Forbidden"):
        super().__init__(
            message,
            code="FORBIDDEN",
            status_code=403
        )


class ConflictError(APIError):
    """409 Conflict - resource already exists."""
    
    def __init__(self, message, details=None):
        super().__init__(
            message,
            code="CONFLICT",
            status_code=409,
            details=details
        )


class InternalServerError(APIError):
    """500 Internal Server Error."""
    
    def __init__(self, message="Internal server error"):
        super().__init__(
            message,
            code="INTERNAL_SERVER_ERROR",
            status_code=500
        )
