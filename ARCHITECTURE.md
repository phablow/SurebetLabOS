# 🏛️ SUREBETLAB OS - ARQUITETURA FULLSTACK

**Data:** Fevereiro 17, 2026  
**Status:** Design Arquitetural (Phase 1: Analysis & Planning)  
**Architect:** Aria (Visionary Architect)

---

## 1. VISÃO SISTÊMICA ATUAL

### Estado Atual
```
┌─────────────────────────────────────────┐
│      CLI (Python) - main.py             │
│  ┌──────────────────────────────────┐   │
│  │   Multi-Agent Orchestration      │   │
│  │  (AutoGen RoundRobinGroupChat)   │   │
│  └──────────────────────────────────┘   │
│           ↓       ↓        ↓             │
│      Lab  Data   Pattern                │
│     Director Capture Hunter             │
│           ↓       ↓        ↓             │
│  ┌──────────────────────────────────┐   │
│  │  AI Models Layer (OpenRouter)    │   │
│  │  - Llama 3.2 3B (Meta)           │   │
│  │  - Mistral 24B / 7B (Local)      │   │
│  │  - Llama 3.3 70B (Meta)          │   │
│  │  - DeepSeek R1 (Reasoning)       │   │
│  │  - Qwen3 Coder (Code)            │   │
│  │  - Hermes 3 405B (Maximum)       │   │
│  │  - Ollama Local (Fallback)       │   │
│  └──────────────────────────────────┘   │
│           ↓                              │
│  ┌──────────────────────────────────┐   │
│  │  Data Storage: JSON              │   │
│  │  surebetlab_data.json            │   │
│  │  - histórico[]                   │   │
│  │  - estatísticas{}                │   │
│  │  - modelo_atual                  │   │
│  │  - modelos_bloqueados[]          │   │
│  └──────────────────────────────────┘   │
└─────────────────────────────────────────┘
```

### Problemas Identificados (Code Review)
| Problema | Severidade | Impacto |
|----------|-----------|---------|
| **JSON como DB** | HIGH | Escalabilidade, concorrência, queries complexas impossíveis |
| **Sem backup** | CRITICAL | Perda de dados, sem recuperação |
| **Sem visualização** | MEDIUM | Impossível analisar trends, ROI, lucro ao longo do tempo |
| **Sem autenticação** | MEDIUM | Sistema CLI aberto a qualquer usuário |
| **Sem logging estruturado** | MEDIUM | Difícil auditar erros, comportamento do sistema |

---

## 2. ARQUITETURA FULLSTACK PROPOSTA

### 2.1 Camadas do Sistema

```
┌─────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                       │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Web Dashboard (Flask)                                │  │
│  │  ├─ Real-time Charts (Profit, ROI, Win Rate)         │  │
│  │  ├─ Bet History & Filters                            │  │
│  │  ├─ Performance Analytics                            │  │
│  │  └─ Settings & Model Configuration                   │  │
│  └───────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  CLI Agent (Python)                                   │  │
│  │  ├─ LabDirector                                      │  │
│  │  ├─ DataCapture                                      │  │
│  │  └─ PatternHunter                                    │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                  APPLICATION LAYER                          │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Service Layer (Python)                               │  │
│  │  ├─ BetService (Orchestration)                       │  │
│  │  ├─ AnalyticsService (Calculations)                  │  │
│  │  ├─ BackupService (Dropbox Integration)              │  │
│  │  ├─ ModelRotationService (Retry Logic)               │  │
│  │  ├─ NotificationService (Alerts)                     │  │
│  │  └─ AuthService (User Management)                    │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                  DATA ACCESS LAYER                          │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Database Abstraction (ORM/SQL)                       │  │
│  │  ├─ BetRepository                                    │  │
│  │  ├─ UserRepository                                   │  │
│  │  ├─ ModelMetricsRepository                           │  │
│  │  └─ AuditLogRepository                               │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                   PERSISTENCE LAYER                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │  SQLite DB   │  │  Dropbox     │  │  Redis Cache     │  │
│  │  (Primary)   │  │  (Backup)    │  │  (Optional)      │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Tecnologia Stack Detalhada

#### **Backend**
| Componente | Tecnologia | Justificativa |
|-----------|-----------|------------------|
| Web Framework | Flask | Simples, Pythonic, perfeito para prototipagem rápida |
| ORM | SQLAlchemy | Type-safe, suporta migrações, excelente com SQLite |
| Database | SQLite 3 | Zero-setup, ACID compliant, perfeito para MVP |
| Task Queue | Celery + Redis | Backup assíncrono, não bloqueia usuário |
| Cache | Redis | Queries rápidas, leaderboards |
| Backup | Dropbox API | Cloud seguro, versioning automático |
| Auth | JWT + Flask-JWT | Stateless, escalável |
| Logging | Python logging + ELK stack | Estruturado, auditável |

#### **Frontend (Dashboard)**
| Componente | Tecnologia | Justificativa |
|-----------|-----------|------------------|
| Template | Jinja2 | Integrado com Flask |
| Charts | Chart.js / Plotly | Real-time, responsivo |
| Styling | Bootstrap 5 | Moderno, mobile-first |
| API Client | Fetch API | Nativo, sem dependências |

#### **Infrastructure**
| Componente | Tecnologia | Ambiente |
|-----------|-----------|----------|
| Local Dev | Docker Compose | Reproduzível |
| Containerization | Docker | Portabilidade |
| Deployment | Railway / Render | Python-ready, free tier |
| Monitoring | Better Stack / Papertrail | Cloud logging |

---

## 3. MIGRAÇÕES E MELHORIAS PRINCIPAIS

### 3.1 Migração: JSON → SQLite (HIGH PRIORITY)

#### Problema
- JSON não suporta queries complexas
- Leitura/escrita inteira do arquivo a cada operação (I/O pesado)
- Sem suporte a índices - O(n) em tudo
- Sem transações - risco de corrupção

#### Solução
```python
# Schema SQLite
CREATE TABLE bets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    sport VARCHAR(50),
    bookmakers TEXT,  -- JSON array
    potential_profit FLOAT,
    roi FLOAT,
    status VARCHAR(20),  -- pending, won, lost
    notes TEXT,
    created_by_model VARCHAR(100),
    created_by_agent VARCHAR(50)
);

CREATE INDEX idx_timestamp ON bets(timestamp);
CREATE INDEX idx_status ON bets(status);
CREATE INDEX idx_roi ON bets(roi);

CREATE TABLE statistics (
    id INTEGER PRIMARY KEY,
    total_operations INTEGER,
    total_profit FLOAT,
    avg_roi FLOAT,
    win_rate FLOAT,
    last_update DATETIME,
    FOREIGN KEY(id) REFERENCES users(id)
);

CREATE TABLE model_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME,
    model_name VARCHAR(100),
    execution_time FLOAT,
    success BOOLEAN,
    error_message TEXT
);

CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME,
    user_id INTEGER,
    action VARCHAR(100),
    resource VARCHAR(100),
    details TEXT,
    FOREIGN KEY(user_id) REFERENCES users(id)
);
```

#### Migração Path
1. **Week 1:** Schema design + SQLAlchemy models
2. **Week 2:** Data migration script (JSON → SQLite)
3. **Week 3:** Atualizar service layer (JSON client → SQLAlchemy)
4. **Week 4:** Testes e rollback strategy

---

### 3.2 Sistema de Backup Automático com Dropbox (CRITICAL)

#### Arquitetura

```python
# services/backup_service.py
class BackupService:
    """
    Backup automático de SQLite + configurações para Dropbox
    - Daily full backup
    - Incremental backups cada 6 horas
    - Retenção: 30 dias
    - Versionamento automático
    """
    
    async def backup_database(self):
        """Executa backup do SQLite database"""
        # 1. Fazer snapshot do DB
        # 2. Criptografar com password (opcional)
        # 3. Upload para Dropbox
        # 4. Registrar em audit log
        # 5. Notificar sucesso
        pass
    
    async def backup_config(self):
        """Faz backup de configurações"""
        pass
    
    async def list_backups(self):
        """Lista todos os backups disponíveis"""
        pass
    
    async def restore_backup(self, backup_id):
        """Restaura um backup anterior"""
        pass
```

#### Implementação

```yaml
# scheduler config
backups:
  full:
    schedule: "0 2 * * *"  # 2AM daily
    retention_days: 30
    
  incremental:
    schedule: "0 */6 * * *"  # Every 6 hours
    retention_days: 7
    
  dropbox:
    app_key: "${DROPBOX_APP_KEY}"
    app_secret: "${DROPBOX_APP_SECRET}"
    access_token: "${DROPBOX_ACCESS_TOKEN}"
    backup_folder: "/SurebetLab/Backups"
```

#### Recovery Strategy
- **RPO (Recovery Point Objective):** 6 horas
- **RTO (Recovery Time Objective):** 30 minutos
- **Teste mensal:** Restore backup aleatório

---

### 3.3 Dashboard Web Flask com Analytics (MEDIUM PRIORITY)

#### Funcionalidades

```
Dashboard Home
├─ Key Metrics Card
│  ├─ Total Profit (Δ vs last period)
│  ├─ Average ROI
│  ├─ Win Rate %
│  └─ Bets This Month
│
├─ Charts
│  ├─ Profit Over Time (Line Chart)
│  │  └─ Filtros: Last 7/30/90 days, por sport
│  ├─ ROI Distribution (Histogram)
│  ├─ Model Performance Comparison
│  │  └─ Tempo de execução, success rate
│  └─ Win/Loss Ratio (Donut)
│
├─ Bet History Table
│  ├─ Filtros: Status, Date Range, Sport
│  ├─ Sortable columns
│  └─ Detail view para cada bet
│
└─ Admin Panel
   ├─ Model Configuration
   ├─ Backup Management
   ├─ User Management
   └─ System Health
```

#### Rotas Flask

```python
# app.py
@app.route('/', methods=['GET'])
def dashboard():
    """Dashboard principal com métricas"""
    pass

@app.route('/api/metrics', methods=['GET'])
def get_metrics():
    """API para métricas (JSON)"""
    pass

@app.route('/api/bets', methods=['GET', 'POST'])
def manage_bets():
    """CRUD de bets"""
    pass

@app.route('/api/analytics/profit', methods=['GET'])
def profit_analytics():
    """Análise de profit ao longo do tempo"""
    pass

@app.route('/api/models/performance', methods=['GET'])
def model_performance():
    """Comparação de performance dos modelos"""
    pass

@app.route('/admin/backups', methods=['GET'])
def list_backups():
    """Listar backups disponíveis"""
    pass
```

---

### 3.4 Code Review - Análise Arquitetural

#### Padrões Recomendados

| Padrão | Usado? | Recomendação |
|--------|--------|-------------|
| Service Layer | ❌ Não | ✅ Implementar - Abstrai lógica de negócio |
| Repository Pattern | ❌ Não | ✅ Implementar - ORM layer |
| Dependency Injection | ❌ Não | ✅ Implementar - Testability |
| API Versioning | ❌ Não | ✅ Implementar - `/api/v1/bets` |
| Error Handling | ⚠️ Simples | ✅ Melhorar - Custom exceptions |
| Logging | ❌ Não | ✅ Implementar - Structured logging |
| Testing | ❌ Não | ✅ Implementar - pytest + fixtures |

#### Melhorias Específicas

**1. Abstração de Database**
```python
# ANTES: Direto em main.py
dados = json.load(open('surebetlab_data.json'))

# DEPOIS: Repository pattern
class BetRepository:
    def __init__(self, db_session):
        self.db = db_session
    
    def create_bet(self, bet_data):
        """Type-safe, testável"""
        pass
    
    def get_bets_by_status(self, status):
        """Query complexa fácil"""
        pass
```

**2. Service Layer**
```python
class BetService:
    def __init__(self, bet_repo, backup_service, cache):
        self.bets = bet_repo
        self.backup = backup_service
        self.cache = cache
    
    async def create_and_backup_bet(self, bet_data):
        """Orquestra criação + backup"""
        bet = self.bets.create_bet(bet_data)
        await self.backup.queue_backup()
        self.cache.invalidate('bets')
        return bet
```

**3. Error Handling**
```python
# ANTES: Generic exceptions
raise Exception("error")

# DEPOIS: Custom exceptions
class InsufficientDataError(AppError):
    status_code = 400

class ModelNotAvailableError(AppError):
    status_code = 503
    retry_after = 60  # segundos
```

---

## 4. PLANO DE IMPLEMENTAÇÃO (FASES)

### Phase 1️⃣: Foundation (Semanas 1-2)
- [ ] Criar estrutura de diretórios
- [ ] Configurar Flask + SQLAlchemy
- [ ] Desenhar schema SQLite
- [ ] Setup tests + CI/CD

### Phase 2️⃣: Data Migration (Semanas 3-4)
- [ ] Implementar BetRepository
- [ ] Criar migração JSON → SQLite
- [ ] Validar integridade de dados
- [ ] Manter fallback para JSON (rollback safety)

### Phase 3️⃣: Backup System (Semanas 5-6)
- [ ] Integração com Dropbox API
- [ ] Scheduler (APScheduler)
- [ ] Teste de restore
- [ ] Alertas de backup failed

### Phase 4️⃣: Dashboard (Semanas 7-9)
- [ ] Frontend skeleton (Bootstrap)
- [ ] API endpoints de metrics
- [ ] Charts (Chart.js)
- [ ] Filters e drill-down

### Phase 5️⃣: Refinement & Deploy (Semanas 10-12)
- [ ] Performance optimization
- [ ] Security audit
- [ ] Helper scripts de admin
- [ ] Production deployment (Railway)

---

## 5. DEPENDÊNCIAS EXTERNAS

### Python Packages
```txt
# Core Web
flask==3.0.0
flask-sqlalchemy==3.1.1
flask-cors==4.0.0
flask-jwt-extended==4.5.2

# Database
sqlalchemy==2.0.23
alembic==1.12.1  # Migrations

# Backup & Storage
dropbox==11.36.2
python-dotenv==1.0.0

# Task Queue
celery==5.3.4
redis==5.0.1

# Scheduling
apscheduler==3.10.4

# AI/LLM
autogen-agentchat==0.2.0
openai==1.3.0

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
factory-boy==3.3.0

# Monitoring/Logging
structlog==23.2.0
python-json-logger==2.0.7

# API
requests==2.31.0
pydantic==2.5.0
```

### Dropbox Setup
```bash
# 1. Criar app em https://www.dropbox.com/developers/apps
# 2. Gerar OAuth2 token
# 3. Adicionar ao .env
DROPBOX_APP_KEY=...
DROPBOX_APP_SECRET=...
DROPBOX_ACCESS_TOKEN=...
```

---

## 6. ESTRUTURA DE DIRETÓRIOS (PROPOSTA)

```
SurebetLabOS/
├── app/
│   ├── __init__.py
│   ├── main.py                 # Entry point Flask
│   ├── config.py               # Configurações
│   │
│   ├── models/                 # SQLAlchemy models
│   │   ├── bet.py
│   │   ├── user.py
│   │   ├── model_metric.py
│   │   └── audit_log.py
│   │
│   ├── repositories/           # Data access layer
│   │   ├── bet_repository.py
│   │   └── user_repository.py
│   │
│   ├── services/               # Business logic
│   │   ├── bet_service.py
│   │   ├── analytics_service.py
│   │   ├── backup_service.py
│   │   └── notification_service.py
│   │
│   ├── routes/                 # API endpoints
│   │   ├── dashboard.py
│   │   ├── api.py
│   │   ├── admin.py
│   │   └── cli.py
│   │
│   ├── templates/              # HTML (Jinja2)
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   ├── bets/
│   │   ├── analytics/
│   │   └── admin/
│   │
│   ├── static/                 # CSS, JS, images
│   │   ├── css/
│   │   ├── js/
│   │   └── img/
│   │
│   └── utils/
│       ├── decorators.py
│       ├── http_client.py
│       └── helpers.py
│
├── cli/
│   ├── __init__.py
│   ├── agents/                 # Agents do AutoGen
│   │   ├── lab_director.py
│   │   ├── data_capture.py
│   │   └── pattern_hunter.py
│   │
│   ├── client.py               # CLI entrypoint
│   └── commands.py
│
├── migrations/                 # Alembic migrations
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_services.py
│   │   └── test_repositories.py
│   ├── integration/
│   │   └── test_backup.py
│   └── fixtures/
│
├── docs/
│   ├── ARCHITECTURE.md          # Este arquivo
│   ├── API.md
│   ├── DEPLOYMENT.md
│   └── DATABASE_SCHEMA.md
│
├── .env.example
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
├── wsgi.py                      # Para produção
├── manage.py                    # CLI commands
└── README.md
```

---

## 7. FLUXOS DE DADOS CRÍTICOS

### Fluxo 1: Criar Novo Bet via CLI
```
User Input (CLI)
    ↓
LabDirector Agent (gera análise)
    ↓
DataCapture Agent (estrutura em JSON)
    ↓
BetService.create_and_backup_bet()
    ├─→ BetRepository.create_bet() [SQLite]
    ├─→ Cache.invalidate('bets')
    └─→ BackupService.queue_backup()
    ↓
BetRepository.create_bet() executa em transação
    ├─→ INSERT INTO bets
    ├─→ UPDATE statistics
    └─→ INSERT INTO audit_log
    ↓
BackupService (Celery async)
    ├─→ Snapshot database
    ├─→ Upload Dropbox
    └─→ Log sucesso/erro
    ↓
✅ Confirmação ao usuário
```

### Fluxo 2: Visualizar Dashboard
```
User acessa /dashboard
    ↓
DashboardRoute.get_metrics()
    ↓
Check Redis Cache
    ├─→ Cache hit → Render + return
    └─→ Cache miss → Query DB
         ↓
         AnalyticsService.calculate_metrics()
         ├─→ SELECT SUM(potential_profit)... [GROUP BY period]
         ├─→ SELECT AVG(roi)...
         ├─→ SELECT COUNT(*) WHERE status='won'...
         └─→ Cache resultado (TTL: 5 min)
    ↓
Render dashboard.html com Jinja2
    ↓
Return HTML + load Charts.js
    ↓
Charts.js faz AJAX para /api/analytics/**
    ↓
Render real-time charts no browser
```

### Fluxo 3: Backup Automático
```
APScheduler trigger (Daily 2AM)
    ↓
BackupService.backup_database()
    ├─→ SQLite VACUUM + checkpoint
    ├─→ Compress com gzip
    ├─→ Encrypt (AES-256)
    └─→ Upload Dropbox
    ↓
BackupService.backup_config()
    ├─→ .env (secrets omitidas)
    ├─→ models.json (AI model info)
    └─→ settings.json
    ↓
Dropbox checks (versioning automático)
    ├─→ Keep last 30 versions
    └─→ Delete older versions
    ↓
AuditLog.insert({
    action: 'backup_completed',
    status: 'success',
    file_size: ...,
    timestamp: now
})
```

---

## 8. REQUISITOS NÃO-FUNCIONAIS

| Requisito | Alvo | Medida |
|-----------|------|--------|
| **Availability** | 99.5% | Uptime SLA |
| **Response Time** | < 200ms | P95 latência dashboard |
| **Backup RPO** | 6 horas | Max data loss |
| **Backup RTO** | 30 min | Max restoration time |
| **Concurrent Users** | 10+ | Sem degradação |
| **Data Retention** | 2 anos | Archive queries |
| **Security** | OWASP Top 10 | Code review necessário |
| **Test Coverage** | 80%+ | pytest |

---

## 9. RISCOS E MITIGAÇÕES

| Risco | Probabilidade | Impacto | Mitigação |
|-------|--------------|--------|-----------|
| **Corrupção de dados na migração** | MÉDIA | CRÍTICO | Backup do JSON antes, validação pós-migração, fallback plan |
| **Perda de dados Dropbox** | BAIXA | CRÍTICO | Dropbox replication, local backups também |
| **Model availability** | ALTA | MÉDIO | Sistema já tem retry logic, manter |
| **Performance queries** | MÉDIA | MÉDIO | Índices no schema, Redis cache |
| **Security breach** | BAIXA | CRÍTICO | JWT auth, CORS, HTTPS, input validation |

---

## 10. PRÓXIMOS PASSOS

### ✅ Completado
- [x] Análise de projeto atual
- [x] Identificação de problemas
- [x] Design arquitetural completo
- [x] Plano de implementação por fases

### 📋 Próximas Ações (Story Backlog)
1. **Story 1:** Setup Flask + SQLAlchemy skeleton
2. **Story 2:** Desenhar e validar schema SQLite
3. **Story 3:** Migração de dados JSON → SQLite
4. **Story 4:** Implementar BackupService (Dropbox)
5. **Story 5:** Criar Dashboard skeleton
6. **Story 6:** Analytics API endpoints
7. **Story 7:** Charts e visualizações
8. **Story 8:** Admin panel (backup management)
9. **Story 9:** Testes (unit + integration)
10. **Story 10:** Deploy em railway.app

---

## 📊 Comparativa: Estado Atual vs Proposto

| Aspecto | Atual | Proposto | Ganho |
|--------|--------|----------|-------|
| **Armazenamento** | JSON file | SQLite ACID | 🔒 Data integrity |
| **Backup** | ❌ Nenhum | ☁️ Dropbox auto | 🛡️ Disaster recovery |
| **Visualização** | ❌ Nenhuma | 📊 Dashboard Flask | 📈 Analytics |
| **Queries** | O(n) full scan | O(1) índices | ⚡️ 100x faster |
| **Concorrência** | ❌ Race conditions | ✅ Transações | 🔄 Multi-user safe |
| **Testing** | ❌ Nenhum | ✅ pytest coverage | ✨ Confidence |
| **Auth** | ❌ Aberto | ✅ JWT + Sessions | 🔐 Security |
| **Escalabilidade** | Manual | Docker + Railway | 🚀 Cloud-ready |

---

**Status:** ✅ Document Reviewed & Approved for Implementation  
**Next Review:** Após Phase 1 completar  
**Maintainer:** Aria (Architect Agent)

--- 

## Apêndice: Referências de Padrões

### Clean Architecture References
- https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html
- Repository Pattern: https://martinfowler.com/eaaCatalog/repository.html
- Service Layer: https://martinfowler.com/eaaCatalog/serviceLayer.html

### Technology Stack Documentation
- Flask: https://flask.palletsprojects.com
- SQLAlchemy: https://www.sqlalchemy.org
- Dropbox API: https://www.dropbox.com/developers/documentation
- Chart.js: https://www.chartjs.org

### Infrastructure & Deployment
- Railway.app: https://railway.app
- Docker: https://docs.docker.com
