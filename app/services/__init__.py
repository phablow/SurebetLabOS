"""Service layer for SurebetLab application.

This module provides business logic services for:
- Betting operations (BettingService)
- Statistics and analytics (StatisticsService)
- Model management (ModelService)
"""
from app.services.exceptions import (
    BettingServiceError,
    ValidationError,
    NotFoundError,
)
from app.services.betting_service import BettingService
from app.services.statistics_service import StatisticsService
from app.services.model_service import ModelService

__all__ = [
    'BettingService',
    'StatisticsService',
    'ModelService',
    'BettingServiceError',
    'ValidationError',
    'NotFoundError',
]

from app.services.backup_service import BackupService

__all__ = ['BackupService']
