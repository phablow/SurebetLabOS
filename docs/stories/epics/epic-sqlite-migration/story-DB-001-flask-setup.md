# 🌊 Story DB-001: Flask + SQLAlchemy Setup

**Story ID:** DB-001  
**Epic:** EPIC-SQLITE-001  
**Wave:** 1 (Foundation Setup)  
**Sprint:** Sprint 1  
**Status:** Draft  
**Story Points:** 8  
**Complexity:** Medium  
**Priority:** P1 (Critical Path)

---

## 📝 Story Title

Setup Flask Web Server + SQLAlchemy ORM + SQLite Database Schema

---

## 📖 Description

As a **developer**, I want to **scaffold a Flask application with SQLAlchemy ORM** connected to a **SQLite database**, so that I can **have a production-ready foundation for the database migration and web dashboard**.

### Why This Matters
- Current system has JSON file storage - zero schema enforcement
- Web dashboard requires Flask + structured data models
- SQLAlchemy ORM enables safe migrations and full ORM capabilities
- SQLite is zero-config, ACID compliant, perfect for MVP

---

## ✅ Acceptance Criteria

### Criterion 1: Flask App Scaffolding
**Given** a new Flask project structure  
**When** I run `flask run` from the workspace root  
**Then** the Flask development server starts on `http://localhost:5000` without errors

- [ ] Flask app initialized with proper blueprint structure
- [ ] `app/__init__.py` creates the Flask app instance
- [ ] `app/main.py` or `routes/` contains basic routes
- [ ] `.flaskenv` configured for development mode
- [ ] Server starts within 2 seconds

### Criterion 2: SQLAlchemy ORM Setup
**Given** the Flask app  
**When** I import models from `app.models`  
**Then** SQLAlchemy models are properly configured and can be instantiated

- [ ] `db = SQLAlchemy(app)` initialized in `app/__init__.py`
- [ ] Models inherit from `db.Model` base class
- [ ] Relationship definitions are correct and testable
- [ ] Type hints on all model attributes
- [ ] No circular import issues

### Criterion 3: SQLite Database Schema
**Given** the SQLAlchemy models  
**When** I run `flask db upgrade` (or equivalent schema creation)  
**Then** `surebetlab.db` file is created with all tables, indices, and constraints

**Tables to create:**
- [ ] `users` table (id, username, email, password_hash, created_at)
- [ ] `bets` table (id, user_id, timestamp, sport, bookmakers, potential_profit, roi, status, etc.)
- [ ] `statistics` table (user aggregates)
- [ ] `model_metrics` table (AI model execution tracking)
- [ ] `audit_log` table (activity log)

**Indices to create:**
- [ ] `idx_bets_user_timestamp` on (user_id, timestamp DESC)
- [ ] `idx_bets_status` on (status)
- [ ] `idx_model_metrics_user_timestamp`
- [ ] `idx_audit_log_user_timestamp`

**Constraints:**
- [ ] Foreign keys properly defined
- [ ] NOT NULL constraints where required
- [ ] UNIQUE constraints (email, username)

### Criterion 4: Database Connection
**Given** the Flask app  
**When** I create a database session  
**Then** I can query the database without errors

- [ ] `db.create_all()` works and creates tables
- [ ] Can insert a test record: `user = User(username="test")`
- [ ] Can query: `User.query.all()` returns list
- [ ] Connection pooling configured (min 5, max 10 connections)

### Criterion 5: Migration Infrastructure
**Given** the SQLAlchemy setup  
**When** I modify a model and run migrations  
**Then** Alembic tracks schema changes safely

- [ ] Alembic initialized (`flask db init`)
- [ ] Migration scripts in `migrations/versions/`
- [ ] Can create migration: `flask db migrate -m "initial schema"`
- [ ] Can apply migration: `flask db upgrade`
- [ ] Migration tracks timestamps and can be rolled back

### Criterion 6: Error Handling
**Given** invalid database operations  
**When** I attempt them  
**Then** errors are caught and logged appropriately

- [ ] Integrity constraint violations raise descriptive errors
- [ ] Connection errors have retry logic (max 3 retries)
- [ ] Database operations wrapped in try/except with logging

### Criterion 7: Configuration Management
**Given** development and production environments  
**When** I set different config values  
**Then** Flask loads the correct database URL

- [ ] `app/config.py` defines `Config`, `DevelopmentConfig`, `ProductionConfig`
- [ ] SQLite path: `sqlite:///surebetlab.db` (dev)
- [ ] `SQLALCHEMY_ECHO = False` in production
- [ ] `SQLALCHEMY_TRACK_MODIFICATIONS = False` set globally

### Criterion 8: Documentation
**Given** the new Flask app  
**When** I read the documentation  
**Then** I understand how to use the ORM and schema

- [ ] `docs/DATABASE_SCHEMA.md` created with full schema documentation
- [ ] `docs/FLASK_SETUP.md` explains project structure
- [ ] `README.md` updated with setup instructions
- [ ] Inline comments on all model classes

---

## 📋 Scope Definition

### IN Scope ✅
- Flask app scaffolding (blueprints, app factory pattern)
- SQLAlchemy ORM models for all 5 tables
- Alembic migration setup
- SQLite database creation
- Configuration management (dev, test, prod)
- Basic error handling
- Schema documentation

### OUT of Scope ❌
- Web routes/endpoints (saved for Dashboard story)
- Authentication/authorization
- API specification (saved for API story)
- Performance optimization (indexes exist but not tuned)
- Load testing

---

## 🔗 Story Dependencies

### Must Complete Before This Story
- ❌ None (this is the foundation)

### Blocks These Stories
- ✅ DB-002 (Migration script depends on this schema)
- ✅ DB-003 (Dual-write depends on this models)
- ✅ DB-004 (Logging can start in parallel mid-story)
- ✅ DB-005 (Tests depend on this schema)

### Related Artifacts
- 📄 ARCHITECTURE.md (Section 3 - Data Model)
- 📄 PLAN_SQLITE_MIGRATION.md (Section 2 - Schema)
- 🗂️ Main requirement: `app/models/` directory structure

---

## 🎯 Definition of Done

- [ ] Code merged to `feature/DB-001-flask-setup` branch
- [ ] All acceptance criteria verified
- [ ] Unit tests for models (50%+ coverage)
- [ ] CodeRabbit review passed (zero CRITICAL, <5 HIGH)
- [ ] Documentation completed
- [ ] Database file created and validated
- [ ] Rollback plan tested (can restore from previous state)
- [ ] Story checklist completed and passed to QA

---

## 📊 Story Points & Effort

**Story Points:** 8  
**Estimated Effort:** 16-20 hours  
**Complexity:** Medium  
**Risk Level:** Low (Flask + SQLAlchemy are well-established)

**Breakdown:**
- Flask scaffolding: 4 hours
- SQLAlchemy models: 6 hours
- Alembic setup + migrations: 4 hours
- Testing + documentation: 4 hours

---

## 🛠️ Technical Details

### Models to Create

```python
# app/models/user.py
class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    bets = db.relationship('Bet', back_populates='user')
    
    def __repr__(self):
        return f'<User {self.username}>'

# app/models/bet.py
class Bet(db.Model):
    __tablename__ = 'bets'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    sport = db.Column(db.String(50), nullable=False)
    bookmakers = db.Column(db.String)  # JSON array as string
    potential_profit = db.Column(db.Float, nullable=False)
    roi = db.Column(db.Float)
    status = db.Column(db.String(20), default='pending')
    created_by_model = db.Column(db.String(100))
    created_by_agent = db.Column(db.String(50))
    notes = db.Column(db.String)
    
    # Relationships
    user = db.relationship('User', back_populates='bets')
    
    __table_args__ = (
        db.Index('idx_bets_user_timestamp', 'user_id', 'timestamp'),
        db.Index('idx_bets_status', 'status'),
    )
```

### Project Structure

```
app/
├── __init__.py          # App factory
├── config.py            # Configuration classes
├── models/
│   ├── __init__.py
│   ├── user.py
│   ├── bet.py
│   ├── statistics.py
│   ├── model_metric.py
│   └── audit_log.py
├── routes/
│   ├── __init__.py
│   └── health.py        # Simple /health endpoint
└── templates/           # For later

migrations/
├── env.py
├── script.py.mako
└── versions/

tests/
├── test_models.py
├── test_database.py
└── fixtures.py

requirements.txt
wsgi.py
.flaskenv
surebetlab.db
```

---

## 🔍 CodeRabbit Integration

**Review Focus:**
- Code patterns and best practices (SQLAlchemy idioms)
- Type safety (use type hints everywhere)
- Security (no hardcoded passwords, SQL injection prevention)
- Database connection management
- Error handling patterns

**Configuration:**
```yaml
coderabbit:
  focus_areas:
    - "SQLAlchemy model definitions"
    - "Database connection pooling"
    - "Error handling and logging"
    - "Configuration management"
  severity_filter: [CRITICAL, HIGH]
  auto_fix: true (iteration < 2)
```

---

## 📝 File List

### Files to Create
- [ ] `app/__init__.py` - Flask app factory
- [ ] `app/config.py` - Configuration classes
- [ ] `app/models/__init__.py` - Model exports
- [ ] `app/models/user.py` - User model
- [ ] `app/models/bet.py` - Bet model
- [ ] `app/models/statistics.py` - Statistics model
- [ ] `app/models/model_metric.py` - Model metrics model
- [ ] `app/models/audit_log.py` - Audit log model
- [ ] `app/routes/__init__.py` - Routes blueprint
- [ ] `app/routes/health.py` - Health check endpoint
- [ ] `migrations/env.py` - Alembic environment
- [ ] `migrations/script.py.mako` - Migration template
- [ ] `tests/test_models.py` - Model unit tests
- [ ] `tests/test_database.py` - Database integration tests
- [ ] `tests/fixtures.py` - Test fixtures
- [ ] `.flaskenv` - Flask environment variables
- [ ] `wsgi.py` - WSGI entry point
- [ ] `docs/DATABASE_SCHEMA.md` - Schema documentation
- [ ] `docs/FLASK_SETUP.md` - Setup guide
- [ ] Updated `requirements.txt` with Flask, SQLAlchemy, Alembic

### Files to Modify
- [ ] `README.md` - Add Flask setup instructions
- [ ] `.gitignore` - Add `*.db`, `migrations/`, `__pycache__/`
- [ ] `.env.example` - Add database config examples

### Files NOT to Modify
- ❌ `main.py` (keep existing CLI for now)
- ❌ `AGENTS.md` (framework file)
- ❌ `.aios-core/` (framework files)

---

## 🧪 Test Strategy

### Unit Tests
```python
# test_models.py
def test_user_model_creation():
    user = User(username="test", email="test@example.com")
    db.session.add(user)
    db.session.commit()
    assert user.id is not None

def test_bet_model_with_user():
    user = User(username="test")
    bet = Bet(user=user, sport="football", potential_profit=100.0)
    db.session.add_all([user, bet])
    db.session.commit()
    assert bet.user.username == "test"
```

### Integration Tests
```python
def test_database_schema():
    # Verify all tables exist
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    assert 'users' in tables
    assert 'bets' in tables
    
    # Verify indices
    indices = inspector.get_indexes('bets')
    assert any(idx['name'] == 'idx_bets_user_timestamp' for idx in indices)
```

---

## ⚠️ Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|-----------|
| SQLAlchemy version conflict | Low | Medium | Pin versions in requirements.txt |
| Database file permissions | Low | Low | Create db in writable directory |
| Circular imports in models | Medium | Medium | Use __all__ exports, avoid direct imports |
| Migration conflicts | Low | Medium | Start fresh, test rollback early |

---

## 🚀 Success Metrics

- ✅ Flask server starts in < 2 seconds
- ✅ All 5 tables created with correct schema
- ✅ Sample queries work (insert, select, update)
- ✅ 70%+ unit test coverage
- ✅ Zero CodeRabbit CRITICAL issues
- ✅ Documentation complete and accurate
- ✅ Ready to hand off to DB-002 (migration script)

---

## 📚 References & Resources

- Flask SQLAlchemy: https://flask-sqlalchemy.palletsprojects.com
- Alembic Migrations: https://alembic.sqlalchemy.org
- SQLAlchemy ORM: https://docs.sqlalchemy.org
- SQLite Documentation: https://www.sqlite.org/docs.html

---

## 🔄 Change Log

| Date | Status | Notes |
|------|--------|-------|
| 2026-02-17 | Draft | Story created |
| | Ready | Waiting for PO validation |
| | In Progress | (After PO approves) |

---

**Story Owner:** @dev (implementation), @architect (review)  
**Story Validator:** @po (acceptance criteria)  
**QA Gate:** @qa (tests, coverage, CodeRabbit)  
**Status:** 🔴 Draft (Awaiting PO Validation)
