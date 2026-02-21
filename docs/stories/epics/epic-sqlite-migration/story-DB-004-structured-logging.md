# 🌊 Story DB-004: Structured Logging Integration

**Story ID:** DB-004  
**Epic:** EPIC-SQLITE-001  
**Wave:** 1 (Foundation Setup) - Can run in parallel with DB-001  
**Sprint:** Sprint 1  
**Status:** Draft  
**Story Points:** 5  
**Complexity:** Low  
**Priority:** P2 (Quality Foundation)

---

## 📝 Story Title

Implement Structured Logging with structlog + JSON Output

---

## 📖 Description

As a **system architect**, I want to **implement structured logging** using `structlog` library with **JSON output format**, so that **all system events are captured in a machine-readable, queryable format** for debugging, monitoring, and compliance.

### Why This Matters
- Current system uses `print()` statements - impossible to analyze
- Logs need timestamps, log levels, context (user_id, story_id, etc.)
- JSON format enables integration with ELK stack, Better Stack, DataDog
- Structured logs enable filtering by severity, source, context
- Required for production observability and compliance

---

## ✅ Acceptance Criteria

### Criterion 1: structlog Configuration
**Given** the Flask application  
**When** I import and configure structlog  
**Then** all logging goes through structlog with consistent formatting

- [ ] `app/utils/logging.py` created with structlog configuration
- [ ] Processors configured: timestamp, log_level, exception, JSON formatter
- [ ] Logger instance exportable as `from app.utils.logging import logger`
- [ ] Configuration loaded from `app/config.py` (log level per environment)
- [ ] No conflict with Python's standard `logging` module

### Criterion 2: JSON Output Format
**Given** a logged event  
**When** I check the log output  
**Then** each event is valid JSON with required fields

**JSON structure:**
```json
{
  "timestamp": "2026-02-17T10:30:45.123456Z",
  "level": "INFO",
  "event": "database_connection_opened",
  "logger": "app.services.database",
  "context": {
    "user_id": 123,
    "db_name": "surebetlab",
    "connection_time_ms": 150
  },
  "exception": null
}
```

- [ ] All logged events are newline-delimited JSON (NDJSON)
- [ ] Required fields: timestamp, level, event, logger
- [ ] Optional fields: context, exception, request_id, user_id, etc.
- [ ] Timestamps in ISO 8601 format with millisecond precision
- [ ] Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL

### Criterion 3: Context Variables
**Given** processing a request or story  
**When** I log events within that context  
**Then** context variables are automatically included in all logs

- [ ] `structlog.contextvars.clear_contextvars()` clears context
- [ ] `structlog.contextvars.bind_contextvars()` sets context
- [ ] Context examples: `user_id`, `story_id`, `epic_id`, `request_id`, `agent_name`
- [ ] Context persists across async calls
- [ ] Context can be cleared at request/story boundary

### Criterion 4: Integration with Flask
**Given** the Flask application  
**When** requests are processed  
**Then** Flask automatically logs with request context

- [ ] Before-request hook binds `request_id`, `path`, `method` to context
- [ ] After-request hook logs response with status code, duration
- [ ] Exception handler logs uncaught exceptions with full traceback
- [ ] No extra code needed in route handlers (automatic)

### Criterion 5: Database Operation Logging
**Given** database operations  
**When** they execute  
**Then** they are logged with timing and result

- [ ] Database connection: hostname, pool size, timeout
- [ ] Queries: SQL (masked), execution time, row count
- [ ] Errors: exception type, SQL, parameters (masked)
- [ ] Example event: `database_query_executed` with context

### Criterion 6: Log Output Destinations
**Given** different environments  
**When** the application runs  
**Then** logs go to appropriate destinations

**Destinations:**
- [ ] Development: `stdout` (console) + `logs/app.log` (file)
- [ ] Production: `stdout` only (container logs)
- [ ] Test: Memory buffer (for assertions in tests)

- [ ] Log files rotate daily (midnight UTC)
- [ ] Retention: 30 days of logs
- [ ] Disk space check (alert if < 1GB free)

### Criterion 7: Performance Impact
**Given** high-volume logging  
**When** the system is running  
**Then** logging overhead is minimal

- [ ] Async log writing (don't block on I/O)
- [ ] JSON encoding happens in background thread
- [ ] Measured overhead: < 5% of request time
- [ ] No memory leaks from context variables

### Criterion 8: Documentation & Examples
**Given** developers using the logging system  
**When** they read documentation  
**Then** they understand how to use it

- [ ] `docs/LOGGING.md` created with examples
- [ ] Examples: logging events, adding context, filtering logs
- [ ] Integration examples: Flask routes, database operations, CLI commands
- [ ] `requirements.txt` comment explaining structlog configuration

---

## 📋 Scope Definition

### IN Scope ✅
- structlog installation and configuration
- JSON formatter setup
- Flask integration (before/after request hooks)
- Context variable management (user_id, story_id, etc.)
- Database operation logging (queries, errors)
- Log output to stdout + file (with rotation)
- Development vs production configuration
- Documentation and examples

### OUT of Scope ❌
- ELK/DataDog/Better Stack integration (happens later)
- Log analysis dashboards
- Alerting on log patterns
- Performance tuning (optimization happens in perf sprint)
- Custom processors for specific domains

---

## 🔗 Story Dependencies

### Must Complete Before This Story
- ⚠️ Parallel with DB-001 (can start mid-way through DB-001)
- After DB-001 Flask scaffold: need `app` instance created

### Blocks These Stories
- ✅ All subsequent stories (logging is now available everywhere)

### Related Artifacts
- 📄 ARCHITECTURE.md (Section: Logging & Observability)
- 📄 CODE_REVIEW.md (Recommendation 2.6)
- 🗂️ Flask configuration in `app/config.py`

---

## 🎯 Definition of Done

- [ ] Code merged to `feature/DB-004-structured-logging` branch
- [ ] All acceptance criteria verified
- [ ] Logging tested in unit tests
- [ ] CodeRabbit review passed (zero CRITICAL, <5 HIGH)
- [ ] Documentation completed
- [ ] Example logs generated and reviewed
- [ ] Log output validated as valid JSON
- [ ] Story checklist completed and passed to QA

---

## 📊 Story Points & Effort

**Story Points:** 5  
**Estimated Effort:** 8-12 hours  
**Complexity:** Low  
**Risk Level:** Very Low (structlog is mature library)

**Breakdown:**
- structlog configuration: 2 hours
- Flask integration: 3 hours
- Database logging: 2 hours
- Documentation & testing: 3 hours

---

## 🛠️ Technical Details

### Configuration

```python
# app/config.py - ADD
import structlog
import logging

class Config:
    # Logging
    LOG_LEVEL = "INFO"
    LOG_FILE = "logs/app.log"
    LOG_FILE_MAX_BYTES = 10485760  # 10MB
    LOG_FILE_BACKUP_COUNT = 10
    
    # structlog
    STRUCTLOG_PROCESSORS = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]

class DevelopmentConfig(Config):
    LOG_LEVEL = "DEBUG"
    STRUCTLOG_PROCESSORS = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer()  # Pretty output for dev
    ]
```

### Implementation

```python
# app/utils/logging.py - CREATE
import structlog
import logging
from app.config import Config

def configure_structlog(app):
    """Configure structlog for the Flask application"""
    
    structlog.configure(
        processors=Config.STRUCTLOG_PROCESSORS,
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Also configure standard logging to route through structlog
    logging.basicConfig(
        format="%(message)s",
        level=Config.LOG_LEVEL,
        handlers=[
            logging.FileHandler(Config.LOG_FILE),
            logging.StreamHandler()
        ]
    )
    
    # Get logger instance
    return structlog.get_logger()

# app/__init__.py - UPDATE
from app.utils.logging import configure_structlog

def create_app():
    app = Flask(__name__)
    
    # Configure logging first
    logger = configure_structlog(app)
    app.logger = logger
    
    # ... rest of app setup
    
    # Add request logging
    @app.before_request
    def before_request():
        from flask import request
        from uuid import uuid4
        import structlog
        
        request_id = request.headers.get('X-Request-ID', str(uuid4()))
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.path
        )
        app.logger.info('request_started')
    
    @app.after_request
    def after_request(response):
        import structlog
        app.logger.info('request_finished', status_code=response.status_code)
        structlog.contextvars.clear_contextvars()
        return response
    
    return app
```

### Database Logging

```python
# app/services/database.py - CREATE
import structlog
from sqlalchemy import event
from sqlalchemy.pool import Pool

logger = structlog.get_logger()

def configure_database_logging(engine):
    """Add logging to SQLAlchemy engine events"""
    
    @event.listens_for(Pool, "connect")
    def receive_connect(dbapi_conn, connection_record):
        logger.info('database_connection_opened', 
                   pool_size=engine.pool.size())
    
    @event.listens_for(Pool, "close")
    def receive_close(dbapi_conn, connection_record):
        logger.info('database_connection_closed')
    
    # Log slow queries
    @event.listens_for(Engine, "before_cursor_execute")
    def receive_before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        conn.info.setdefault('query_start_time', []).append(time.time())
        logger.debug('database_query_start', sql=statement[:100])
    
    @event.listens_for(Engine, "after_cursor_execute")
    def receive_after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        total_time = time.time() - conn.info['query_start_time'].pop(-1)
        logger.info('database_query_executed',
                   duration_ms=round(total_time * 1000),
                   rows_affected=cursor.rowcount)
```

### Project Structure

```
app/
├── utils/
│   ├── __init__.py
│   └── logging.py         # NEW: structlog configuration

logs/
├── app.log               # NEW: application logs (JSON lines)
└── .gitkeep

docs/
└── LOGGING.md            # NEW: logging guide and examples

tests/
└── test_logging.py       # NEW: logging integration tests
```

---

## 🔍 CodeRabbit Integration

**Review Focus:**
- Structured logging best practices
- Performance impact of logging
- JSON validity and format consistency
- Exception handling in logging
- Context variable safety

**Configuration:**
```yaml
coderabbit:
  focus_areas:
    - "Structlog configuration"
    - "JSON formatter correctness"
    - "Context variable management"
    - "Exception logging with tracebacks"
  severity_filter: [CRITICAL, HIGH]
```

---

## 📝 File List

### Files to Create
- [ ] `app/utils/__init__.py` - Utils package
- [ ] `app/utils/logging.py` - Structlog configuration
- [ ] `tests/test_logging.py` - Logging tests
- [ ] `docs/LOGGING.md` - Logging documentation
- [ ] `logs/` directory with `.gitkeep`

### Files to Modify
- [ ] `app/__init__.py` - Add logging configuration and Flask hooks
- [ ] `app/config.py` - Add logging config parameters
- [ ] `requirements.txt` - Add `structlog`, `python-json-logger`
- [ ] `.gitignore` - Add `logs/*.log` pattern

### Files NOT to Modify
- ❌ Other feature stories
- ❌ Framework files (`.aios-core/`)

---

## 🧪 Test Strategy

### Unit Tests
```python
# test_logging.py
def test_logger_initialization():
    logger = structlog.get_logger()
    assert logger is not None

def test_json_output_validity():
    log_record = logger.info('test_event', user_id=123)
    # Parse JSON and verify structure
    assert json.loads(log_record)['event'] == 'test_event'

def test_context_variables():
    structlog.contextvars.bind_contextvars(user_id=123, story_id='ABC')
    logger.info('test_with_context')
    # Verify context in output

def test_exception_logging():
    try:
        raise ValueError("test error")
    except ValueError:
        logger.exception('error_caught')
    # Verify traceback in log
```

### Integration Tests
```python
def test_flask_request_logging(client):
    response = client.get('/health')
    # Verify request_started and request_finished events logged
```

---

## ⚠️ Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|-----------|
| Performance impact from logging | Low | Low | Use async file writing, measure overhead |
| JSON parsing errors in logs | Low | Medium | Validate JSON in tests |
| Context variable bugs | Medium | Medium | Extensive testing, clear documentation |
| Log file disk space | Low | Low | Implement rotation, monitor space |

---

## 🚀 Success Metrics

- ✅ All logs are valid JSON
- ✅ Timestamps accurate and consistent
- ✅ Request context automatically included
- ✅ Database operations logged with timing
- ✅ Logging overhead < 5% of request time
- ✅ Documentation clear and complete
- ✅ Tests passing (80%+ coverage)
- ✅ Ready for integration with monitoring tools

---

## 📚 References & Resources

- structlog: https://www.structlog.org
- Python logging: https://docs.python.org/3/library/logging.html
- JSON logging best practices: https://www.elastic.co/guide/en/ecs/current/index.html
- Context variables: https://docs.python.org/3/library/contextvars.html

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
**QA Gate:** @qa (tests, JSON validity, performance)  
**Status:** 🔴 Draft (Awaiting PO Validation)
