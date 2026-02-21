"""WSGI entry point for the application."""
import os
from app import create_app, db

app = create_app(os.environ.get("FLASK_ENV", "development"))


@app.shell_context_processor
def make_shell_context():
    """Register objects to the shell context."""
    from app.models import User, Bet, Statistics, ModelMetric, AuditLog
    
    return {
        "db": db,
        "User": User,
        "Bet": Bet,
        "Statistics": Statistics,
        "ModelMetric": ModelMetric,
        "AuditLog": AuditLog,
    }


if __name__ == "__main__":
    app.run()
