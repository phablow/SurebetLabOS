# API Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Sprint 5 API Complete                   │
│                         ✅ DONE                              │
└─────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│                    HTTP Client / Frontend                     │
│              (Future integration target)                      │
└──────────────────────────────┬───────────────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │  JWT Bearer Token   │
                    │  Authorization      │
                    └──────────┬──────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                    Flask REST API Layer                      │
├──────────────────────────────────────────────────────────────┤
│  ✅ /api/bets/*              (11 endpoints)                  │
│  ✅ /api/models/*            (10 endpoints)                 │
│  ✅ /api/users/<id>/stat*    (9 endpoints)                  │
├──────────────────────────────────────────────────────────────┤
│  Features:                                                   │
│  • JWT Authentication (@login_required decorator)           │
│  • Standardized Response Format (api_response wrapper)       │
│  • Error Handling (400, 404, 500)                           │
│  • Input Validation (JSON schema)                           │
├──────────────────────────────────────────────────────────────┤
│  Files:                                                      │
│  • app/routes/bets.py        (Blueprint: bets_bp)           │
│  • app/routes/models.py      (Blueprint: models_bp) ✨NEW   │
│  • app/routes/statistics.py  (Blueprint: statistics_bp)     │
└──────────────┬─────────────────────────────────────────────┘
               │
    ┌──────────▼──────────────────────────┐
    │   Service Layer (Business Logic)    │
    ├─────────────────────────────────────┤
    │  • BettingService                  │
    │  • ModelService                    │
    │  • StatisticsService               │
    │  • UserService                     │
    │  • AuthService (JWT)               │
    └──────────┬──────────────────────────┘
               │
    ┌──────────▼──────────────────────────┐
    │  Database Layer (SQLAlchemy ORM)   │
    ├─────────────────────────────────────┤
    │  Models:                            │
    │  • User (authentication)            │
    │  • Bet (betting data)               │
    │  • ModelMetric (ML tracking)        │
    │  • Statistics (performance)         │
    │  • AuditLog (compliance)            │
    └──────────┬──────────────────────────┘
               │
    ┌──────────▼──────────────────────────┐
    │   SQLite Database (surebetlab.db)   │
    │   (Migration-based schema)          │
    └─────────────────────────────────────┘
```

## Test Coverage Pyramid

```
                         📊 Integration Tests
                        (Future: E2E testing)
                              ▲
                             ╱ ╲
                            ╱   ╲
                           ╱     ╲
                          ╱       ╲
                         ▔═══════▔
        
                    🧪 API Route Tests ✅
                      (30 tests - Current)
                         ╱     ╲
                        ╱       ╲
                       ╱         ╲
                      ╱           ╲
                    ▔═════════════▔
        
              🔧 Service Layer Tests ✅
                (298 tests - Passing)
                ╱                   ╲
               ╱                     ╲
              ╱                       ╲
             ╱                         ╲
            ▔═══════════════════════════▔
```

## Response Format (Standardized)

```json
{
  "data": {
    "bets": [
      {
        "id": 123,
        "user_id": 1,
        "sport": "Football",
        "status": "won",
        "stake": 100.0,
        "odds": 2.5,
        "expected_profit": 150.0,
        "created_at": "2026-02-18T20:30:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "limit": 20,
      "total": 100,
      "pages": 5
    }
  },
  "status": "success",
  "timestamp": "2026-02-18T20:34:01.668005Z",
  "code": 200
}
```

## Authentication Flow

```
1. User Login
   POST /api/auth/login
   ├─ Request: { username, password }
   └─ Response: { access_token, refresh_token, expires_in }

2. API Request
   GET /api/bets
   ├─ Header: Authorization: Bearer <access_token>
   ├─ Validation: @login_required decorator checks JWT
   ├─ Extract: user_id from token payload
   └─ Response: { data: [...], status, timestamp, code }

3. Token Refresh (if expired)
   POST /api/auth/refresh
   ├─ Request: { refresh_token }
   └─ Response: { access_token, expires_in }
```

## Models API Endpoint Tree

```
/api/models/
├── POST   /register            ✅ Register new model
├── GET    /<model_id>          ✅ Get model details
├── POST   /<model_id>/pred*    ✅ Record prediction
├── PUT    /<model_id>/metrics  ✅ Update metrics
├── GET    /user/<user_id>      ✅ List user models
│   └── ?page=1&limit=20        (pagination)
├── GET    /user/<user_id>/best ✅ Get best model
├── GET    /user/<user_id>/rank ✅ Ranked comparison
├── GET    /user/<user_id>/hist ✅ Model history
└── POST   /compare             ✅ Compare 2 models
```

## Bets API Endpoint Tree

```
/api/bets/
├── GET    /                    ✅ List bets
│   └── ?status=won&sport=*     (filtering)
├── POST   /                    ✅ Create bet
├── GET    /<bet_id>            ✅ Get bet details
├── PUT    /<bet_id>            ✅ Update bet
├── DELETE /<bet_id>            ✅ Delete bet
├── POST   /<bet_id>/won        ✅ Mark won
├── POST   /<bet_id>/lost       ✅ Mark lost
├── POST   /<bet_id>/void       ✅ Mark void
└── POST   /<bet_id>/misprice   ✅ Mark misprice
```

## Statistics API Endpoint Tree  

```
/api/users/<user_id>/statistics
├── GET    /                    ✅ Get statistics
└── POST   /                    ✅ Record bet result
    └── body: { stake, odds, outcome }
```

## Error Response Examples

```json
{
  "error": "User not found",
  "status": "error",
  "timestamp": "2026-02-18T20:34:01Z",
  "code": 404
}

{
  "error": "Invalid input: stake must be > 0",
  "status": "error",
  "timestamp": "2026-02-18T20:34:01Z",
  "code": 400
}

{
  "error": "Authentication required",
  "status": "error",
  "timestamp": "2026-02-18T20:34:01Z",
  "code": 401
}
```

## Sprint 5 Completion Checklist

- [x] Models API routes created (10 endpoints)
- [x] Bets API routes verified working
- [x] Statistics API routes verified working
- [x] JWT authentication implemented
- [x] Response format standardized
- [x] Error handling comprehensive
- [x] Bets route tests created (11 tests)
- [x] Models route tests created (10 tests)
- [x] Statistics route tests created (9 tests)
- [x] All 30 route tests passing ✅
- [x] All 298 service tests still passing ✅
- [x] Documentation complete
- [x] Blueprint registration complete

## Next Phase (Sprint 6+)

- Frontend integration (React/Vue consuming API)
- Advanced features:
  - Batch operations
  - Result export (CSV/JSON)
  - Advanced filtering
  - Data aggregation
- Performance optimization:
  - Query caching
  - Database indexing
  - Connection pooling

---

**Summary:** 🎉 Sprint 5 complete with 30/30 route tests passing + 298/298 service tests still passing = **328/328 total tests ✅**
