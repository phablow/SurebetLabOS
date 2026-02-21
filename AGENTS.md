# AGENTS.md - Synkra AIOS (Codex CLI)

Este arquivo define as instrucoes do projeto para o Codex CLI.

<!-- AIOS-MANAGED-START: core -->
## Core Rules

1. Siga a Constitution em `.aios-core/constitution.md`
2. Priorize `CLI First -> Observability Second -> UI Third`
3. Trabalhe por stories em `docs/stories/`
4. Nao invente requisitos fora dos artefatos existentes
<!-- AIOS-MANAGED-END: core -->

<!-- AIOS-MANAGED-START: quality -->
## Quality Gates

### Python/Flask
- Run all tests: `pytest tests/ -v` (expect 58/58 passing)
- Verify linting: `flake8 app/` (if configured)
- Type checking: `mypy app/` (if configured)
- Database validation: `python -c "from app.database import SchemaValidator; SchemaValidator('surebetlab.db').print_summary()"`

### Story Completion
- Update checklist and file list in story before marking complete
- Ensure all tests pass before pushing
- Verify database migrations apply cleanly: `alembic upgrade head`
- Run full test suite: `pytest tests/ -v`
<!-- AIOS-MANAGED-END: quality -->

<!-- AIOS-MANAGED-START: codebase -->
## Project Map

### Backend Structure
- **app/** — Flask application
  - `__init__.py` — App factory with multi-env config
  - `config.py` — Development/Testing/Production configs
  - `models/` — SQLAlchemy ORM models (5 tables)
    - `base.py` — Abstract BaseModel for all models
    - `validators.py` — Input validation framework (6 validators)
    - `user.py`, `bet.py`, `statistics.py`, `model_metric.py`, `audit_log.py`
  - `database/` — Database utilities
    - `schema_validator.py` — Schema validation and verification

### Migrations
- **migrations/** — Alembic database migrations
  - `env.py` — Alembic environment config
  - `versions/` — Migration files

### Testing & Docs
- **tests/** — 58 unit tests across 4 phases
- **docs/** — Project documentation
  - `DATABASE_MIGRATIONS.md` — Migration guide
  - `DATABASE_SCHEMA.md` — Complete schema reference
  - `FLASK_SETUP.md` — Development setup guide

- Root: `.aios-core/` `.codex/` (if using Codex CLI)
<!-- AIOS-MANAGED-END: codebase -->

<!-- AIOS-MANAGED-START: commands -->
## Common Commands

### Development
- `python -m flask --app app run` — Start Flask development server
- `python -m pytest tests/ -v` — Run all tests
- `alembic upgrade head` — Apply all database migrations
- `alembic revision --autogenerate -m "message"` — Create new migration

### Database
- `rm surebetlab.db && alembic upgrade head` — Reset database
- `python -c "from app.database import SchemaValidator; SchemaValidator('surebetlab.db').print_summary()"` — Validate schema
- `sqlite3 surebetlab.db ".schema"` — Show database schema

### Deprecated npm commands (legacy)
- `npm run sync:ide`
- `npm run sync:ide:check`
- `npm run sync:skills:codex`
- `npm run sync:skills:codex:global`
- `npm run validate:structure`
- `npm run validate:agents`
<!-- AIOS-MANAGED-END: commands -->

<!-- AIOS-MANAGED-START: database -->
## Database Setup

### Initialize
```bash
# Create and apply all migrations
alembic upgrade head

# Verify schema is correct
python -c "from app.database import SchemaValidator; \
SchemaValidator('surebetlab.db').print_summary()"
```

### Tables
1. **users** — User accounts with authentication
2. **bets** — Betting opportunities with 13 columns
3. **statistics** — Performance metrics (auto-calculated)
4. **model_metrics** — ML model tracking
5. **audit_logs** — Activity audit trail

### Key Features
- ✅ 6+ performance indices (composite, status, ROI, sport)
- ✅ Foreign key relationships with cascade delete
- ✅ JSON columns for flexible data (bookmakers, audit changes)
- ✅ Automatic timestamp tracking (created_at, updated_at)
- ✅ Validation constraints (UNIQUE, NOT NULL, CHECK)

### Test Coverage
- **Phase 1:** Flask factory and model instantiation (9 tests)
- **Phase 2:** Validators and model business logic (23 tests)
- **Phase 3:** Migration creation and reversibility (9 tests)
- **Phase 4:** Schema validation and constraints (17 tests)
- **Total:** 58/58 ✅ (100% passing)

### Development Workflow
See [FLASK_SETUP.md](docs/FLASK_SETUP.md) for complete setup guide.
See [DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) for schema reference.
<!-- AIOS-MANAGED-END: database -->

<!-- AIOS-MANAGED-START: shortcuts -->
## Agent Shortcuts

Preferencia de ativacao no Codex CLI:
1. Use `/skills` e selecione `aios-<agent-id>` vindo de `.codex/skills` (ex.: `aios-architect`)
2. Se preferir, use os atalhos abaixo (`@architect`, `/architect`, etc.)

Interprete os atalhos abaixo carregando o arquivo correspondente em `.aios-core/development/agents/` (fallback: `.codex/agents/`), renderize o greeting via `generate-greeting.js` e assuma a persona ate `*exit`:

- `@architect`, `/architect`, `/architect.md` -> `.aios-core/development/agents/architect.md`
- `@dev`, `/dev`, `/dev.md` -> `.aios-core/development/agents/dev.md`
- `@qa`, `/qa`, `/qa.md` -> `.aios-core/development/agents/qa.md`
- `@pm`, `/pm`, `/pm.md` -> `.aios-core/development/agents/pm.md`
- `@po`, `/po`, `/po.md` -> `.aios-core/development/agents/po.md`
- `@sm`, `/sm`, `/sm.md` -> `.aios-core/development/agents/sm.md`
- `@analyst`, `/analyst`, `/analyst.md` -> `.aios-core/development/agents/analyst.md`
- `@devops`, `/devops`, `/devops.md` -> `.aios-core/development/agents/devops.md`
- `@data-engineer`, `/data-engineer`, `/data-engineer.md` -> `.aios-core/development/agents/data-engineer.md`
- `@ux-design-expert`, `/ux-design-expert`, `/ux-design-expert.md` -> `.aios-core/development/agents/ux-design-expert.md`
- `@squad-creator`, `/squad-creator`, `/squad-creator.md` -> `.aios-core/development/agents/squad-creator.md`
- `@aios-master`, `/aios-master`, `/aios-master.md` -> `.aios-core/development/agents/aios-master.md`
<!-- AIOS-MANAGED-END: shortcuts -->
