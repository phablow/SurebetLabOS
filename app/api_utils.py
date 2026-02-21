"""Common API utilities and response helpers."""

from datetime import datetime
from functools import wraps
from flask import request, jsonify
from app.errors import APIError, InternalServerError


def api_response(data=None, status="success", code=200, message=None, timestamp=None):
    """
    Create a standardized API response.
    
    Args:
        data: Response payload
        status: 'success' or 'error'
        code: HTTP status code
        message: Optional message
        timestamp: Optional datetime (defaults to now)
    
    Returns:
        Tuple of (response_dict, http_code)
    """
    if timestamp is None:
        timestamp = datetime.utcnow().isoformat() + "Z"
    
    response = {
        "status": status,
        "timestamp": timestamp
    }
    
    if data is not None:
        response["data"] = data
    
    if message:
        response["message"] = message
    
    return jsonify(response), code


def error_response(error_code, error_message, http_code=400, details=None, timestamp=None):
    """
    Create a standardized error response.
    
    Args:
        error_code: Error code string
        error_message: Human-readable error message
        http_code: HTTP status code
        details: Optional error details dict
        timestamp: Optional datetime (defaults to now)
    
    Returns:
        Tuple of (response_dict, http_code)
    """
    if timestamp is None:
        timestamp = datetime.utcnow().isoformat() + "Z"
    
    error = {
        "code": error_code,
        "message": error_message
    }
    
    if details:
        error["details"] = details
    
    response = {
        "status": "error",
        "error": error,
        "timestamp": timestamp
    }
    
    return jsonify(response), http_code


def handle_api_error(error):
    """
    Global error handler for APIError exceptions.
    
    Args:
        error: APIError instance
    
    Returns:
        Tuple of (response_dict, http_code)
    """
    return error_response(
        error_code=error.code,
        error_message=error.message,
        http_code=error.status_code,
        details=error.details if error.details else None
    )


def serialize_dict(obj, fields=None, exclude=None):
    """
    Serialize SQLAlchemy model to dict with optional field filtering.
    
    Args:
        obj: SQLAlchemy model instance
        fields: List of fields to include (if None, include all)
        exclude: List of fields to exclude
    
    Returns:
        Dict representation of object
    """
    if hasattr(obj, 'to_dict'):
        data = obj.to_dict()
    else:
        data = {col.name: getattr(obj, col.name) for col in obj.__table__.columns}
    
    # Apply field filtering
    if exclude:
        data = {k: v for k, v in data.items() if k not in exclude}
    
    if fields:
        data = {k: v for k, v in data.items() if k in fields}
    
    return data


def paginate_query(query, page=None, per_page=None):
    """
    Paginate a SQLAlchemy query.
    
    Args:
        query: SQLAlchemy query object
        page: Page number (1-indexed, default 1)
        per_page: Items per page (default 20, max 100)
    
    Returns:
        Tuple of (items, total, page, per_page)
    """
    if page is None:
        page = request.args.get('page', 1, type=int)
    if per_page is None:
        per_page = request.args.get('per_page', 20, type=int)
    
    # Validate pagination params
    if page < 1:
        page = 1
    if per_page < 1:
        per_page = 1
    if per_page > 100:
        per_page = 100
    
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    
    return items, total, page, per_page


def get_pagination_meta(total, page, per_page):
    """
    Create pagination metadata.
    
    Args:
        total: Total items count
        page: Current page number
        per_page: Items per page
    
    Returns:
        Dict with pagination info
    """
    total_pages = (total + per_page - 1) // per_page  # Ceiling division
    
    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1
    }


def validate_request_json(required_fields=None):
    """
    Decorator to validate request JSON content.
    
    Args:
        required_fields: List of required top-level fields
    
    Usage:
        @validate_request_json(required_fields=['username', 'email'])
        def create_user():
            data = request.get_json()
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not request.is_json:
                return error_response(
                    "INVALID_CONTENT_TYPE",
                    "Content-Type must be application/json",
                    http_code=400
                )
            
            data = request.get_json()
            
            if required_fields:
                missing = [f for f in required_fields if f not in data]
                if missing:
                    return error_response(
                        "MISSING_FIELDS",
                        f"Missing required fields: {', '.join(missing)}",
                        http_code=400,
                        details={"missing_fields": missing}
                    )
            
            return f(*args, **kwargs)
        
        return decorated_function
    
    return decorator
