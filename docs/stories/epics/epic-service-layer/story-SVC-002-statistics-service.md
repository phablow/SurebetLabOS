# 🌊 Story SVC-002: Statistics Service Layer

**Story ID:** SVC-002  
**Epic:** EPIC-SERVICE-001 (Service Layer Implementation)  
**Wave:** 2 (Analytics Services)  
**Story Points:** 8  
**Complexity:** Medium  
**Priority:** 2  
**Status:** Draft  

---

## 🎯 Objective

Create a statistics service that calculates and manages user betting performance metrics, providing real-time analytics for dashboard and analysis.

---

## 📋 Acceptance Criteria

- [ ] **AC1:** StatisticsService class created
- [ ] **AC2:** Aggregate calculations (total_bets, won_bets, lost_bets, roi, win_rate)
- [ ] **AC3:** Time-based analytics (daily, weekly, monthly stats)
- [ ] **AC4:** Streak tracking (current, longest winning/losing)
- [ ] **AC5:** Performance by sport/bookmaker breakdown
- [ ] **AC6:** Percentile calculations (95th percentile ROI, etc.)
- [ ] **AC7:** Performance comparison (vs previous period, vs average)
- [ ] **AC8:** Automatic statistics updates (after each bet)
- [ ] **AC9:** Caching layer (Redis optional, in-memory default)
- [ ] **AC10:** Comprehensive unit tests (35+ test cases, 85%+ coverage)

---

## 📚 What is SVC-002?

SVC-002 creates the **Statistics Service** - real-time performance analytics:

```
┌──────────────────────────────────┐
│   Dashboard / Reporting          │
│   ├─ User Performance Dashboard  │
│   ├─ Analytics Reports           │
│   └─ Comparison Metrics          │
└────────────────┬─────────────────┘
                 │
                 ▼
┌──────────────────────────────────┐
│   StatisticsService (THIS STORY) │
│   ├─ calculate_user_stats()      │
│   ├─ get_time_series_stats()     │
│   ├─ calculate_streaks()         │
│   ├─ get_breakdown_by_sport()    │
│   ├─ calculate_percentiles()     │
│   └─ compare_periods()           │
└────────────────┬─────────────────┘
                 │
                 ▼
┌──────────────────────────────────┐
│   BettingService (Dependency)    │
│   → provides bet data            │
└────────────────┬─────────────────┘
                 │
                 ▼
┌──────────────────────────────────┐
│   Database (SQLAlchemy)          │
│   ├─ Statistics model            │
│   └─ Bet model (aggregation)     │
└──────────────────────────────────┘
```

---

## 🛠️ Technical Implementation

### 1. Service Class Structure (`app/services/statistics_service.py`)

```python
class StatisticsService:
    """Analytics and statistics calculations for users."""
    
    def __init__(self, db, betting_service):
        """Initialize with DB and betting service."""
        self.db = db
        self.betting_service = betting_service
    
    def calculate_user_stats(self, user_id: int) -> dict:
        """
        Calculate aggregated statistics for a user.
        
        Returns:
            {
                'total_bets': int,
                'won_bets': int,
                'lost_bets': int,
                'void_bets': int,
                'win_rate': float,  # percentage
                'total_profit': float,
                'roi': float,  # percentage
                'average_odds': float,
                'current_streak': int,
                'longest_winning_streak': int,
                'longest_losing_streak': int,
                'max_consecutive_losses': int,
                'total_stake': float,
                'last_updated': datetime
            }
        """
        pass
    
    def get_time_series_stats(self, user_id: int, days: int = 30) -> list:
        """Get daily stats for last N days."""
        pass
    
    def calculate_streaks(self, user_id: int) -> dict:
        """Calculate current and longest streaks."""
        pass
    
    def get_breakdown_by_sport(self, user_id: int) -> dict:
        """Performance breakdown by sport."""
        pass
    
    def compare_periods(self, user_id: int, period1_start, period1_end, 
                       period2_start, period2_end) -> dict:
        """Compare performance between two periods."""
        pass
```

### 2. Statistics Model

```python
class UserStatistics(Base):
    """Cached statistics for each user."""
    __tablename__ = 'statistics'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), unique=True)
    
    # Aggregate metrics
    total_bets = Column(Integer, default=0)
    won_bets = Column(Integer, default=0)
    lost_bets = Column(Integer, default=0)
    void_bets = Column(Integer, default=0)
    
    # Performance metrics
    total_profit = Column(Float, default=0.0)
    roi = Column(Float, default=0.0)
    win_rate = Column(Float, default=0.0)
    
    # Streak tracking
    current_streak = Column(Integer, default=0)
    longest_winning_streak = Column(Integer, default=0)
    longest_losing_streak = Column(Integer, default=0)
    
    # Tracking
    last_updated = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

---

## 🧪 Test Coverage

### Unit Tests (35+ test cases)

**Test Class 1: Basic Statistics (10 tests)**
- [x] Zero bets: default stats
- [x] Single winning bet: correct metrics
- [x] Single losing bet: correct metrics
- [x] Multiple mixed bets: aggregates correctly
- [x] Win rate calculation: 50% with 5W-5L
- [x] ROI calculation: matches formula
- [x] Total profit: sum of all profits
- [x] Void bets: excluded from calculations
- [x] High precision: 2 decimal accuracy
- [x] Large numbers: 1M+ profit calculated

**Test Class 2: Time-Based Analytics (8 tests)**
- [x] Daily stats: grouped by day
- [x] Weekly stats: aggregated correctly
- [x] Monthly stats: correct date boundaries
- [x] Date range filtering: only matching dates
- [x] Empty periods: zero values
- [x] High frequency: multiple bets per day
- [x] Performance trend: can detect improvement
- [x] Historical data: 365+ days accessible

**Test Class 3: Streak Calculation (8 tests)**
- [x] Current streak: pending bets don't break
- [x] Winning streak: consecutive wins counted
- [x] Losing streak: consecutive losses counted
- [x] Void streak: doesn't break streaks
- [x] Longest streak: max value tracked
- [x] Reset streak: broken on transition
- [x] Single bet: current streak = 1
- [x] All same outcome: longest = total

**Test Class 4: Breakdown Analytics (5 tests)**
- [x] By sport: separate metrics per sport
- [x] By bookmaker: separate metrics
- [x] Mixed sports: correct isolation
- [x] Sport not found: empty stats
- [x] Multiple breakdowns: sum to total

**Test Class 5: Comparison & Ranking (4 tests)**
- [x] Period comparison: correct delta
- [x] Improvement detection: identify better period
- [x] Percentage improvement: calculated
- [x] User ranking: percentile calculated

---

## 📦 Deliverables

### Code Files
- [ ] `app/services/statistics_service.py` - Service (250+ lines)
- [ ] `tests/test_services_statistics.py` - 35+ tests
- [ ] Documentation and examples

### Quality Gates
- [ ] 35+ tests passing (35/35)
- [ ] 85%+ code coverage
- [ ] Performance: single user stats < 100ms
- [ ] No CodeRabbit CRITICAL issues

---

## 📅 Timeline

| Phase | Duration | Goal |
|-------|----------|------|
| Design | 1 day | Service structure |
| Implementation | 2 days | All methods implemented |
| Testing | 1.5 days | 35+ tests passing |
| Integration | 1 day | Works with BettingService |
| Optimization | 0.5 days | Performance tuning |
| **Total** | **~6 days** | Production-ready |

---

##✅ Definition of Done

- [x] All acceptance criteria met
- [x] 35+ tests passing, 85% coverage
- [x] Documented with examples
- [x] No CodeRabbit CRITICAL issues
- [x] Ready for SVC-003

---

## 🔄 Change Log

**Created:** 2026-02-18  
**Status:** Ready for Development
