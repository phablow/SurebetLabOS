"""Structured logging configuration with structlog."""

import sys
import logging
import structlog
from datetime import datetime
from pythonjsonlogger import jsonlogger


def configure_structlog(log_level: str = "INFO", json_output: bool = True):
    """
    Configure structlog for structured logging with JSON output.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        json_output: Whether to output JSON format (True for production, False for dev)
    
    Returns:
        Configured logger instance
    """
    
    if json_output:
        # JSON output configuration
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso", utc=True),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer(),
            ],
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    else:
        # Development output configuration (readable)
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso", utc=True),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.dev.ConsoleRenderer(),
            ],
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    
    # Get configured logger
    logger = structlog.get_logger()
    
    # Set log level
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )
    
    return logger


def get_logger(name: str = __name__):
    """
    Get a structlog logger instance.
    
    Args:
        name: Logger name (typically __name__)
    
    Returns:
        Configured structlog logger
    """
    return structlog.get_logger(name)


def bind_context(**kwargs):
    """
    Bind context variables that persist across log calls.
    
    Args:
        **kwargs: Context variables (request_id, user_id, story_id, etc.)
    
    Example:
        bind_context(user_id=123, request_id="abc-123")
        logger.info("event_name", key="value")
        # Both context variables and event data will be logged
    """
    structlog.contextvars.bind_contextvars(**kwargs)


def unbind_context(*keys):
    """
    Unbind context variables.
    
    Args:
        *keys: Context variable names to remove
    
    Example:
        unbind_context("user_id", "request_id")
    """
    structlog.contextvars.unbind_contextvars(*keys)


def clear_context():
    """Clear all context variables."""
    structlog.contextvars.clear_contextvars()
