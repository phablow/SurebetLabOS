# Database Schema Reference

Complete documentation of the SurebetLab database schema, including all tables, columns, relationships, and constraints.

## Overview

The database consists of 5 normalized tables designed for efficient betting data tracking, performance analytics, and audit logging.

- **Users:** Account management and authentication
- **Bets:** Betting opportunities and outcomes
- **Statistics:** Aggregated performance metrics
- **Model Metrics:** ML model performance tracking
- **Audit Logs:** Activity trail and compliance

---

## Tables

### 1. users

**Purpose:** User account management with authentication

**Primary Key:** `id` (auto-increment)

| Column | Type | Constraints | Default | Notes |
|--------|------|-----------|---------|-------|
| `id` | INTEGER | PRIMARY KEY | auto | Unique user identifier |
| `username` | VARCHAR(100) | NOT NULL, UNIQUE | — | 3-80 chars, alphanumeric + `-_` |
| `email` | VARCHAR(100) | NOT NULL, UNIQUE | — | RFC regex validated |
| `password_hash` | VARCHAR(255) | NOT NULL | — | werkzeug bcrypt hash |
| `is_active` | BOOLEAN | DEFAULT TRUE | TRUE | Account status |
| `created_at` | DATETIME | NOT NULL | CURRENT_TIMESTAMP | Account creation time |
| `updated_at` | DATETIME | | NULL | Last update time |

**Indices:**
- PRIMARY KEY on `id`

**Relationships:**
- 1-to-many with `bets` (FK user_id, cascade delete)
- 1-to-one with `statistics` (FK user_id, cascade delete)
- 1-to-many with `model_metrics` (FK user_id, cascade delete)
- 1-to-many with `audit_logs` (FK user_id, cascade delete)

**Constraints:**
- UNIQUE(username) — Each user must have unique login name
- UNIQUE(email) — Each user must have unique email
- NOT NULL(password_hash) — Password required
- NOT NULL(is_active) — Status field required

**Usage Examples:**
```python
user = User(username="traderjohn", email="john@example.com", password="secret123")
user.set_password("newsecret123")  # Update password
user.check_password("newsecret123")  # Verify password (True)
user.activate()  # user.is_active = True
user.deactivate()  # user.is_active = False
```

---

### 2. bets

**Purpose:** Track betting opportunities with multi-bookmaker support and outcome tracking

**Primary Key:** `id` (auto-increment)

| Column | Type | Constraints | Default | Notes |
|--------|------|-----------|---------|-------|
| `id` | INTEGER | PRIMARY KEY | auto | Unique bet identifier |
| `user_id` | INTEGER | NOT NULL, FK | — | References users.id |
| `timestamp` | DATETIME | NOT NULL | CURRENT_TIMESTAMP | When bet was placed |
| `sport` | VARCHAR(50) | NOT NULL | — | Sport type (e.g., 'football', 'basketball') |
| `bookmakers` | TEXT | NOT NULL | — | JSON array of bookmakers |
| `potential_profit` | FLOAT | NOT NULL | — | Expected profit amount |
| `roi` | FLOAT | | NULL | Return on investment (%) |
| `status` | VARCHAR(20) | DEFAULT 'pending' | 'pending' | Status code: pending, won, lost, void, misprice |
| `model_id` | VARCHAR(100) | | NULL | ML model that generated this bet |
| `confidence_score` | FLOAT | | NULL | Model confidence (0.0-1.0) |
| `created_at` | DATETIME | NOT NULL | CURRENT_TIMESTAMP | Record creation |
| `updated_at` | DATETIME | | NULL | Last status update |

**Indices:**
- PRIMARY KEY on `id`
- `idx_bets_user_timestamp` on (user_id, timestamp DESC) — Query by user + time range
- `idx_bets_status` on (status) — Query by outcome
- `idx_bets_roi` on (roi) — Filter by ROI
- `idx_bets_sport` on (sport) — Filter by sport
- `idx_bets_created_by_model` on (model_id) — Track model performance

**Foreign Keys:**
- `user_id` → `users.id` ON DELETE CASCADE

**Constraints:**
- NOT NULL(user_id) — Bet must belong to user
- NOT NULL(sport) — Sport required
- NOT NULL(bookmakers) — At least one bookmaker required
- NOT NULL(potential_profit) — Profit must be specified
- NOT NULL(timestamp) — Timestamp required
- CHECK(confidence_score >= 0.0 AND confidence_score <= 1.0) — Score between 0-1

**Bookmakers JSON Format:**
```json
[
  {
    "name": "bet365",
    "odds": 2.5,
    "stake": 100.00,
    "payout": 250.00
  },
  {
    "name": "betfair",
    "odds": 2.45,
    "stake": 50.00,
    "payout": 122.50
  }
]
```

**Valid Status Values:**
- `pending` — Bet placed, awaiting outcome
- `won` — Bet won, profit realized
- `lost` — Bet lost, stake lost
- `void` — Bet void/cancelled, stake returned
- `misprice` — Bookmaker error, bet cancelled

**Usage Examples:**
```python
bet = Bet(
    user_id=1,
    sport="football",
    bookmakers=[{"name": "bet365", "odds": 2.5}],
    potential_profit=150.00,
    roi=50.0,
    confidence_score=0.85
)

# Status transitions
bet.mark_as_won()  # status = 'won'
bet.mark_as_lost()  # status = 'lost'
bet.mark_as_void()  # status = 'void'
bet.mark_as_misprice()  # status = 'misprice'

# Queries
won_bets = Bet.query.filter_by(status='won').all()
football_bets = Bet.query.filter_by(sport='football').all()
recent_bets = Bet.query.order_by(Bet.timestamp.desc()).limit(10).all()
```

---

### 3. statistics

**Purpose:** Aggregate user performance metrics with automatic recalculation

**Primary Key:** `id` (auto-increment)

| Column | Type | Constraints | Default | Notes |
|--------|------|-----------|---------|-------|
| `id` | INTEGER | PRIMARY KEY | auto | Unique statistics record |
| `user_id` | INTEGER | NOT NULL, UNIQUE, FK | — | References users.id (one per user) |
| `total_bets` | INTEGER | DEFAULT 0 | 0 | Total number of bets placed |
| `won_bets` | INTEGER | DEFAULT 0 | 0 | Number of winning bets |
| `lost_bets` | INTEGER | DEFAULT 0 | 0 | Number of losing bets |
| `void_bets` | INTEGER | DEFAULT 0 | 0 | Number of void bets |
| `total_profit` | FLOAT | DEFAULT 0.0 | 0.0 | Total profit/loss (currency units) |
| `win_rate` | FLOAT | DEFAULT 0.0 | 0.0 | Winning percentage (0-100) |
| `roi` | FLOAT | DEFAULT 0.0 | 0.0 | Return on investment (%) |
| `consecutive_wins` | INTEGER | DEFAULT 0 | 0 | Current win streak |
| `consecutive_losses` | INTEGER | DEFAULT 0 | 0 | Current loss streak |
| `longest_win_streak` | INTEGER | DEFAULT 0 | 0 | Best win streak ever |
| `longest_loss_streak` | INTEGER | DEFAULT 0 | 0 | Worst loss streak |
| `avg_odds_won` | FLOAT | | NULL | Average odds on winning bets |
| `avg_odds_lost` | FLOAT | | NULL | Average odds on losing bets |
| `risky_bets` | INTEGER | DEFAULT 0 | 0 | Bets with <60% confidence |
| `breakeven_point` | FLOAT | | NULL | Odds needed to break even |
| `created_at` | DATETIME | NOT NULL | CURRENT_TIMESTAMP | Record creation |
| `updated_at` | DATETIME | | NULL | Last recalculation |

**Indices:**
- PRIMARY KEY on `id`
- UNIQUE on `user_id` — One statistics record per user

**Foreign Keys:**
- `user_id` → `users.id` ON DELETE CASCADE

**Constraints:**
- NOT NULL(user_id) — Must be associated with user
- UNIQUE(user_id) — One record per user
- CHECK(total_bets >= 0) — Non-negative
- CHECK(win_rate >= 0 AND win_rate <= 100) — Between 0-100%
- CHECK(roi IS NULL OR roi >= -100) — ROI >= -100% (total loss)

**Automatic Calculations:**

When `add_bet_result(stake, odds, outcome)` is called:
- `total_bets` increments by 1
- If outcome == "won":
  - `won_bets` increments by 1
  - `total_profit` += stake * (odds - 1)
  - Streak counters reset and recalculate
- If outcome == "lost":
  - `lost_bets` increments by 1
  - `total_profit` -= stake
  - Streak counters update
- `win_rate` = (won_bets / total_bets) * 100
- `roi` = (total_profit / total_stake) * 100
- `consecutive_wins` and `consecutive_losses` updated based on recent results
- `longest_win_streak` and `longest_loss_streak` updated if beaten

**Usage Examples:**
```python
stats = user.statistics or Statistics(user_id=user.id)

# Record bet result
stats.add_bet_result(stake=100.0, odds=2.5, outcome="won")
# Automatically recalculates: win_rate, roi, streaks, profit

# Access metrics
print(f"Win Rate: {stats.win_rate}%")  # e.g., 65.5%
print(f"ROI: {stats.roi}%")  # e.g., 28.3%
print(f"Profit: ${stats.total_profit}")  # e.g., 850.00
print(f"Streak: {stats.consecutive_wins} wins")  # e.g., 5

# Reset for testing
stats.reset_all()  # All counters → 0
```

**Query Examples:**
```python
# Top performers
top_performers = Statistics.query.order_by(Statistics.roi.desc()).limit(10).all()

# Profitable users
profitable = Statistics.query.filter(Statistics.total_profit > 0).all()

# Consistent winners (high win rate)
consistent = Statistics.query.filter(Statistics.win_rate >= 60).all()
```

---

### 4. model_metrics

**Purpose:** Track performance of ML models generating predictions

**Primary Key:** `id` (auto-increment)

| Column | Type | Constraints | Default | Notes |
|--------|------|-----------|---------|-------|
| `id` | INTEGER | PRIMARY KEY | auto | Unique metric record |
| `user_id` | INTEGER | NOT NULL, FK | — | References users.id |
| `model_id` | VARCHAR(100) | NOT NULL | — | Model identifier (e.g., 'LabDirector') |
| `model_version` | VARCHAR(20) | NOT NULL | — | Semantic version (e.g., '1.2.3') |
| `accuracy` | FLOAT | | NULL | Overall accuracy (0.0-1.0) |
| `precision` | FLOAT | | NULL | Precision score (0.0-1.0) |
| `recall` | FLOAT | | NULL | Recall/sensitivity (0.0-1.0) |
| `f1_score` | FLOAT | | NULL | F1 harmonic mean (0.0-1.0) |
| `auc_roc` | FLOAT | | NULL | AUC-ROC score (0.0-1.0) |
| `predictions_made` | INTEGER | DEFAULT 0 | 0 | Total predictions |
| `correct_predictions` | INTEGER | DEFAULT 0 | 0 | Correct predictions |
| `timestamp` | DATETIME | NOT NULL | CURRENT_TIMESTAMP | Metric timestamp |
| `notes` | TEXT | | NULL | Additional notes |
| `created_at` | DATETIME | NOT NULL | CURRENT_TIMESTAMP | Record creation |
| `updated_at` | DATETIME | | NULL | Last update |

**Indices:**
- PRIMARY KEY on `id`
- `idx_model_metrics_user_timestamp` on (user_id, timestamp DESC) — Query by user+time

**Foreign Keys:**
- `user_id` → `users.id` ON DELETE CASCADE

**Constraints:**
- NOT NULL(user_id) — Must be associated with user
- NOT NULL(model_id) — Model identifier required
- NOT NULL(model_version) — Version required (semver format)
- CHECK(accuracy IS NULL OR (accuracy >= 0.0 AND accuracy <= 1.0))
- CHECK(precision IS NULL OR (precision >= 0.0 AND precision <= 1.0))
- CHECK(recall IS NULL OR (recall >= 0.0 AND recall <= 1.0))
- CHECK(f1_score IS NULL OR (f1_score >= 0.0 AND f1_score <= 1.0))
- CHECK(auc_roc IS NULL OR (auc_roc >= 0.0 AND auc_roc <= 1.0))

**Model ID Examples:**
- `LabDirector` — Main prediction engine
- `PatternHunter` — Pattern detection model
- `LabCarpenter` — Data process model

**Version Format:**
- Format: `X.Y.Z` (semantic versioning)
- Examples: `1.0.0`, `2.1.3`, `0.0.1`

**Usage Examples:**
```python
metric = ModelMetric(
    user_id=1,
    model_id="LabDirector",
    model_version="1.2.3",
    accuracy=0.87,
    precision=0.91,
    recall=0.84,
    f1_score=0.87,
    auc_roc=0.92,
    predictions_made=1000,
    correct_predictions=870,
    notes="Winter 2026 model performance"
)

# Track model evolution
models = ModelMetric.query.filter_by(model_id="LabDirector").order_by(
    ModelMetric.timestamp.desc()
).all()
```

---

### 5. audit_logs

**Purpose:** Compliance and debugging audit trail

**Primary Key:** `id` (auto-increment)

| Column | Type | Constraints | Default | Notes |
|--------|------|-----------|---------|-------|
| `id` | INTEGER | PRIMARY KEY | auto | Unique audit entry |
| `user_id` | INTEGER | NOT NULL, FK | — | References users.id |
| `action` | VARCHAR(50) | NOT NULL | — | Action code (see action types) |
| `resource_type` | VARCHAR(50) | NOT NULL | — | Affected resource type |
| `resource_id` | INTEGER | NOT NULL | — | ID of affected resource |
| `old_value` | TEXT | | NULL | Previous value (JSON) |
| `new_value` | TEXT | | NULL | New value (JSON) |
| `ip_address` | VARCHAR(45) | | NULL | IP address of requester (IPv4/IPv6) |
| `user_agent` | TEXT | | NULL | Browser/client information |
| `timestamp` | DATETIME | NOT NULL | CURRENT_TIMESTAMP | When action occurred |
| `created_at` | DATETIME | NOT NULL | CURRENT_TIMESTAMP | Record creation |

**Indices:**
- PRIMARY KEY on `id`
- `idx_audit_logs_user_timestamp` on (user_id, timestamp DESC) — Query by user+time

**Foreign Keys:**
- `user_id` → `users.id` ON DELETE CASCADE

**Constraints:**
- NOT NULL(user_id) — Action tied to user
- NOT NULL(action) — Action required
- NOT NULL(resource_type) — Resource type required
- NOT NULL(resource_id) — Resource ID required
- NOT NULL(timestamp) — Timestamp required

**Valid Action Types:**
- `create_bet` — New bet created
- `update_bet` — Bet updated
- `delete_bet` — Bet deleted
- `mark_bet_won` — Bet marked as won
- `mark_bet_lost` — Bet marked as lost
- `mark_bet_void` — Bet marked as void
- `mark_bet_misprice` — Bet marked as misprice
- `create_user` — New user account created
- `update_user` — User profile updated
- `delete_user` — User deleted
- `login` — User logged in
- `logout` — User logged out

**Data Format:**

Old/new values stored as JSON:
```json
{
  "status": "pending",
  "roi": null,
  "confidence_score": 0.85
}
```

**Usage Examples:**
```python
# Static factory method
AuditLog.log_action(
    user_id=1,
    action="mark_bet_won",
    resource_type="bet",
    resource_id=42,
    old_value={"status": "pending"},
    new_value={"status": "won"},
    ip_address="192.168.1.100",
    user_agent="Mozilla/5.0..."
)

# Query audit trail
recent_actions = AuditLog.query.filter_by(user_id=1).order_by(
    AuditLog.timestamp.desc()
).limit(50).all()

# Compliance report
create_actions = AuditLog.query.filter_by(action="create_user").all()
```

---

## Relationships Diagram

```
users (1) ──────┬───────── (many) bets
               │
               ├───────── (1) statistics
               │
               ├───────── (many) model_metrics
               │
               └───────── (many) audit_logs

Note: All relationships have ON DELETE CASCADE
```

## Constraints Summary

| Type | Table | Details |
|------|-------|---------|
| PRIMARY KEY | All | `id` field |
| UNIQUE | users | username, email |
| UNIQUE | statistics | user_id (1-1 relationship) |
| FOREIGN KEY | bets,statistics,model_metrics,audit_logs | user_id → users.id |
| NOT NULL | Various | Enforced on mandatory fields |
| CHECK | statistics, model_metrics | Metric ranges (0.0-1.0, 0-100, etc.) |
| DEFAULT | Most | CURRENT_TIMESTAMP for *_at fields |

## Cascade Delete Behavior

When a user is deleted:
1. All user's bets are deleted
2. User's statistics record is deleted
3. All model metrics for user are deleted
4. All audit logs for user are deleted

This ensures referential integrity and prevents orphaned records.

---

## Query Examples

### User Analysis
```sql
-- Total profit per user
SELECT u.username, SUM(s.total_profit) as total_profit
FROM users u
JOIN statistics s ON u.id = s.user_id
GROUP BY u.id
ORDER BY total_profit DESC;

-- Win rate by sport
SELECT sport, COUNT(*) as total, 
       SUM(CASE WHEN status='won' THEN 1 ELSE 0 END) as wins,
       (SUM(CASE WHEN status='won' THEN 1 ELSE 0 END) * 100.0 / COUNT(*)) as win_rate
FROM bets
WHERE user_id = ?
GROUP BY sport;
```

### Model Performance
```sql
-- Model accuracy over time
SELECT model_id, model_version, accuracy, 
       timestamp, user_id
FROM model_metrics
ORDER BY timestamp DESC
LIMIT 100;

-- Compare model versions
SELECT m1.model_version as v1, m1.accuracy as acc1,
       m2.model_version as v2, m2.accuracy as acc2,
       (m2.accuracy - m1.accuracy) as improvement
FROM model_metrics m1
JOIN model_metrics m2 ON m1.model_id = m2.model_id
WHERE m1.timestamp < m2.timestamp
ORDER BY m2.timestamp DESC;
```

### Audit Trail
```sql
-- Recent changes to specific bet
SELECT * FROM audit_logs
WHERE resource_type = 'bet' AND resource_id = ?
ORDER BY timestamp DESC;

-- All actions by user in last 7 days
SELECT * FROM audit_logs
WHERE user_id = ? AND timestamp > datetime('now', '-7 days')
ORDER BY timestamp DESC;
```

---

## Performance Considerations

### Index Usage
- Queries filtering by user + time range: Use `idx_*_user_timestamp`
- Queries on status/ROI: Use `idx_bets_status` / `idx_bets_roi`
- Large scans: Avoid without WHERE clause

### Column Types
- INTEGER: 4 bytes (sufficient for all counts)
- FLOAT: 8 bytes (precision for financial calculations)
- VARCHAR: Variable length (indexed where appropriate)
- TEXT: Unlimited (JSON columns, notes)
- DATETIME: 8 bytes (stored as ISO 8601 strings)

### Statistics Table
- Denormalized for query performance (calculated fields)
- Updated incrementally in `add_bet_result()`
- All calculations verified by tests

---

## Data Integrity

| Aspect | Enforcement |
|--------|------------|
| **Referential Integrity** | Foreign key constraints with cascade delete |
| **Type Safety** | SQLAlchemy ORM type enforcement |
| **Value Ranges** | CHECK constraints and validators |
| **Uniqueness** | UNIQUE constraints on username, email |
| **Audit Trail** | All changes logged in audit_logs |
| **Timestamps** | Automatic CURRENT_TIMESTAMP |

---

## Last Updated

**Date:** February 2026  
**Phase:** Foundation (DB-001)  
**Status:** Complete ✅  
**Tests:** 58/58 passing
