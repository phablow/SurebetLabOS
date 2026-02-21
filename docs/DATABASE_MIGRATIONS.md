# Database Migration Guide

## Overview

This project uses **Alembic** for database schema management. Alembic is a database migration toolkit for SQLAlchemy that enables:

- **Automated migrations** generated from SQLAlchemy models
- **Reversible migrations** (upgrade and downgrade)
- **Version tracking** of database schema changes
- **Zero-downtime deployments** with careful migration planning

## Initial Setup

### 1. Database Initialization

To create the database with all tables, indices, and constraints:

```bash
# Initialize database with latest migrations
alembic upgrade head

# Or using Flask CLI
flask db upgrade
```

This will:
- Create 5 tables: `users`, `bets`, `statistics`, `model_metrics`, `audit_logs`
- Create all indices for query optimization
- Set up foreign key relationships
- Create `alembic_version` table for tracking

### 2. Verification

Verify successful setup:

```bash
# Check database schema
python app/database/schema_validator.py surebetlab.db

# Or manually inspect with SQLite
sqlite3 surebetlab.db ".schema"
```

## Common Operations

### Creating a Migration

After modifying SQLAlchemy models, create a new migration:

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "add user preferences table"

# Review generated migration file in migrations/versions/
# Edit if needed for data migrations

# Apply migration
alembic upgrade head
```

### Downgrading Database

To rollback to a previous state:

```bash
# Downgrade one migration
alembic downgrade -1

# Downgrade to specific migration
alembic downgrade <revision_id>

# Remove all migrations
alembic downgrade base
```

### Checking Migration Status

```bash
# Current database version
alembic current

# Revision history
alembic history

# Revision info
alembic show <revision_id>
```

## Database Schema

### Tables

#### users
- Primary key: `id`
- Unique constraints: `username`, `email`
- Indices: `ix_users_username`, `ix_users_email`
- Columns:
  - `id` (INTEGER, PK)
  - `username` (VARCHAR 80, UNIQUE)
  - `email` (VARCHAR 120, UNIQUE)
  - `password_hash` (VARCHAR 255)
  - `is_active` (BOOLEAN)
  - `created_at` (DATETIME)
  - `updated_at` (DATETIME)

#### bets
- Foreign key: `user_id` → `users(id)`
- Indices: `idx_bets_user_timestamp`, `idx_bets_status`
- JSON column: `bookmakers` (array of bookmaker data)
- Columns:
  - `id` (INTEGER, PK)
  - `user_id` (INTEGER, FK)
  - `timestamp` (DATETIME)
  - `sport` (VARCHAR 50)
  - `bookmakers` (JSON)
  - `potential_profit` (FLOAT)
  - `roi` (FLOAT)
  - `status` (VARCHAR 20: pending, won, lost, void, misprice)
  - `notes` (TEXT)
  - `model_id` (VARCHAR 100)
  - `confidence_score` (FLOAT)
  - `created_at` (DATETIME)
  - `updated_at` (DATETIME)

#### statistics
- Foreign key: `user_id` → `users(id)`
- UNIQUE constraint on `user_id` (one per user)
- Columns:
  - `id` (INTEGER, PK)
  - `user_id` (INTEGER, FK, UNIQUE)
  - Performance metrics: `total_bets`, `won_bets`, `lost_bets`, `void_bets`
  - Financial: `total_profit`, `roi`, `win_rate`, `average_odds`, `total_stake`
  - Streaks: `current_streak`, `longest_winning_streak`, `longest_losing_streak`
  - Risk: `max_consecutive_losses`
  - Timestamps: `created_at`, `updated_at`

#### model_metrics
- Foreign key: `user_id` → `users(id)`
- Index: `idx_model_metrics_user_timestamp`
- ML model tracking columns:
  - `model_id` (VARCHAR 100)
  - `model_version` (VARCHAR 20)
  - Metrics: `accuracy`, `precision`, `recall`, `f1_score`, `auc_roc` (0.0-1.0)
  - Performance: `predictions_made`, `correct_predictions`
  - `timestamp` (DATETIME)

#### audit_logs
- Foreign key: `user_id` → `users(id)`
- Index: `idx_audit_user_timestamp`
- Audit trail columns:
  - `action` (VARCHAR 50: create_bet, update_bet, delete_bet, etc.)
  - `resource_type` (VARCHAR 50: bet, user, statistics, etc.)
  - `resource_id` (INTEGER)
  - `old_value` (JSON)
  - `new_value` (JSON)
  - `ip_address` (VARCHAR 45)
  - `user_agent` (TEXT)
  - `timestamp` (DATETIME)

## Migration Files

Location: `migrations/versions/`

Each migration file contains:
- Forward (`upgrade()`) - Creates/modifies schema
- Backward (`downgrade()`) - Reverts schema

Example structure:
```python
def upgrade():
    # DDL operations (CREATE TABLE, ADD COLUMN, etc.)
    op.create_table(...)

def downgrade():
    # Reverse DDL operations
    op.drop_table(...)
```

## Best Practices

### 1. Small, Atomic Migrations
- One logical change per migration
- Easier to review and debug
- Better for concurrent development

### 2. Always Test Downgrades
```bash
# Test roundtrip
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

### 3. Data Migrations
For data migrations, edit the generated file:
```python
def upgrade():
    # Schema changes
    op.add_column('users', sa.Column('new_field', sa.String(100)))
    
    # Data migration
    connection = op.get_bind()
    connection.execute("UPDATE users SET new_field = 'default'")

def downgrade():
    op.drop_column('users', 'new_field')
```

### 4. Use Unique Constraint on Foreign Keys Carefully
For one-to-one relationships (like `user_id` in `statistics`), SQLAlchemy generates UNIQUE constraints automatically.

### 5. Alembic Configuration
- `alembic.ini` - Main config file
- `migrations/env.py` - Migration environment setup
- Ensure `sqlalchemy.url` points to correct database

## Troubleshooting

### Migration Failed
```bash
# Check current version
alembic current

# View migration history
alembic history -v

# Downgrade and retry
alembic downgrade -1
# Fix the migration file
alembic upgrade head
```

### Duplicate Constraints
If you see duplicate index errors:
1. Check `migrations/env.py` is configured correctly
2. Verify models don't have duplicate indices
3. Drop bad constraints manually if needed:
   ```sql
   DROP INDEX IF EXISTS bad_index_name;
   ```

### Database Lock Errors (SQLite)
SQLite has limited concurrent write support:
- Ensure only one process is running migrations
- Use connection pooling carefully
- Consider PostgreSQL for production

## CLI Integration

With Flask integration, you can use:

```bash
# Initialize database
flask db init

# Create migration
flask db migrate -m "description"

# Apply migration
flask db upgrade

# Downgrade
flask db downgrade

# Check current version
flask db current

# View history
flask db history
```

## Production Considerations

### Before Production Deployment

1. **Test migrations completely**
   - Test on copy of production database
   - Measure upgrade/downgrade time
   - Verify rollback works

2. **Backup database**
   ```bash
   cp surebetlab.db surebetlab.db.backup
   ```

3. **Run migrations**
   ```bash
   alembic upgrade head
   ```

4. **Verify schema**
   ```bash
   python app/database/schema_validator.py surebetlab.db
   ```

### Zero-Downtime Migrations

For critical deployments:

1. **Add new column with default** (doesn't require exclusive lock)
   ```python
   op.add_column('table', sa.Column('new', sa.String(100), server_default=''))
   ```

2. **Avoid ALTER COLUMN on large tables**

3. **Index creation can be slow** - consider scheduling during off-hours

4. **Use two-phase deployments**:
   - Deploy code that works with both old and new schema
   - Run migration
   - Deploy code that requires new schema

## References

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)
- [Flask-SQLAlchemy](https://flask-sqlalchemy.palletsprojects.com/)
