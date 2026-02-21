# 📊 DESIGN: Dashboard Web com Análise de Lucro e ROI

**Epic:** Implementar dashboard Flask com gráficos e analytics  
**Prioridade:** MÉDIA  
**Estimativa:** 3 semanas  
**Owner:** @architect (design) + @dev (implementation)

---

## 1. VISÃO DO DASHBOARD

### Objetivos
- [x] Visualização em tempo real de métricas de lucro/ROI
- [x] Filtros por período (7d, 30d, 90d, custom)
- [x] Análise por esporte/modelo
- [x] Histórico de apostas com detalhe
- [x] Admin panel para configuração de modelos
- [x] Relatórios exportáveis (CSV, PDF)

---

## 2. PÁGINAS & COMPONENTES

```
Dashboard/
├── Home (/)
│   ├── KPI Cards (4x)
│   │   ├─ Total Profit (Δ%)
│   │   ├─ Average ROI
│   │   ├─ Win Rate %
│   │   └─ Bets This Period
│   ├─ Line Chart: Profit Over Time
│   ├─ Bar Chart: ROI by Sport
│   └─ Summary Stats Box
│
├── Bets (/bets)
│   ├─ Filter Sidebar
│   │   ├─ Date Range (picker)
│   │   ├─ Sport (checkbox)
│   │   ├─ Status (won/lost/pending)
│   │   ├─ Model (checkbox)
│   │   └─ Min ROI (slider)
│   ├─ Table (paginated, sortable)
│   │   ├─ Timestamp
│   │   ├─ Sport
│   │   ├─ Bookmakers
│   │   ├─ Profit
│   │   ├─ ROI %
│   │   ├─ Status
│   │   └─ Actions (detail/edit/delete)
│   └─ Bulk Actions (export, delete)
│
├── Analytics (/analytics)
│   ├─ Metrics Selector
│   │   ├─ Tabs: Profit | ROI | Win Rate
│   │   └─ Period selector
│   ├─ Main Chart
│   │   ├─ Line (trend)
│   │   ├─ Bar (aggregated)
│   │   └─ Pie (composition)
│   ├─ Heatmap: Win Rate by Sport × Model
│   └─ Ranking: Top Models by ROI
│
├── Models (/models)
│   ├─ Model Selector
│   │   ├─ Radio button (select current)
│   │   └─ Info card per model
│   ├─ Performance Comparison
│   │   ├─ Execution time
│   │   ├─ Success rate
│   │   └─ Error log
│   └─ Model Configuration
│       ├─ Rate limit status
│       └─ Toggle enable/disable
│
└── Admin (/admin)
    ├─ System Health
    │   ├─ Database status
    │   ├─ Backup last run
    │   └─ Error log
    ├─ Backup Management
    │   ├─ List backups
    │   ├─ 1-click restore
    │   └─ Backup schedule
    └─ Settings
        ├─ Notification preferences
        └─ Export preferences
```

---

## 3. ARQUITETURA TÉCNICA

### 3.1 Frontend Stack

```
Flask + Jinja2 (templates)
    ↓
Bootstrap 5 (responsive grid)
    ↓
Chart.js (real-time charts)
    ↓
Fetch API (async data loading)
    ↓
Alpine.js (lightweight interactivity)
```

### 3.2 Backend API

```python
# API Routes Structure
/api/v1/
├── /metrics
│   ├─ GET /profit (query params: period, sport)
│   ├─ GET /roi
│   ├─ GET /win-rate
│   └─ GET /summary
│
├── /bets
│   ├─ GET / (list, filterable)
│   ├─ GET /:id (detail)
│   ├─ POST / (create)
│   ├─ PATCH /:id (update)
│   └─ DELETE /:id
│
├── /analytics
│   ├─ GET /profit-trend (time-series)
│   ├─ GET /roi-distribution
│   ├─ GET /sport-breakdown
│   └─ GET /model-comparison
│
├── /models
│   ├─ GET / (list all)
│   ├─ GET /performance
│   ├─ POST /set-current (change active model)
│   └─ GET /errors (recent errors)
│
└── /admin
    ├─ GET /backups
    ├─ POST /backups/restore
    ├─ GET /health
    └─ POST /settings
```

---

## 4. IMPLEMENTAÇÃO DETALHADA

### 4.1 Backend: Models & Queries

```python
# services/analytics_service.py
from sqlalchemy import func, extract, and_
from datetime import datetime, timedelta
from models.bet import Bet
from typing import Dict, List, Tuple

class AnalyticsService:
    def __init__(self, db_session):
        self.db = db_session
    
    # ===== SUMMARY METRICS =====
    
    def get_summary_metrics(self, user_id: int, 
                           days: int = 30) -> Dict:
        """KPI cards data"""
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Total profit
        total_profit = self.db.query(
            func.sum(Bet.potential_profit)
        ).filter(
            and_(Bet.user_id == user_id, Bet.timestamp >= start_date)
        ).scalar() or 0
        
        # Average ROI
        avg_roi = self.db.query(
            func.avg(Bet.roi)
        ).filter(
            and_(Bet.user_id == user_id, Bet.timestamp >= start_date, Bet.roi.isnot(None))
        ).scalar() or 0
        
        # Total bets & win rate
        total_bets = self.db.query(func.count(Bet.id)).filter(
            and_(Bet.user_id == user_id, Bet.timestamp >= start_date)
        ).scalar() or 0
        
        won_bets = self.db.query(func.count(Bet.id)).filter(
            and_(Bet.user_id == user_id, Bet.timestamp >= start_date, 
                 Bet.status == 'won')
        ).scalar() or 0
        
        win_rate = (won_bets / total_bets * 100) if total_bets > 0 else 0
        
        # Compare with previous period
        prev_start = start_date - timedelta(days=days)
        prev_profit = self.db.query(
            func.sum(Bet.potential_profit)
        ).filter(
            and_(Bet.user_id == user_id, 
                 Bet.timestamp >= prev_start,
                 Bet.timestamp < start_date)
        ).scalar() or 0
        
        profit_delta = 0
        if prev_profit != 0:
            profit_delta = ((total_profit - prev_profit) / prev_profit) * 100
        
        return {
            'total_profit': round(total_profit, 2),
            'profit_delta_percent': round(profit_delta, 1),
            'avg_roi': round(avg_roi, 2),
            'win_rate': round(win_rate, 1),
            'total_bets': total_bets,
            'winning_bets': won_bets,
            'period_days': days
        }
    
    # ===== TIME SERIES =====
    
    def get_profit_trend(self, user_id: int, 
                        days: int = 30,
                        group_by: str = 'day') -> List[Dict]:
        """
        Profit over time (line chart data)
        
        Args:
            group_by: 'day', 'week', 'month'
        """
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        query = self.db.query(
            func.date(Bet.timestamp).label('date'),
            func.sum(Bet.potential_profit).label('profit'),
            func.count(Bet.id).label('bets_count')
        ).filter(
            and_(Bet.user_id == user_id, Bet.timestamp >= start_date)
        ).group_by(
            func.date(Bet.timestamp)
        ).order_by('date')
        
        data = []
        cumulative_profit = 0
        
        for row in query.all():
            cumulative_profit += row.profit or 0
            data.append({
                'date': row.date.isoformat(),
                'profit': round(row.profit or 0, 2),
                'cumulative_profit': round(cumulative_profit, 2),
                'bets_count': row.bets_count
            })
        
        return data
    
    def get_roi_distribution(self, user_id: int,
                            days: int = 30) -> List[Dict]:
        """ROI histogram data"""
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Bucket ROI ranges
        bins = [0, 1, 2, 5, 10, 20, 50, 100]
        
        query = self.db.query(Bet.roi).filter(
            and_(Bet.user_id == user_id, 
                 Bet.timestamp >= start_date,
                 Bet.roi.isnot(None))
        ).all()
        
        rois = [float(r[0]) for r in query]
        
        # Histogram
        hist_data = [0] * (len(bins) - 1)
        for roi in rois:
            for i, (low, high) in enumerate(zip(bins[:-1], bins[1:])):
                if low <= roi < high:
                    hist_data[i] += 1
                    break
            else:
                if roi >= bins[-1]:
                    hist_data[-1] += 1
        
        return [
            {
                'range': f'{bins[i]}-{bins[i+1]}%' if i < len(bins)-2 else f'{bins[i]}+%',
                'count': hist_data[i]
            }
            for i in range(len(hist_data))
        ]
    
    # ===== BREAKDOWN =====
    
    def get_breakdown_by_sport(self, user_id: int,
                              days: int = 30) -> List[Dict]:
        """breakdown por esporte"""
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        query = self.db.query(
            Bet.sport,
            func.count(Bet.id).label('bets_count'),
            func.sum(Bet.potential_profit).label('total_profit'),
            func.avg(Bet.roi).label('avg_roi'),
            func.sum(func.cast(Bet.status == 'won', Integer)).label('wins')
        ).filter(
            and_(Bet.user_id == user_id, Bet.timestamp >= start_date)
        ).group_by(Bet.sport).order_by(
            'total_profit desc'
        ).all()
        
        return [
            {
                'sport': row.sport,
                'bets_count': row.bets_count,
                'total_profit': round(row.total_profit or 0, 2),
                'avg_roi': round(row.avg_roi or 0, 2),
                'win_rate': round((row.wins / row.bets_count * 100) if row.bets_count > 0 else 0, 1)
            }
            for row in query
        ]
    
    def get_breakdown_by_model(self, user_id: int,
                              days: int = 30) -> List[Dict]:
        """Performance por modelo IA"""
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        query = self.db.query(
            Bet.created_by_model,
            func.count(Bet.id).label('bets_count'),
            func.sum(Bet.potential_profit).label('total_profit'),
            func.avg(Bet.roi).label('avg_roi')
        ).filter(
            and_(Bet.user_id == user_id, 
                 Bet.timestamp >= start_date,
                 Bet.created_by_model.isnot(None))
        ).group_by(Bet.created_by_model).order_by(
            'total_profit desc'
        ).all()
        
        return [
            {
                'model': row.created_by_model,
                'bets_count': row.bets_count,
                'total_profit': round(row.total_profit or 0, 2),
                'avg_roi': round(row.avg_roi or 0, 2),
                'roi_per_bet': round((row.total_profit or 0) / row.bets_count, 2)
            }
            for row in query
        ]
    
    # ===== HEATMAP =====
    
    def get_win_rate_heatmap(self, user_id: int,
                            days: int = 90) -> Dict:
        """Win rate matrix: Sport × Model"""
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get all combinations
        query = self.db.query(
            Bet.sport,
            Bet.created_by_model,
            func.count(Bet.id).label('total'),
            func.sum(func.cast(Bet.status == 'won', Integer)).label('wins')
        ).filter(
            and_(Bet.user_id == user_id, Bet.timestamp >= start_date)
        ).group_by(Bet.sport, Bet.created_by_model).all()
        
        # Build matrix
        sports = set()
        models = set()
        data_dict = {}
        
        for sport, model, total, wins in query:
            sports.add(sport)
            models.add(model)
            win_rate = (wins / total * 100) if total > 0 else 0
            data_dict[(sport, model)] = {
                'win_rate': round(win_rate, 1),
                'total': total
            }
        
        return {
            'sports': sorted(list(sports)),
            'models': sorted(list(models)),
            'data': data_dict
        }
```

### 4.2 API Routes

```python
# routes/api.py
from flask import Blueprint, Request, jsonify, request
from services.analytics_service import AnalyticsService
from services.bet_service import BetService
from auth import jwt_required, current_user
from sqlalchemy import orm

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

# ===== METRICS =====

@api_bp.route('/metrics/summary', methods=['GET'])
@jwt_required
def get_summary_metrics(current_user):
    """KPI summary"""
    
    days = request.args.get('days', 30, type=int)
    
    analytics = AnalyticsService(orm.sessionmaker())
    metrics = analytics.get_summary_metrics(current_user.id, days)
    
    return jsonify(metrics)

@api_bp.route('/analytics/profit-trend', methods=['GET'])
@jwt_required
def get_profit_trend(current_user):
    """Profit over time"""
    
    days = request.args.get('days', 30, type=int)
    
    analytics = AnalyticsService(orm.sessionmaker())
    data = analytics.get_profit_trend(current_user.id, days)
    
    return jsonify(data)

@api_bp.route('/analytics/roi-distribution', methods=['GET'])
@jwt_required
def get_roi_distribution(current_user):
    """ROI histogram"""
    
    days = request.args.get('days', 30, type=int)
    
    analytics = AnalyticsService(orm.sessionmaker())
    data = analytics.get_roi_distribution(current_user.id, days)
    
    return jsonify(data)

@api_bp.route('/analytics/breakdown/sport', methods=['GET'])
@jwt_required
def get_breakdown_by_sport(current_user):
    """Breakdown por esporte"""
    
    days = request.args.get('days', 30, type=int)
    
    analytics = AnalyticsService(orm.sessionmaker())
    data = analytics.get_breakdown_by_sport(current_user.id, days)
    
    return jsonify(data)

@api_bp.route('/analytics/breakdown/model', methods=['GET'])
@jwt_required
def get_breakdown_by_model(current_user):
    """Breakdown por modelo"""
    
    days = request.args.get('days', 30, type=int)
    
    analytics = AnalyticsService(orm.sessionmaker())
    data = analytics.get_breakdown_by_model(current_user.id, days)
    
    return jsonify(data)

@api_bp.route('/analytics/heatmap/win-rate', methods=['GET'])
@jwt_required
def get_win_rate_heatmap(current_user):
    """Heatmap: Sport × Model"""
    
    days = request.args.get('days', 90, type=int)
    
    analytics = AnalyticsService(orm.sessionmaker())
    data = analytics.get_win_rate_heatmap(current_user.id, days)
    
    return jsonify(data)

# ===== BETS =====

@api_bp.route('/bets', methods=['GET'])
@jwt_required
def list_bets(current_user):
    """Lista de apostas com filtros"""
    
    # Query params
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    sport = request.args.get('sport')
    min_roi = request.args.get('min_roi', type=float)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    bet_service = BetService(orm.sessionmaker())
    
    bets = bet_service.list_bets(
        user_id=current_user.id,
        status=status,
        sport=sport,
        min_roi=min_roi,
        start_date=start_date,
        end_date=end_date,
        page=page,
        per_page=per_page
    )
    
    return jsonify({
        'bets': [b.to_dict() for b in bets.items],
        'total': bets.total,
        'pages': bets.pages,
        'current_page': page
    })

@api_bp.route('/bets/<int:bet_id>', methods=['GET'])
@jwt_required
def get_bet(current_user, bet_id):
    """Detalhe de uma aposta"""
    
    bet_service = BetService(orm.sessionmaker())
    bet = bet_service.get_bet(current_user.id, bet_id)
    
    if not bet:
        return jsonify({'error': 'Not found'}), 404
    
    return jsonify(bet.to_dict())

@api_bp.route('/bets/<int:bet_id>', methods=['PATCH'])
@jwt_required
def update_bet(current_user, bet_id):
    """Atualizar resultado da aposta"""
    
    data = request.get_json()
    
    bet_service = BetService(orm.sessionmaker())
    bet = bet_service.update_bet_result(
        user_id=current_user.id,
        bet_id=bet_id,
        status=data.get('status'),
        roi=data.get('roi')
    )
    
    if not bet:
        return jsonify({'error': 'Not found'}), 404
    
    return jsonify(bet.to_dict())

@api_bp.route('/bets/<int:bet_id>', methods=['DELETE'])
@jwt_required
def delete_bet(current_user, bet_id):
    """Deletar uma aposta"""
    
    bet_service = BetService(orm.sessionmaker())
    success = bet_service.delete_bet(current_user.id, bet_id)
    
    if not success:
        return jsonify({'error': 'Not found'}), 404
    
    return jsonify({'success': True})

# ===== EXPORT =====

@api_bp.route('/export/bets', methods=['GET'])
@jwt_required
def export_bets(current_user):
    """Exportar bets como CSV"""
    
    format = request.args.get('format', 'csv')  # csv, pdf, xlsx
    days = request.args.get('days', 30, type=int)
    
    bet_service = BetService(orm.sessionmaker())
    
    if format == 'csv':
        return bet_service.export_as_csv(current_user.id, days)
    elif format == 'pdf':
        return bet_service.export_as_pdf(current_user.id, days)
    else:
        return jsonify({'error': 'Invalid format'}), 400
```

### 4.3 Frontend Templates

```html
<!-- templates/dashboard.html -->
{% extends "base.html" %}

{% block title %}Dashboard - SurebetLab{% endblock %}

{% block content %}
<div class="container-fluid p-4">
    
    <!-- Period Selector -->
    <div class="row mb-4">
        <div class="col-md-8">
            <h1>📊 Dashboard</h1>
        </div>
        <div class="col-md-4 text-end">
            <div class="btn-group">
                <button class="btn btn-outline-primary period-selector" data-days="7">7d</button>
                <button class="btn btn-outline-primary period-selector" data-days="30">30d</button>
                <button class="btn btn-outline-primary period-selector active" data-days="90">90d</button>
                <button class="btn btn-outline-primary period-selector" data-days="365">1y</button>
            </div>
        </div>
    </div>
    
    <!-- KPI Cards -->
    <div class="row mb-4" id="kpi-cards">
        <!-- Loaded via JavaScript -->
    </div>
    
    <!-- Main Charts -->
    <div class="row mb-4">
        <div class="col-lg-8">
            <div class="card">
                <div class="card-header">
                    <h5>Profit Over Time</h5>
                </div>
                <div class="card-body">
                    <canvas id="profit-chart"></canvas>
                </div>
            </div>
        </div>
        <div class="col-lg-4">
            <div class="card">
                <div class="card-header">
                    <h5>ROI Distribution</h5>
                </div>
                <div class="card-body">
                    <canvas id="roi-histogram"></canvas>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Breakdown -->
    <div class="row mb-4">
        <div class="col-lg-6">
            <div class="card">
                <div class="card-header">
                    <h5>Breakdown by Sport</h5>
                </div>
                <div class="card-body">
                    <canvas id="sport-breakdown"></canvas>
                </div>
            </div>
        </div>
        <div class="col-lg-6">
            <div class="card">
                <div class="card-header">
                    <h5>Model Performance</h5>
                </div>
                <div class="card-body">
                    <canvas id="model-performance"></canvas>
                </div>
            </div>
        </div>
    </div>
    
</div>

<!-- Scripts -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
    let currentDays = 90;
    let charts = {};
    
    async function loadMetrics() {
        // KPI Cards
        const metrics = await fetch(`/api/v1/metrics/summary?days=${currentDays}`)
            .then(r => r.json());
        
        const kpiHtml = `
            <div class="col-md-3">
                <div class="card border-left-primary">
                    <div class="card-body">
                        <h6>Total Profit</h6>
                        <h3>R$ ${metrics.total_profit.toFixed(2)}</h3>
                        <small class="text-${metrics.profit_delta_percent >= 0 ? 'success' : 'danger'}">
                            ${metrics.profit_delta_percent >= 0 ? '↑' : '↓'} ${Math.abs(metrics.profit_delta_percent)}%
                        </small>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card border-left-success">
                    <div class="card-body">
                        <h6>Average ROI</h6>
                        <h3>${metrics.avg_roi}%</h3>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card border-left-info">
                    <div class="card-body">
                        <h6>Win Rate</h6>
                        <h3>${metrics.win_rate}%</h3>
                        <small>${metrics.winning_bets} / ${metrics.total_bets}</small>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card border-left-warning">
                    <div class="card-body">
                        <h6>Total Bets</h6>
                        <h3>${metrics.total_bets}</h3>
                        <small>Period: ${currentDays}d</small>
                    </div>
                </div>
            </div>
        `;
        
        document.getElementById('kpi-cards').innerHTML = kpiHtml;
        
        // Charts
        await loadProfitChart();
        await loadRoiHistogram();
        await loadSportBreakdown();
        await loadModelPerformance();
    }
    
    async function loadProfitChart() {
        const data = await fetch(`/api/v1/analytics/profit-trend?days=${currentDays}`)
            .then(r => r.json());
        
        const ctx = document.getElementById('profit-chart').getContext('2d');
        
        if (charts.profit) charts.profit.destroy();
        
        charts.profit = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.map(d => d.date),
                datasets: [
                    {
                        label: 'Daily Profit',
                        data: data.map(d => d.profit),
                        borderColor: '#36a64f',
                        backgroundColor: 'rgba(54, 166, 79, 0.1)',
                        tension: 0.4,
                        fill: true
                    },
                    {
                        label: 'Cumulative Profit',
                        data: data.map(d => d.cumulative_profit),
                        borderColor: '#f39c12',
                        borderDash: [5, 5],
                        yAxisID: 'y1',
                        tension: 0.4
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'top' }
                },
                scales: {
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        title: { display: true, text: 'Daily Profit (R$)' }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: { display: true, text: 'Cumulative (R$)' },
                        grid: { drawOnChartArea: false }
                    }
                }
            }
        });
    }
    
    async function loadRoiHistogram() {
        const data = await fetch(`/api/v1/analytics/roi-distribution?days=${currentDays}`)
            .then(r => r.json());
        
        const ctx = document.getElementById('roi-histogram').getContext('2d');
        
        if (charts.roi) charts.roi.destroy();
        
        charts.roi = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.map(d => d.range),
                datasets: [{
                    label: 'Number of Bets',
                    data: data.map(d => d.count),
                    backgroundColor: '#3498db'
                }]
            },
            options: {
                responsive: true,
                indexAxis: 'y',
                plugins: { legend: { display: false } }
            }
        });
    }
    
    // ... load other charts similarly
    
    // Period selector
    document.querySelectorAll('.period-selector').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            document.querySelectorAll('.period-selector').forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            currentDays = parseInt(e.target.dataset.days);
            await loadMetrics();
        });
    });
    
    // Initial load
    loadMetrics();
</script>
{% endblock %}
```

---

## 5. BETS TABLE PAGE

```html
<!-- templates/bets.html -->
{% extends "base.html" %}

{% block content %}
<div class="container-fluid p-4">
    <h1>📋 Apostas</h1>
    
    <!-- Filters -->
    <div class="row mb-4">
        <div class="col-lg-3">
            <label>Data Inicial</label>
            <input type="date" id="filter-start" class="form-control">
        </div>
        <div class="col-lg-3">
            <label>Data Final</label>
            <input type="date" id="filter-end" class="form-control">
        </div>
        <div class="col-lg-3">
            <label>Esporte</label>
            <select id="filter-sport" class="form-control">
                <option>Todos</option>
                <option>Football</option>
                <option>Basketball</option>
            </select>
        </div>
        <div class="col-lg-3">
            <label>Status</label>
            <select id="filter-status" class="form-control">
                <option>Todos</option>
                <option value="won">Won</option>
                <option value="lost">Lost</option>
                <option value="pending">Pending</option>
            </select>
        </div>
    </div>
    
    <!-- Table -->
    <div class="table-responsive">
        <table class="table table-hover" id="bets-table">
            <thead>
                <tr>
                    <th onclick="sortBy('timestamp')">Data 📅</th>
                    <th>Esporte</th>
                    <th>Casas</th>
                    <th onclick="sortBy('potential_profit')">Profit R$ 💰</th>
                    <th onclick="sortBy('roi')">ROI % 📈</th>
                    <th>Status</th>
                    <th>Modelo</th>
                    <th>Ações</th>
                </tr>
            </thead>
            <tbody id="bets-tbody">
                <!-- Loaded via JS -->
            </tbody>
        </table>
    </div>
    
    <!-- Pagination -->
    <nav id="pagination"></nav>
    
</div>

<script>
    async function loadBets() {
        const params = new URLSearchParams({
            page: currentPage,
            per_page: 20,
            start_date: document.getElementById('filter-start').value,
            end_date: document.getElementById('filter-end').value,
            sport: document.getElementById('filter-sport').value,
            status: document.getElementById('filter-status').value
        });
        
        const response = await fetch(`/api/v1/bets?${params}`)
            .then(r => r.json());
        
        // Render table...
    }
    
    // Search
    ['filter-start', 'filter-end', 'filter-sport', 'filter-status']
        .forEach(id => {
            document.getElementById(id).addEventListener('change', () => {
                currentPage = 1;
                loadBets();
            });
        });
    
    loadBets();
</script>
{% endblock %}
```

---

## 6. ADMIN PANEL

```html
<!-- templates/admin/backups.html -->
{% extends "base.html" %}

{% block content %}
<div class="container p-4">
    <h1>🛡️ Backup Management</h1>
    
    <!-- Status -->
    <div class="alert alert-info">
        <strong>Last Full Backup:</strong> {{ last_full }}
        <strong class="ms-3">Last Incremental:</strong> {{ last_incremental }}
    </div>
    
    <!-- Backup List -->
    <h3 class="mt-4">Full Backups</h3>
    <table class="table">
        <thead>
            <tr>
                <th>Date</th>
                <th>Size</th>
                <th>Checksum</th>
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            {% for backup in full_backups %}
            <tr>
                <td>{{ backup.date }}</td>
                <td>{{ backup.size_mb }} MB</td>
                <td><code>{{ backup.checksum[:16] }}...</code></td>
                <td>
                    <button class="btn btn-sm btn-primary restore-btn" data-path="{{ backup.path }}">
                        Restore
                    </button>
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    
</div>
{% endblock %}
```

---

## 7. CHECKLIST DE IMPLEMENTAÇÃO

- [ ] Setup Flask app + SQLAlchemy ORM
- [ ] Criar models (Bet, User, etc.)
- [ ] Implementar AnalyticsService
- [ ] API routes (get_summary, get_profit_trend, etc.)
- [ ] Base template + Bootstrap layout
- [ ] Dashboard page + KPI cards
- [ ] Profit chart (Chart.js)
- [ ] ROI histogram
- [ ] Sport breakdown
- [ ] Model performance comparison
- [ ] Bets table com filtros
- [ ] Admin panel backups
- [ ] Export functionality (CSV, PDF)
- [ ] Error handling + toasts
- [ ] Tests (unit + E2E)
- [ ] Performance optimization (caching)
- [ ] Mobile responsiveness
- [ ] Dark mode (optional)

---

**Status:** Architecture Complete & Ready for Implementation  
**Tech Stack:** Flask + SQLAlchemy + Chart.js + Bootstrap 5
