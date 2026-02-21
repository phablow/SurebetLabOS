# Flask Development Setup Guide

Complete guide to setting up and developing with the SurebetLab Flask application.

## Table of Contents

1. [Environment Setup](#environment-setup)
2. [Configuration Management](#configuration-management)
3. [Running the Development Server](#running-the-development-server)
4. [Database Operations](#database-operations)
5. [Working with Models](#working-with-models)
6. [Testing Workflow](#testing-workflow)
7. [Debugging](#debugging)
8. [Common Tasks](#common-tasks)

## Environment Setup

### 1. Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Linux/Mac)
source venv/bin/activate

# Activate (Windows PowerShell)
venv\Scripts\Activate.ps1

# Activate (Windows cmd)
venv\Scripts\activate.bat

# Verify activation (you should see (venv) in prompt)
which python  # Linux/Mac
where python  # Windows
```

### 2. Install Dependencies

```bash
# Install all dependencies from requirements.txt
pip install -r requirements.txt

# Verify Flask installation
flask --version

# Verify SQLAlchemy installation
python -c "import sqlalchemy; print(sqlalchemy.__version__)"
```

### 3. Environment Variables

The project uses `.flaskenv` for Flask-specific variables and `.env` for secrets (not committed).

```bash
# .flaskenv (tracked in git)
FLASK_APP=app
FLASK_ENV=development
FLASK_DEBUG=1

# .env (NOT tracked, create manually)
DATABASE_URL=sqlite:///surebetlab.db
SECRET_KEY=your-secret-key-here
```

To set custom environment variables:

```bash
# Create .env file
cat > .env << EOF
FLASK_ENV=development
FLASK_DEBUG=1
DATABASE_URL=sqlite:///surebetlab.db
SECRET_KEY=dev-secret-key-12345
EOF

# Load with python-dotenv (already in requirements.txt)
python -m pip install python-dotenv
```

## Configuration Management

The Flask app supports three configurations:

### Development Config
```python
# auto-selected when FLASK_ENV=development
class DevelopmentConfig:
    DEBUG = True
    TESTING = False
    SQLALCHEMY_ECHO = True  # Log all SQL queries
    SQLALCHEMY_DATABASE_URI = "sqlite:///surebetlab.db"
```

### Testing Config
```python
# auto-selected by pytest
class TestingConfig:
    DEBUG = True
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"  # In-memory DB
    WTF_CSRF_ENABLED = False  # Disable CSRF for tests
```

### Production Config
```python
# Used when FLASK_ENV=production
class ProductionConfig:
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
```

### Selecting Configuration

```bash
# Development (default)
export FLASK_ENV=development
flask --app app run

# Testing (automatic with pytest)
pytest tests/

# Production
export FLASK_ENV=production
gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app
```

## Running the Development Server

### Basic Start

```bash
# Start development server on localhost:5000
flask --app app run

# With custom host/port
flask --app app run --host 0.0.0.0 --port 8000

# Enable hot reload (enabled by default with FLASK_DEBUG=1)
FLASK_DEBUG=1 flask --app app run
```

### Server Output

```
 WARNING in app.factory: No config name set, using `development`
 * Debug mode: on
 * Running on http://127.0.0.1:5000
 Press CTRL+C to quit
 * Restarting with reloader
 * Debugger is active!
 * Debugger PIN: 123-456-789
```

### Accessing the App

```bash
# Health check endpoint (once implemented)
curl http://localhost:5000/health

# API endpoints (coming in Phase 5)
curl http://localhost:5000/api/users
curl http://localhost:5000/api/bets
```

## Database Operations

### Initialize Database

```bash
# Create database and apply all migrations
alembic upgrade head

# Verify initialization
python -c "from app.database import SchemaValidator; \
SchemaValidator('surebetlab.db').print_summary()"
```

### Creating Migrations

```bash
# Generate new migration from model changes
alembic revision --autogenerate -m "Add new_table"

# The migration file appears in migrations/versions/
# Review before applying!
cat migrations/versions/xxxxx_add_new_table.py

# Apply migration
alembic upgrade head

# Downgrade if needed
alembic downgrade -1  # Back 1 version
alembic downgrade base  # Back to empty DB
```

### Working with Migrations

```bash
# Check current migration version
alembic current

# View migration history
alembic history --verbose

# Check pending migrations
alembic heads

# Apply specific migration
alembic upgrade +2  # Forward 2 versions

# See migration details before applying
alembic upgrade --sql 0aa9b332fb09  # Show SQL for this migration
```

### Database Reset

```bash
# CAUTION: Completely reset database
rm surebetlab.db
alembic upgrade head

# Alternative: Downgrade then upgrade
alembic downgrade base
alembic upgrade head
```

### Database Inspection

```bash
# Connect to sqlite database
sqlite3 surebetlab.db

# Inside sqlite3 CLI:
sqlite> .tables  # List all tables
sqlite> .schema users  # Show users table schema
sqlite> SELECT COUNT(*) FROM bets;  # Query data
sqlite> .quit  # Exit
```

## Working with Models

### Creating a New Model

```bash
# 1. Create model file in app/models/
cat > app/models/my_model.py << 'EOF'
from app import db
from app.models.base import BaseModel
from app.models.validators import ValidationError

class MyModel(BaseModel):
    __tablename__ = "my_models"
    
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Float)
    
    def __init__(self, user_id, name, value=None):
        if not isinstance(name, str) or len(name) == 0:
            raise ValidationError("Name must be non-empty string")
        self.user_id = user_id
        self.name = name
        self.value = value
EOF

# 2. Add to app/models/__init__.py
echo "from app.models.my_model import MyModel" >> app/models/__init__.py

# 3. Import in app/__init__.py (in create_app)
# Add: from app.models import MyModel

# 4. Create migration
alembic revision --autogenerate -m "Add my_models table"

# 5. Apply migration
alembic upgrade head

# 6. Write tests in tests/test_my_model.py
# 7. Verify tests pass
pytest tests/test_my_model.py -v
```

### Modifying Existing Models

```bash
# 1. Edit model file (e.g., app/models/bet.py)
# Add new field:
#   status_notes = db.Column(db.Text)

# 2. Create migration for the change
alembic revision --autogenerate -m "Add status_notes to bets"

# 3. Review migration file
# Make sure Alembic detected your change correctly

# 4. Apply migration
alembic upgrade head

# 5. Update and run tests
# Test that new field works correctly

# 6. Commit changes
git add app/models/bet.py migrations/versions/xxxxx.py
git commit -m "feat: add status_notes to bets [Story 1.5]"
```

### Using Models in Code

```python
from app import create_app, db
from app.models import User, Bet

app = create_app()

with app.app_context():
    # Create user
    user = User(
        username="johndoe",
        email="john@example.com",
        password="secure_password_123"
    )
    db.session.add(user)
    db.session.commit()
    print(f"Created user: {user.id}")
    
    # Query
    found_user = db.session.get(User, user.id)
    print(found_user.username)
    
    # Update
    found_user.email = "newemail@example.com"
    db.session.commit()
    
    # Delete
    db.session.delete(found_user)
    db.session.commit()
```

## Testing Workflow

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific phase
pytest tests/test_phase1_*.py -v

# Run specific test class
pytest tests/test_phase1_flask_scaffolding.py::TestAppFactory -v

# Run specific test
pytest tests/test_phase1_flask_scaffolding.py::TestAppFactory::test_create_app -v

# Stop on first failure
pytest tests/ -x

# Show print statements
pytest tests/ -s

# Run with verbose output
pytest tests/ -vv

# Run with timeout (30 seconds)
pytest tests/ --timeout=30
```

### Coverage Reports

```bash
# Generate coverage report (requires pytest-cov)
pip install pytest-cov

# Run with coverage
pytest tests/ --cov=app --cov-report=term-missing

# Generate HTML coverage report
pytest tests/ --cov=app --cov-report=html
# Open htmlcov/index.html in browser

# Check coverage for specific module
pytest tests/ --cov=app.models --cov-report=term-missing
```

### Test Structure

All tests follow this pattern:

```python
import pytest
from app import create_app, db
from app.models import User

@pytest.fixture
def app():
    """Create test app with in-memory database."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()

def test_user_creation(app):
    """Test creating a user."""
    # Arrange
    with app.app_context():
        user = User(
            username="testuser",
            email="test@example.com",
            password="password123"
        )
        
        # Act
        db.session.add(user)
        db.session.commit()
        
        # Assert
        assert user.id is not None
        assert user.is_active == True
```

### Writing New Tests

```bash
# Create test file
cat > tests/test_my_feature.py << 'EOF'
import pytest
from app import create_app, db
from app.models import MyModel

@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

def test_my_feature(app):
    with app.app_context():
        # Your test here
        assert True
EOF

# Run your new tests
pytest tests/test_my_feature.py -v
```

## Debugging

### Flask Debug Mode

```bash
# Enable detailed error pages
export FLASK_DEBUG=1
flask --app app run

# Access /health endpoint with disabled caching
# Error pages show full stack traces with local variable inspection
```

### Python Debugger

```python
# Add breakpoint in code
from app.models import User

user = User(...)
breakpoint()  # Python 3.7+

# Or use pdb
import pdb; pdb.set_trace()
```

### Database Debugging

```bash
# Show all SQL queries (enable in DevelopmentConfig)
export SQLALCHEMY_ECHO=1
flask --app app run

# Or in code:
from app import create_app
app = create_app()
app.config['SQLALCHEMY_ECHO'] = True
```

### Test Debugging

```bash
# Run tests with debugger on failure
pytest tests/ --pdb

# Drop into debugger immediately
pytest tests/test_file.py::test_function --pdb --pdbcls=IPython.terminal.debugger:TerminalPdb

# Show all output including prints
pytest tests/ -s

# Run with detailed traceback
pytest tests/ -vv --tb=long
```

### Logging

```python
# Configure logging in app/__init__.py
import logging

def create_app(config_name="development"):
    app = Flask(__name__)
    
    # Set up logging
    if not app.debug:
        handler = logging.FileHandler('app.log')
        handler.setLevel(logging.INFO)
        app.logger.addHandler(handler)
    
    app.logger.info("Application started")
    return app

# Use in code
app.logger.debug("Debug message")
app.logger.info("Info message")
app.logger.warning("Warning message")
app.logger.error("Error message")
```

## Common Tasks

### Adding a New Validator

```bash
# 1. Add to app/models/validators.py
class MyValidator:
    @staticmethod
    def validate(value):
        return isinstance(value, str) and len(value) > 0
    
    @staticmethod
    def validate_or_raise(value):
        if not MyValidator.validate(value):
            raise ValidationError(f"Invalid value: {value}")

# 2. Use in model __init__
class MyModel(BaseModel):
    def __init__(self, name):
        MyValidator.validate_or_raise(name)
        self.name = name

# 3. Test in test_phase2_models_advanced.py
def test_my_validator():
    assert MyValidator.validate("valid")
    assert not MyValidator.validate("")
    
    with pytest.raises(ValidationError):
        MyValidator.validate_or_raise("")
```

### Rolling Back Changes

```bash
# Undo uncommitted model changes
git checkout app/models/my_model.py

# Undo migration (before applying)
rm migrations/versions/xxxxx_my_migration.py

# Rollback applied migration
alembic downgrade -1

# Fresh start: reset entire database
rm surebetlab.db
alembic upgrade head
```

### Checking Dependencies

```bash
# List installed packages
pip list

# Show package version
pip show flask

# Check outdated packages
pip list --outdated

# Update all packages
pip install --upgrade pip
pip install -r requirements.txt --upgrade
```

### Code Quality

```bash
# Lint with flake8 (add to requirements-dev.txt)
pip install flake8
flake8 app/ tests/

# Format with black
pip install black
black app/ tests/

# Type checking with mypy
pip install mypy
mypy app/
```

### Database Size

```bash
# Check database file size
ls -lh surebetlab.db

# Get database statistics
sqlite3 surebetlab.db
sqlite> SELECT COUNT(*) FROM users;
sqlite> SELECT COUNT(*) FROM bets;
sqlite> SELECT COUNT(*) FROM statistics;
```

## Flask CLI Commands

Custom Flask commands defined in app/__init__.py:

```bash
# Initialize database
flask init-db

# Drop all tables
flask drop-db

# Seed database with sample data (coming in Phase 5)
flask seed-db

# Show all registered routes
flask routes
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: No module named 'flask'` | Run `pip install -r requirements.txt` |
| `RuntimeError: Working outside of request context` | Wrap code in `with app.app_context():` |
| `sqlite3.OperationalError: no such table` | Run `alembic upgrade head` |
| Port 5000 already in use | Use `-`port 8000` or kill existing process |
| Migration conflicts | Check `alembic current` and review version files |
| Test failures | Run `pytest -vv --tb=long` for detailed output |

---

**Last Updated:** February 2026  
**Phase:** Foundation (DB-001)  
**Tests:** 58/58 ✅
