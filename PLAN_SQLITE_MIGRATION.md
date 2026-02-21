# 📋 PLANO: Implementação de SQLite Database

**Epic:** Substituir JSON por SQLite3 com transações e indices  
**Prioridade:** ALTA  
**Estimativa:** 4 semanas  
**Owner:** @architect (design) + @dev (implementation)

---

## 1. VISÃO DO PROBLEMA

### Limitações JSON Atual
```python
# ❌ PROBLEMA 1: Sem índices
dados = json.load(open('surebetlab_data.json'))
bets = [b for b in dados['historico'] if b['status'] == 'won']  # O(n) scan!

# ❌ PROBLEMA 2: Sem transações
dados['historico'].append(nova_aposta)
dados['estatisticas']['total_operacoes'] += 1
# Se falhar entre esses dois passos → corrupted state

# ❌ PROBLEMA 3: Leitura fila inteira
arquivo = open('surebetlab_data.json', 'r')  # 10MB de histórico?
dados = json.load(arquivo)  # Load inteiro na memória

# ❌ PROBLEMA 4: Sem queries complexas
# Impossible: "Profit por esporte nos últimos 7 dias agrupado por modelo"
```

### Benefícios SQLite
| Benefício | Impacto |
|-----------|--------|
| **Índices** | Queries O(log n) em vez de O(n) |
| **Transações** | ACID guarantees, sem corrupção |
| **Lazy loading** | Apenas dados solicitados carregados |
| **Constraints** | NOT NULL, FOREIGN KEY, CHECK |
| **Views** | Queries reutilizáveis |
| **Triggers** | Audit automático |

---

## 2. SCHEMA DATABASE

### Tables & Relationships

```sql
-- ========== TABLES ==========

-- Usuários (para multi-user no futuro)
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Agora sim – Apostas (replaced JSON historico)
CREATE TABLE bets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    
    -- Dados da aposta
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    sport VARCHAR(50) NOT NULL,  -- 'football', 'basketball'
    bookmakers TEXT NOT NULL,  -- JSON array: [{'name': 'bet365', 'odd': 2.5}]
    potential_profit FLOAT NOT NULL,
    
    -- Resultado
    roi FLOAT,  -- NULL até confirmação
    status VARCHAR(20) DEFAULT 'pending',  -- pending, won, lost, cancelled
    
    -- Rastreamento
    created_by_model VARCHAR(100),  -- Qual modelo sugeriu
    created_by_agent VARCHAR(50),   -- LabDirector / PatternHunter
    notes TEXT,
    
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Índices para performance
CREATE INDEX idx_bets_user_timestamp ON bets(user_id, timestamp DESC);
CREATE INDEX idx_bets_status ON bets(status);
CREATE INDEX idx_bets_roi ON bets(roi);
CREATE INDEX idx_bets_sport ON bets(sport);
CREATE INDEX idx_bets_created_by_model ON bets(created_by_model);

-- Estatísticas por usuário (desnormalizado para performance)
CREATE TABLE statistics (
    id INTEGER PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL,
    
    total_operations INTEGER DEFAULT 0,
    total_profit FLOAT DEFAULT 0.0,
    avg_roi FLOAT DEFAULT 0.0,
    win_rate FLOAT DEFAULT 0.0,  -- % de bets ganhas
    total_bets INTEGER DEFAULT 0,
    winning_bets INTEGER DEFAULT 0,
    
    last_update DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Métricas dos modelos (para otimizar seleção)
CREATE TABLE model_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    model_name VARCHAR(100),  -- 'meta-llama/llama-3.2-3b'
    model_display VARCHAR(100),  -- 'Llama 3.2 3B'
    
    execution_time_seconds FLOAT,
    success BOOLEAN,
    error_message TEXT,
    
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_model_metrics_user_timestamp 
  ON model_metrics(user_id, timestamp DESC);

-- Log de auditoria (compliance + debugging)
CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    action VARCHAR(100),  -- 'bet_created', 'backup_started', 'model_changed'
    resource VARCHAR(100),  -- 'bet', 'backup', 'model'
    resource_id INTEGER,
    
    details TEXT,  -- JSON com informações adicionais
    ip_address VARCHAR(45),
    user_agent TEXT,
    
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX idx_audit_log_user_timestamp 
  ON audit_log(user_id, timestamp DESC);

-- ========== VIEWS ==========

-- View: Bets ganhas por esporte
CREATE VIEW v_winning_bets_by_sport AS
SELECT 
    sport,
    COUNT(*) as bets_count,
    SUM(potential_profit) as total_profit,
    AVG(roi) as avg_roi
FROM bets
WHERE status = 'won'
GROUP BY sport;

-- View: Performance por modelo
CREATE VIEW v_model_performance AS
SELECT 
    model_display,
    COUNT(*) as total_calls,
    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_calls,
    AVG(execution_time_seconds) as avg_execution_time,
    CAST(SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) AS FLOAT) 
      / COUNT(*) as success_rate
FROM model_metrics
GROUP BY model_display;

-- ========== TRIGGERS ==========

-- Trigger: UPDATE statistics quando inserir bet
CREATE TRIGGER tr_update_stats_on_new_bet
AFTER INSERT ON bets
FOR EACH ROW
BEGIN
    UPDATE statistics 
    SET total_operations = total_operations + 1,
        last_update = CURRENT_TIMESTAMP
    WHERE user_id = NEW.user_id;
END;

-- Trigger: Atualizar ROI quando resultado confirmado
CREATE TRIGGER tr_update_roi_on_result
AFTER UPDATE OF status ON bets
FOR EACH ROW
WHEN NEW.status IN ('won', 'lost')
BEGIN
    UPDATE statistics 
    SET 
        total_bets = total_bets + 1,
        winning_bets = winning_bets + (CASE WHEN NEW.status = 'won' THEN 1 ELSE 0 END),
        win_rate = CAST(winning_bets + (CASE WHEN NEW.status = 'won' THEN 1 ELSE 0 END) AS FLOAT) 
                   / (total_bets + 1),
        last_update = CURRENT_TIMESTAMP
    WHERE user_id = NEW.user_id;
END;

-- Trigger: INSERT audit log na operação
CREATE TRIGGER tr_audit_bet_insert
AFTER INSERT ON bets
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (user_id, action, resource, resource_id, details)
    VALUES (
        NEW.user_id,
        'bet_created',
        'bet',
        NEW.id,
        json_object('sport', NEW.sport, 'profit', NEW.potential_profit)
    );
END;
```

---

## 3. MIGRAÇÃO: JSON → SQLite

### Strategy: Safe Two-Phase Migration

#### **Phase 1: Parallel Running (Week 3)**

```python
# config.py
class Config:
    DB_URL = 'sqlite:///surebetlab.db'
    
class MigrationConfig:
    # Escrever em ambos JSON e SQLite
    DUAL_WRITE = True
    # Ler de JSON (master), mas validar contra SQLite
    PRIMARY_READ = 'json'
    SYNC_READ = 'sqlite'
```

#### **Script de Migração (migration_json_to_sqlite.py)**

```python
#!/usr/bin/env python3
"""
Migra dados históricos de JSON para SQLite
Com validação e rollback safety
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

class JSONToSQLiteMigrator:
    def __init__(self, json_file: str, db_file: str, user_id: int = 1):
        self.json_file = json_file
        self.db_file = db_file
        self.user_id = user_id
        self.log = []
    
    def backup_json(self):
        """Criar backup do JSON antes"""
        backup_path = f"{self.json_file}.backup.{datetime.now().isoformat()}"
        import shutil
        shutil.copy(self.json_file, backup_path)
        self.log.append(f"✅ JSON backed up to {backup_path}")
        return backup_path
    
    def load_json_data(self):
        """Carregar dados do JSON"""
        with open(self.json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.log.append(f"✅ JSON loaded: {len(data['historico'])} bets")
        return data
    
    def migrate_bets(self, conn, historico: list):
        """Migrar array de bets para SQLite"""
        cursor = conn.cursor()
        
        for bet in historico:
            try:
                # Garantir formato
                bookmakers = bet.get('bookmakers', [])
                if isinstance(bookmakers, str):
                    bookmakers = json.loads(bookmakers)
                
                cursor.execute('''
                    INSERT INTO bets 
                    (user_id, timestamp, sport, bookmakers, 
                     potential_profit, roi, status, 
                     created_by_model, created_by_agent, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    self.user_id,
                    bet.get('timestamp', datetime.now().isoformat()),
                    bet.get('sport', 'unknown'),
                    json.dumps(bookmakers),
                    float(bet.get('potential_profit', 0)),
                    bet.get('roi'),
                    bet.get('status', 'pending'),
                    bet.get('created_by_model'),
                    bet.get('created_by_agent'),
                    bet.get('notes')
                ))
            except Exception as e:
                self.log.append(f"❌ Error migrating bet: {e}")
                raise
        
        conn.commit()
        self.log.append(f"✅ {len(historico)} bets migrated")
    
    def migrate_statistics(self, conn, stats: dict):
        """Migrar estatísticas"""
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO statistics 
            (user_id, total_operations, total_profit, avg_roi)
            VALUES (?, ?, ?, ?)
        ''', (
            self.user_id,
            stats.get('total_operacoes', 0),
            stats.get('lucro_total', 0.0),
            stats.get('roi_medio', 0.0)
        ))
        
        conn.commit()
        self.log.append(f"✅ Statistics migrated")
    
    def validate_migration(self, conn, json_data):
        """Validar integridade da migração"""
        cursor = conn.cursor()
        
        # Validação 1: Contagem
        cursor.execute('SELECT COUNT(*) FROM bets WHERE user_id = ?', (self.user_id,))
        db_count = cursor.fetchone()[0]
        json_count = len(json_data['historico'])
        
        if db_count != json_count:
            raise AssertionError(
                f"Count mismatch: JSON={json_count}, DB={db_count}"
            )
        
        self.log.append(f"✅ Count validation passed: {db_count} == {json_count}")
        
        # Validação 2: Somas
        cursor.execute(
            'SELECT SUM(potential_profit) FROM bets WHERE user_id = ?',
            (self.user_id,)
        )
        db_total = cursor.fetchone()[0] or 0
        json_total = json_data['estatisticas'].get('lucro_total', 0)
        
        if abs(db_total - json_total) > 0.01:  # Allow floating point tolerance
            raise AssertionError(
                f"Sum mismatch: JSON={json_total}, DB={db_total}"
            )
        
        self.log.append(f"✅ Sum validation passed: {db_total} == {json_total}")
    
    def migrate(self):
        """Executar migração completa"""
        # 1. Backup JSON
        backup_path = self.backup_json()
        
        # 2. Carregar dados
        json_data = self.load_json_data()
        
        # 3. Conectar ao SQLite
        conn = sqlite3.connect(self.db_file)
        
        try:
            # 4. Migrar dados
            self.migrate_bets(conn, json_data['historico'])
            self.migrate_statistics(conn, json_data['estatisticas'])
            
            # 5. Validar
            self.validate_migration(conn, json_data)
            
            self.log.append("✅ MIGRATION SUCCESSFUL")
            return True
            
        except Exception as e:
            self.log.append(f"❌ MIGRATION FAILED: {e}")
            conn.rollback()
            return False
        
        finally:
            conn.close()
    
    def print_report(self):
        print("\n" + "="*80)
        print("MIGRATION REPORT")
        print("="*80)
        for line in self.log:
            print(line)
        print("="*80 + "\n")

# Usage
if __name__ == '__main__':
    migrator = JSONToSQLiteMigrator(
        json_file='surebetlab_data.json',
        db_file='surebetlab.db',
        user_id=1
    )
    
    success = migrator.migrate()
    migrator.print_report()
    
    if not success:
        print("❌ Migração falhou. Backup em: surebetlab_data.json.backup.*")
        exit(1)
    
    print("✅ Pronto para Phase 2 (cutover)")
```

#### **Phase 2: Switch to SQLite (Week 4)**

```python
# config.py - UPDATE
class MigrationConfig:
    DUAL_WRITE = False
    PRIMARY_READ = 'sqlite'  # ✅ Agora SQLite é primary
    SYNC_READ = None
```

---

## 4. ENTITY-REPOSITORY PATTERN

### Model (models/bet.py)

```python
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Bet(Base):
    __tablename__ = 'bets'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    timestamp = Column(DateTime, default=datetime.utcnow)
    sport = Column(String(50), nullable=False)
    bookmakers = Column(String)  # JSON string
    potential_profit = Column(Float, nullable=False)
    roi = Column(Float)
    status = Column(String(20), default='pending')
    
    created_by_model = Column(String(100))
    created_by_agent = Column(String(50))
    notes = Column(String)
    
    def to_dict(self):
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat(),
            'sport': self.sport,
            'bookmakers': json.loads(self.bookmakers) if self.bookmakers else [],
            'potential_profit': self.potential_profit,
            'roi': self.roi,
            'status': self.status,
            'created_by_model': self.created_by_model,
            'created_by_agent': self.created_by_agent,
            'notes': self.notes
        }
```

### Repository (repositories/bet_repository.py)

```python
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from models.bet import Bet
from datetime import datetime, timedelta
from typing import List, Optional

class BetRepository:
    def __init__(self, db_session: Session):
        self.db = db_session
    
    def create_bet(self, user_id: int, sport: str, bookmakers: dict, 
                   potential_profit: float, **kwargs) -> Bet:
        """Criar nova aposta com validação"""
        bet = Bet(
            user_id=user_id,
            sport=sport,
            bookmakers=json.dumps(bookmakers),
            potential_profit=potential_profit,
            created_by_model=kwargs.get('created_by_model'),
            created_by_agent=kwargs.get('created_by_agent'),
            notes=kwargs.get('notes')
        )
        self.db.add(bet)
        self.db.commit()
        return bet
    
    def get_by_id(self, bet_id: int) -> Optional[Bet]:
        """Buscar por ID"""
        return self.db.query(Bet).filter(Bet.id == bet_id).first()
    
    def get_by_status(self, user_id: int, status: str) -> List[Bet]:
        """Buscar por status (índice: rápido!)**"""
        return self.db.query(Bet).filter(
            and_(Bet.user_id == user_id, Bet.status == status)
        ).all()
    
    def get_by_date_range(self, user_id: int, 
                         start_date: datetime, 
                         end_date: datetime) -> List[Bet]:
        """Buscar por período"""
        return self.db.query(Bet).filter(
            and_(
                Bet.user_id == user_id,
                Bet.timestamp >= start_date,
                Bet.timestamp <= end_date
            )
        ).order_by(desc(Bet.timestamp)).all()
    
    def get_last_n_days(self, user_id: int, days: int = 7) -> List[Bet]:
        """Últimos N dias"""
        start_date = datetime.utcnow() - timedelta(days=days)
        return self.get_by_date_range(user_id, start_date, datetime.utcnow())
    
    def update_result(self, bet_id: int, status: str, roi: Optional[float] = None):
        """Atualizar resultado da aposta"""
        bet = self.get_by_id(bet_id)
        if bet:
            bet.status = status
            bet.roi = roi
            self.db.commit()
            return bet
        return None
    
    def delete(self, bet_id: int):
        """Deletar aposta"""
        bet = self.get_by_id(bet_id)
        if bet:
            self.db.delete(bet)
            self.db.commit()
```

---

## 5. TIMELINE DE IMPLEMENTAÇÃO

| Semana | Task | Owner | Story |
|--------|------|-------|-------|
| **1-2** | Schema + SQLAlchemy models | @architect + @data-engineer | DB-001 |
| **3** | Migration script + validação | @dev | DB-002 |
| **3** | Dual-write (parallel) | @dev | DB-003 |
| **4** | Cutover para SQLite | @dev | DB-004 |
| **4** | Remove JSON fallback | @dev | DB-005 |

---

## 6. ROLLBACK PLAN

Se algo der errado no cutover:

```bash
# 1. Reverter para JSON
git checkout config.py  # DUAL_WRITE = False → PRIMARY_READ = 'json'

# 2. Restaurar backup
cp surebetlab_data.json.backup.* surebetlab_data.json

# 3. SQLite mantém histórico para análise post-mortem
sqlite3 surebetlab.db ".dump" > debug.sql
```

---

**Story Status:** Ready für Implementation  
**Owner:** @architect (design), @dev (implementation)
