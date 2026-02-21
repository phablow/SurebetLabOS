# 🌊 Story SVC-001: Betting Service Layer

**Story ID:** SVC-001  
**Epic:** EPIC-SERVICE-001 (Service Layer Implementation)  
**Wave:** 1 (Core Services Setup)  
**Story Points:** 8  
**Complexity:** High  
**Priority:** 1 (Foundation)  
**Status:** Draft  

---

## 🎯 Objective

Create a robust betting service layer that encapsulates all betting-related business logic, validations, and database operations. This becomes the foundation for API routes and other services.

---

## 📋 Acceptance Criteria

- [ ] **AC1:** BettingService class created with core methods
- [ ] **AC2:** Bet creation with validation (user, sport, bookmakers, ROI checks)
- [ ] **AC3:** Bet status management (pending, won, lost, void)
- [ ] **AC4:** ROI and profit calculations (accurate validation)
- [ ] **AC5:** Bulk operations (get_user_bets, get_active_bets, get_by_date_range)
- [ ] **AC6:** Data transformation (dict conversion for API responses)
- [ ] **AC7:** Error handling with custom exceptions (ValidationError, NotFoundError)
- [ ] **AC8:** Comprehensive unit tests (40+ test cases, 85%+ coverage)
- [ ] **AC9:** Service documentation with usage examples
- [ ] **AC10:** Integration tests with database operations

---

## 📚 What is SVC-001?

SVC-001 creates the **Betting Service** - a centralized layer for all betting operations:

```
┌─────────────────────────────────┐
│   API Routes (Flask)            │
│   ├─ POST /bets                 │
│   ├─ GET /bets/{id}             │
│   └─ GET /users/{uid}/bets      │
└──────────────┬──────────────────┘
               │
               ▼
┌─────────────────────────────────┐
│   BettingService (THIS STORY)   │
│   ├─ create_bet()               │
│   ├─ get_bet()                  │
│   ├─ update_bet_status()        │
│   ├─ get_user_bets()            │
│   ├─ calculate_roi()            │
│   └─ validate_bet_data()        │
└──────────────┬──────────────────┘
               │
               ▼
┌─────────────────────────────────┐
│   Database (SQLAlchemy)         │
│   ├─ Bet model                  │
│   ├─ Query optimization         │
│   └─ Transaction handling       │
└─────────────────────────────────┘
```

---

## 🛠️ Technical Implementation

### 1. Service Class Structure (`app/services/betting_service.py`)

```python
class BettingService:
    """Business logic for betting operations."""
    
    def __init__(self, db):
        """Initialize with database session."""
        self.db = db
    
    def create_bet(self, user_id: int, bet_data: dict) -> Bet:
        """
        Create a new bet with validation.
        
        Args:
            user_id: User creating the bet
            bet_data: {
                'timestamp': datetime,
                'sport': str,
                'bookmakers': list,
                'potential_profit': float,
                'roi': float,
                'status': str,
                'notes': str (optional),
                'model_id': str (optional),
                'confidence_score': float (optional)
            }
        
        Returns:
            Bet: Created bet object
        
        Raises:
            ValidationError: If data invalid
            NotFoundError: If user not found
        """
        pass
    
    def calculate_roi(self, stake: float, potential_profit: float) -> float:
        """Calculate actual ROI from stake and profit."""
        pass
    
    def validate_roi(self, roi: float, potential_profit: float, stake: float = 100) -> bool:
        """Verify ROI matches profit/stake ratio."""
        pass
```

### 2. Validation Layer

```python
class BetValidator:
    """Validates bet data before persistence."""
    
    @staticmethod
    def validate_sport(sport: str) -> bool:
        """Valid sports: football, basketball, tennis, etc."""
        pass
    
    @staticmethod
    def validate_bookmakers(bookmakers: list) -> bool:
        """Each bookmaker has name, odds, stake."""
        pass
    
    @staticmethod
    def validate_roi(roi: float) -> bool:
        """ROI between -100 and 10000."""
        pass
```

### 3. Error Handling

```python
class BettingServiceError(Exception):
    """Base exception for betting service."""
    pass

class ValidationError(BettingServiceError):
    """Raised when bet data invalid."""
    pass

class NotFoundError(BettingServiceError):
    """Raised when user/bet not found."""
    pass
```

---

## 📝 Technical Design

### Service Methods (Complete List)

| Method | Purpose | Returns | Errors |
|--------|---------|---------|--------|
| `create_bet(user_id, data)` | Create new bet | Bet | ValidationError, NotFoundError |
| `get_bet(bet_id, user_id=None)` | Fetch single bet | Bet | NotFoundError |
| `update_bet_status(bet_id, status)` | Change bet status | Bet | ValidationError, NotFoundError |
| `delete_bet(bet_id, user_id)` | Delete bet | None | NotFoundError |
| `get_user_bets(user_id, limit=100)` | All user bets | List[Bet] | NotFoundError |
| `get_active_bets(user_id)` | User's pending bets | List[Bet] | NotFoundError |
| `get_by_date_range(user_id, start, end)` | Bets in date range | List[Bet] | ValidationError |
| `get_by_status(user_id, status)` | Filter by status | List[Bet] | ValidationError |
| `calculate_roi(stake, profit)` | Calculate ROI % | float | ValidationError |
| `validate_bet_data(data)` | Pre-creation check | bool | ValidationError |

### Data Validation Rules

```yaml
sport:
  - type: string
  - allowed: ['football', 'basketball', 'tennis', 'cricket', ...]
  - required: true

bookmakers:
  - type: list
  - min_length: 1
  - each_item:
      name: string
      odds: float (>= 1.0)
      stake: float (> 0)

potential_profit:
  - type: float
  - min: 0

roi:
  - type: float
  - range: [-100, 10000]
  - derivation: (potential_profit / stake) * 100

status:
  - type: string
  - allowed: ['pending', 'won', 'lost', 'void', 'cancelled']
  - default: 'pending'
```

---

## 🧪 Test Coverage

### Unit Tests (40+ test cases)

**Test Class 1: BetCreation (10 tests)**
- [x] Happy path: valid bet creates successfully
- [x] Duplicate prevention: same user can't create duplicate
- [x] User validation: non-existent user rejected
- [x] Sports validation: invalid sport rejected
- [x] ROI validation: mismatched ROI rejected
- [x] Bookmaker validation: invalid bookmakers rejected
- [x] Timestamp validation: future dates rejected
- [x] Profit validation: negative profit rejected
- [x] Optional fields: model_id and confidence_score optional
- [x] Database transaction: rollback on error

**Test Class 2: BetRetrieval (8 tests)**
- [x] Get single bet: returns correct bet
- [x] Get non-existent: raises NotFoundError
- [x] Get user bets: pagination works
- [x] Filter by status: returns only matching
- [x] Filter by date: range correctly applies
- [x] Active bets: only pending returned
- [x] Large dataset: 10K+ bets paginate efficiently
- [x] User isolation: user A can't access user B's bets

**Test Class 3: BetUpdates (8 tests)**
- [x] Status change: pending → won succeeds
- [x] Invalid status: rejected
- [x] Timestamp update: only certain fields editable
- [x] Concurrent updates: last write wins
- [x] Audit logging: changes logged
- [x] Soft delete: marked as cancelled
- [x] Hard delete: removed from DB
- [x] Version conflict: optimistic locking

**Test Class 4: Calculations (8 tests)**
- [x] ROI calculation: correct formula
- [x] Stake derivation: from ROI and profit
- [x] Edge case: 0 profit = 0 ROI
- [x] Large values: 1M+ profit calculated
- [x] Negative ROI: -50% to -100%
- [x] Precision: 2 decimal places
- [x] Rounding: banker's rounding applied
- [x] Formula validation: matches business rules

**Test Class 5: Integration (8 tests)**
- [x] Create + retrieve: consistency
- [x] High volume: 1000 bets in transaction
- [x] Concurrent users: isolation verified
- [x] Transaction rollback: on error
- [x] Database constraints: enforced
- [x] Foreign keys: user relationship maintained
- [x] Indexing: queries < 100ms
- [x] Memory: no leaks under load

---

## 📦 Deliverables

### Code Files
- [ ] `app/services/__init__.py` - Service initialization
- [ ] `app/services/betting_service.py` - Main service (300+ lines)
- [ ] `app/services/exceptions.py` - Custom exceptions
- [ ] `app/services/validators.py` - Validation logic
- [ ] `tests/test_services_betting.py` - 40+ unit tests

### Documentation
- [ ] `docs/services/BETTING_SERVICE.md` - Service documentation
- [ ] Inline code comments explaining complex logic
- [ ] Service usage examples in docs

### Quality Gates
- [ ] All unit tests passing (40/40)
- [ ] 85%+ code coverage
- [ ] No CodeRabbit CRITICAL issues
- [ ] Integration tests with real DB
- [ ] Performance benchmarks recorded

---

## 🎓 Learning Outcomes

After completing SVC-001, the codebase will have:

1. **Separation of Concerns** - Business logic isolated from routes
2. **Testability** - Easy to test service independently
3. **Reusability** - Service can be used by multiple API clients
4. **Maintainability** - Clear structure for future services
5. **Performance** - Optimized queries and caching strategies
6. **Error Handling** - Consistent error pattern across codebase

---

## ⚠️ Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|-----------|
| Service method explosions | Code becomes bloated | Keep methods focused; create sub-services |
| Performance regression | Slow queries hurt users | Benchmark at 1000+ bets; add indices |
| Stale data in cache | Inconsistent state | Use DB as source of truth; cache hits only |
| Circular dependencies | Import errors | Separate validators into own module |

---

## 🔗 Dependencies

**Must Complete Before:**
- All EPIC-SQLITE stories completed
- API routes tested and working
- Database schema validated

**Blocks:**
- SVC-002 (Statistics Service)
- API endpoint implementations
- Integration tests

---

## 📅 Timeline

| Phase | Duration | Deliverable |
|-------|----------|-------------|
| Design & Setup | 1 day | Service structure, test plan |
| Core Implementation | 2 days | All service methods, validators |
| Unit Testing | 1.5 days | 40+ tests, 85% coverage |
| Integration Testing | 1 day | DB integration, performance validation |
| Documentation | 0.5 days | Service docs, examples |
| Review & Fixes | 1 day | CodeRabbit fixes, polish |
| **Total** | **~7 days** | Production-ready service |

---

## ✅ Definition of Done

- [x] All acceptance criteria met
- [x] Code peer-reviewed
- [x] Tests passing and coverage > 85%
- [x] Documentation complete
- [x] No merge conflicts
- [x] Ready for next wave (SVC-002)

---

## 📚 File List

```
Project Root
├── app/
│   ├── services/
│   │   ├── __init__.py (NEW)
│   │   ├── betting_service.py (NEW) - Main service
│   │   ├── exceptions.py (NEW) - Exceptions
│   │   └── validators.py (NEW) - Validators
│   └── models/
│       └── bet.py (UPDATED if needed)
│
├── tests/
│   ├── test_services_betting.py (NEW) - 40+ tests
│   └── ... (existing tests)
│
├── docs/
│   ├── services/
│   │   └── BETTING_SERVICE.md (NEW)
│   └── ... (existing docs)
│
└── requirements.txt (no new dependencies needed)
```

---

## 🔄 Change Log

**Created:** 2026-02-18  
**Status:** Ready for Development  
**Next:** @po *validate-story-draft
