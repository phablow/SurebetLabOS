"""API route blueprints."""

from flask import Blueprint
from .users import users_bp
from .bets import bets_bp
from .statistics import statistics_bp
from .models import models_bp

__all__ = ['users_bp', 'bets_bp', 'statistics_bp', 'models_bp']
