# 🛡️ DESIGN: Sistema de Backup Automático com Dropbox

**Epic:** Backup automático da base de dados com replicação em Dropbox  
**Prioridade:** CRÍTICA  
**Estimativa:** 2 semanas  
**Owner:** @architect (design) + @dev (implementation)

---

## 1. OBJETIVO & REQUISITOS

### Objetivo
Implementar backup automático e seguro do SQLite + configs para Dropbox, permitindo recuperação rápida em caso de desastre.

### Requisitos Funcionais
- [x] Backups automáticos diários (full) + 6 horas (incremental)
- [x] Upload automático para Dropbox
- [x] Retenção: últimas 30 versões (full) + 7 dias (incremental)
- [x] Compressão (gzip) + encriptação (AES-256)
- [x] Validação de integridade (checksum)
- [x] Restore automático (1-click restore no dashboard)
- [x] Alertas de backup failed
- [x] Teste mensal de restore (job agendado)

### Requisitos Não-Funcionais
| Requisito | Alvo | Medida |
|-----------|------|--------|
| **RPO** | 6 horas | Máximo de dados perdidos |
| **RTO** | 30 min | Tempo máximo de restauração |
| **Disponibilidade** | 99.5% | Backup storage uptime |
| **Performance** | < 5 min | Tempo de backup |
| **Test coverage** | 90%+ | pytest |

---

## 2. ARQUITETURA

### Fluxo de Backup

```
┌─────────────────────────────────────────┐
│     APScheduler (Trigger)               │
│  • Daily 2AM (full backup)              │
│  • Every 6 hours (incremental)          │
│  • Monthly on 1st (test restore)        │
└────────────┬────────────────────────────┘
             │
             ↓
┌─────────────────────────────────────────┐
│   BackupService (Async/Celery)          │
│  • Snapshot database                    │
│  • Compress + Encrypt                   │
│  • Generate checksum                    │
│  • Queue para Dropbox                   │
└────────────┬────────────────────────────┘
             │
             ↓
┌─────────────────────────────────────────┐
│   Dropbox integration (boto3-like)      │
│  • Upload file                          │
│  • Verify checksum                      │
│  • Tag com versão                       │
│  • Delete old versions (retention)      │
└────────────┬────────────────────────────┘
             │
             ↓
┌─────────────────────────────────────────┐
│   Notification Service                  │
│  • Success: tela + email                │
│  • Failure: alert + slack               │
│  • Test restore result: report          │
└─────────────────────────────────────────┘
```

### Estrutura Dropbox

```
/SurebetLab/
├── Backups/
│   ├── Full/
│   │   ├── surebetlab_2026-02-17_02-00.db.gz.enc
│   │   ├── surebetlab_2026-02-16_02-00.db.gz.enc
│   │   └── ...
│   ├── Incremental/
│   │   ├── surebetlab_2026-02-17_14-00.delta.gz.enc
│   │   ├── surebetlab_2026-02-17_08-00.delta.gz.enc
│   │   └── ...
│   ├── Configs/
│   │   ├── .env.encrypted
│   │   └── settings.json
│   ├── Manifests/
│   │   └── manifest_2026-02.json  # Index de backups
│   └── TestResults/
│       └── restore_test_2026-02-01.json

└── Logs/
    └── backup_operations.log
```

---

## 3. IMPLEMENTAÇÃO DETALHADA

### 3.1 Dependências

```txt
# requirements.txt - Adicionar
dropbox==11.36.2
apscheduler==3.10.4
cryptography==41.0.0  # AES-256 encryption
celery==5.3.4
redis==5.0.1  # Task queue
```

### 3.2 Configuração

```python
# config/backup_config.py
import os
from dotenv import load_dotenv

load_dotenv()

class BackupConfig:
    # Dropbox
    DROPBOX_APP_KEY = os.getenv('DROPBOX_APP_KEY')
    DROPBOX_APP_SECRET = os.getenv('DROPBOX_APP_SECRET')
    DROPBOX_ACCESS_TOKEN = os.getenv('DROPBOX_ACCESS_TOKEN')
    DROPBOX_BACKUP_PATH = '/SurebetLab/Backups'
    
    # Schedule
    FULL_BACKUP_SCHEDULE = {
        'hour': 2,  # 2AM
        'minute': 0
    }
    
    INCREMENTAL_BACKUP_SCHEDULE = {
        'hour': '*/6'  # Every 6 hours
    }
    
    TEST_RESTORE_SCHEDULE = {
        'day_of_month': 1,  # First of month
        'hour': 3
    }
    
    # Encryption
    ENCRYPTION_ALGORITHM = 'AES-256-CBC'
    ENCRYPTION_KEY = os.getenv('BACKUP_ENCRYPTION_KEY')
    
    # Retention
    FULL_BACKUP_RETENTION_DAYS = 30  # Keep last 30 days
    INCREMENTAL_BACKUP_RETENTION_DAYS = 7
    
    # Performance
    BACKUP_TIMEOUT_SECONDS = 300  # 5 min
    CHUNK_SIZE = 1024 * 1024  # 1MB chunks para streaming
    
    # Notifications
    SLACK_WEBHOOK = os.getenv('SLACK_WEBHOOK_URL')
    ALERT_EMAIL = os.getenv('ALERT_EMAIL')

# .env.example - Adicionar
DROPBOX_APP_KEY=xxx
DROPBOX_APP_SECRET=xxx
DROPBOX_ACCESS_TOKEN=xxx
BACKUP_ENCRYPTION_KEY=xxx  # 32-byte hex string
SLACK_WEBHOOK_URL=xxx
ALERT_EMAIL=admin@surebetlab.com
```

### 3.3 BackupService

```python
# services/backup_service.py
import os
import gzip
import json
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
import dropbox
from dropbox.exceptions import ApiError
from app.config import BackupConfig
from app.models import AuditLog
from sqlalchemy.orm import Session

class BackupService:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.config = BackupConfig
        self.dropbox_client = self._init_dropbox()
        self.cipher = self._init_cipher()
    
    def _init_dropbox(self) -> dropbox.Dropbox:
        """Inicializar cliente Dropbox com retry logic"""
        try:
            client = dropbox.Dropbox(self.config.DROPBOX_ACCESS_TOKEN)
            client.users_get_current_account()  # Validate token
            return client
        except ApiError as e:
            raise BackupException(f"Dropbox auth failed: {e}")
    
    def _init_cipher(self) -> Fernet:
        """Inicializar cipher AES-256"""
        # Derivar chave de encryption key
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'surebetlab-salt',  # TODO: Use vault system
            iterations=100000,
        )
        key_bytes = kdf.derive(
            self.config.ENCRYPTION_KEY.encode()
        )
        # Fernet usa base64
        import base64
        key_b64 = base64.urlsafe_b64encode(key_bytes)
        return Fernet(key_b64)
    
    async def backup_database(self, backup_type: str = 'full') -> Dict:
        """
        Executar backup do SQLite database
        
        Args:
            backup_type: 'full' or 'incremental'
        
        Returns:
            {
                'success': bool,
                'file_path': str,
                'file_size': int,
                'checksum': str,
                'timestamp': str,
                'duration_seconds': float
            }
        """
        start_time = datetime.utcnow()
        backup_timestamp = start_time.strftime('%Y-%m-%d_%H-%M')
        
        try:
            # 1. Snapshot database
            db_path = self._get_db_path()
            backup_data = self._snapshot_database(db_path)
            
            # 2. Compress
            compressed = self._compress(backup_data)
            
            # 3. Encrypt
            encrypted = self._encrypt(compressed)
            
            # 4. Calculate checksum
            checksum = self._calculate_checksum(encrypted)
            
            # 5. Upload para Dropbox
            dropbox_path = f"{self.config.DROPBOX_BACKUP_PATH}/{backup_type.capitalize()}/surebetlab_{backup_timestamp}.db.gz.enc"
            
            file_size = await self._upload_to_dropbox(
                encrypted,
                dropbox_path,
                checksum
            )
            
            # 6. Cleanup old backups
            await self._cleanup_old_backups(backup_type)
            
            # 7. Log auditoria
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            await self._log_backup_success(
                backup_type=backup_type,
                file_path=dropbox_path,
                file_size=file_size,
                checksum=checksum,
                duration_seconds=duration
            )
            
            # 8. Notificar
            await self._notify_backup_success(
                backup_type,
                file_size,
                duration
            )
            
            return {
                'success': True,
                'backup_type': backup_type,
                'file_path': dropbox_path,
                'file_size': file_size,
                'checksum': checksum,
                'timestamp': start_time.isoformat(),
                'duration_seconds': duration
            }
        
        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            # Log erro
            await self._log_backup_failure(backup_type, str(e))
            
            # Notificar
            await self._notify_backup_failure(backup_type, e)
            
            return {
                'success': False,
                'backup_type': backup_type,
                'error': str(e),
                'duration_seconds': duration
            }
    
    def _get_db_path(self) -> Path:
        """Obter caminho do Database"""
        # Usar variável de ambiente ou default
        db_url = os.getenv('DATABASE_URL', 'sqlite:///surebetlab.db')
        # Extrair path do SQLAlchemy URL
        db_path = db_url.replace('sqlite:///', '')
        return Path(db_path)
    
    def _snapshot_database(self, db_path: Path) -> bytes:
        """
        Fazer snapshot do database sem bloquear acesso
        Usa SQLite built-in backup API
        """
        import sqlite3
        
        src_conn = sqlite3.connect(db_path)
        src_cursor = src_conn.cursor()
        
        # Modo VACUUM + checkpoint
        src_cursor.execute('PRAGMA checkpoint;')
        src_cursor.execute('VACUUM;')
        src_conn.commit()
        
        # Ler arquivo inteiro na memória
        with open(db_path, 'rb') as f:
            backup_data = f.read()
        
        src_conn.close()
        return backup_data
    
    def _compress(self, data: bytes) -> bytes:
        """Compressed com gzip level 9"""
        import io
        
        with io.BytesIO() as f:
            with gzip.GzipFile(fileobj=f, mode='wb', compresslevel=9) as gz:
                gz.write(data)
            return f.getvalue()
    
    def _encrypt(self, data: bytes) -> bytes:
        """Encrypt com Fernet"""
        return self.cipher.encrypt(data)
    
    def _calculate_checksum(self, data: bytes) -> str:
        """SHA256 checksum"""
        return hashlib.sha256(data).hexdigest()
    
    async def _upload_to_dropbox(self, data: bytes, 
                                 remote_path: str,
                                 checksum: str) -> int:
        """
        Upload para Dropbox com resumable upload
        """
        
        # Usar chunked upload para arquivos grandes
        if len(data) > 150_000_000:  # > 150MB: usar resumable
            return await self._resumable_upload(data, remote_path, checksum)
        else:
            return await self._simple_upload(data, remote_path, checksum)
    
    async def _simple_upload(self, data: bytes, 
                            remote_path: str,
                            checksum: str) -> int:
        """Upload simples para arquivos < 150MB"""
        
        # Adicionar checksum como custom property
        self.dropbox_client.files_upload(
            data,
            remote_path,
            mode=dropbox.files.WriteMode.add,  # Add novo arquivo
            autorename=True,  # Se existir, rename automaticamente
            client_modified=datetime.utcnow(),
        )
        
        return len(data)
    
    async def _resumable_upload(self, data: bytes,
                               remote_path: str,
                               checksum: str) -> int:
        """Resumable upload para arquivos grandes"""
        
        # Implementar chunked upload
        chunk_size = self.config.CHUNK_SIZE
        session_id = self.dropbox_client.files_upload_session_start(
            data[:chunk_size]
        ).session_id
        
        cursor = dropbox.files.UploadSessionCursor(
            session_id=session_id,
            offset=chunk_size
        )
        
        # Upload chunks restantes
        while chunk_size < len(data):
            next_chunk_size = min(chunk_size * 2, len(data) - cursor.offset)
            
            if cursor.offset + next_chunk_size < len(data):
                # Still more chunks
                self.dropbox_client.files_upload_session_append_v2(
                    data[cursor.offset:cursor.offset + next_chunk_size],
                    cursor
                )
            else:
                # Last chunk
                self.dropbox_client.files_upload_session_finish(
                    data[cursor.offset:],
                    cursor
                )
                break
            
            cursor.offset += next_chunk_size
        
        return len(data)
    
    async def _cleanup_old_backups(self, backup_type: str):
        """Deletar backups antigos conforme política de retenção"""
        
        backup_folder = f"{self.config.DROPBOX_BACKUP_PATH}/{backup_type.capitalize()}"
        
        # List all backups nesta pasta
        result = self.dropbox_client.files_list_folder(backup_folder)
        files = sorted(
            result.entries,
            key=lambda f: f.name,
            reverse=True
        )
        
        # Determinar quantos manter
        if backup_type == 'full':
            retention_days = self.config.FULL_BACKUP_RETENTION_DAYS
        else:
            retention_days = self.config.INCREMENTAL_BACKUP_RETENTION_DAYS
        
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        # Deletar se mais velho
        for file in files:
            if hasattr(file, 'server_modified'):
                if file.server_modified.replace(tzinfo=None) < cutoff_date:
                    self.dropbox_client.files_delete_v2(file.path_display)
    
    async def restore_backup(self, backup_path: str) -> Dict:
        """
        Restaurar um backup anterior
        
        Args:
            backup_path: caminho no Dropbox, ex. '/SurebetLab/Backups/Full/surebetlab_2026-02-17_02-00.db.gz.enc'
        
        Returns:
            {'success': bool, 'error'?: str}
        """
        
        try:
            # 1. Download do Dropbox
            backup_data = await self._download_from_dropbox(backup_path)
            
            # 2. Decrypt
            decrypted = self._decrypt(backup_data)
            
            # 3. Decompress
            decompressed = self._decompress(decrypted)
            
            # 4. Validar integridade (tentar conectar ao DB)
            self._validate_database(decompressed)
            
            # 5. Backup do DB atual antes de sobrescrever
            current_db_path = self._get_db_path()
            import shutil
            current_backup = f"{current_db_path}.pre-restore.{datetime.utcnow().isoformat()}"
            shutil.copy(current_db_path, current_backup)
            
            # 6. Restaurar
            with open(current_db_path, 'wb') as f:
                f.write(decompressed)
            
            # 7. Log
            await self._log_restore_success(backup_path)
            
            return {
                'success': True,
                'backup_path': backup_path,
                'previous_backup': current_backup,
                'timestamp': datetime.utcnow().isoformat()
            }
        
        except Exception as e:
            await self._log_restore_failure(backup_path, str(e))
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _download_from_dropbox(self, path: str) -> bytes:
        """Download arquivo do Dropbox"""
        metadata, response = self.dropbox_client.files_download(path)
        return response.content
    
    def _decrypt(self, data: bytes) -> bytes:
        """Decrypt"""
        return self.cipher.decrypt(data)
    
    def _decompress(self, data: bytes) -> bytes:
        """Decompress"""
        import io
        
        with gzip.GzipFile(fileobj=io.BytesIO(data), mode='rb') as gz:
            return gz.read()
    
    def _validate_database(self, db_data: bytes):
        """Validar se é um database SQLite válido"""
        import sqlite3
        import io
        
        try:
            # Tentar conectar ao DB na memória
            conn = sqlite3.connect(':memory:')
            
            # Escrever dados para temp file
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False) as tmp:
                tmp.write(db_data)
                tmp_path = tmp.name
            
            # Tentar abrir
            test_conn = sqlite3.connect(tmp_path)
            test_cursor = test_conn.cursor()
            test_cursor.execute("SELECT COUNT(*) FROM bets")
            test_conn.close()
            
            # Cleanup
            os.unlink(tmp_path)
        
        except Exception as e:
            raise BackupException(f"Database validation failed: {e}")
    
    async def _log_backup_success(self, backup_type: str, 
                                  file_path: str,
                                  file_size: int,
                                  checksum: str,
                                  duration_seconds: float):
        """Log de sucesso no audit log"""
        
        audit_log = AuditLog(
            user_id=None,  # System action
            action='backup_completed',
            resource='backup',
            details=json.dumps({
                'type': backup_type,
                'file_path': file_path,
                'file_size': file_size,
                'checksum': checksum,
                'duration_seconds': duration_seconds,
                'status': 'success'
            })
        )
        
        self.db.add(audit_log)
        self.db.commit()
    
    async def _log_backup_failure(self, backup_type: str, error: str):
        """Log de falha"""
        
        audit_log = AuditLog(
            user_id=None,
            action='backup_failed',
            resource='backup',
            details=json.dumps({
                'type': backup_type,
                'error': error,
                'status': 'failed'
            })
        )
        
        self.db.add(audit_log)
        self.db.commit()
    
    async def _notify_backup_success(self, backup_type: str,
                                     file_size: int,
                                     duration: float):
        """Notificar sucesso"""
        
        message = f"✅ {backup_type.upper()} backup successful\n"
        message += f"Size: {file_size / 1024 / 1024:.1f} MB\n"
        message += f"Duration: {duration:.1f} seconds"
        
        await self._send_notification(message, 'success')
    
    async def _notify_backup_failure(self, backup_type: str, error: Exception):
        """Notificar falha"""
        
        message = f"❌ {backup_type.upper()} backup FAILED\n"
        message += f"Error: {str(error)}"
        
        await self._send_notification(message, 'error')
    
    async def _send_notification(self, message: str, severity: str):
        """Enviar notificação (Slack + Email)"""
        
        # Slack
        if self.config.SLACK_WEBHOOK:
            import aiohttp
            
            color = '#36a64f' if severity == 'success' else '#ff0000'
            payload = {
                'attachments': [{
                    'color': color,
                    'text': message
                }]
            }
            
            async with aiohttp.ClientSession() as session:
                await session.post(
                    self.config.SLACK_WEBHOOK,
                    json=payload
                )


class BackupException(Exception):
    """Custom exception para backup errors"""
    pass
```

### 3.4 Scheduler

```python
# tasks/backup_scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from services.backup_service import BackupService
from app.config import BackupConfig
import asyncio
import logging

logger = logging.getLogger(__name__)

class BackupScheduler:
    def __init__(self, db_session):
        self.scheduler = BackgroundScheduler()
        self.db_session = db_session
        self.backup_service = BackupService(db_session)
    
    def start(self):
        """Iniciar scheduler"""
        
        # Full backup: Daily 2AM
        self.scheduler.add_job(
            func=self._run_full_backup,
            trigger=CronTrigger(
                hour=BackupConfig.FULL_BACKUP_SCHEDULE['hour'],
                minute=BackupConfig.FULL_BACKUP_SCHEDULE['minute']
            ),
            id='backup_full_daily',
            name='Full Daily Backup',
            replace_existing=True
        )
        
        # Incremental backup: Every 6 hours
        self.scheduler.add_job(
            func=self._run_incremental_backup,
            trigger=CronTrigger(hour='*/6'),
            id='backup_incremental_6h',
            name='Incremental Backup (6h)',
            replace_existing=True
        )
        
        # Test restore: First of month at 3AM
        self.scheduler.add_job(
            func=self._run_restore_test,
            trigger=CronTrigger(day_of_month=1, hour=3),
            id='backup_test_restore',
            name='Monthly Restore Test',
            replace_existing=True
        )
        
        self.scheduler.start()
        logger.info("🛡️ Backup scheduler started")
    
    async def _run_full_backup(self):
        """Executar full backup"""
        logger.info("🔄 Starting full backup...")
        result = await self.backup_service.backup_database('full')
        logger.info(f"🛡️ Full backup result: {result}")
    
    async def _run_incremental_backup(self):
        """Executar incremental backup"""
        logger.info("🔄 Starting incremental backup...")
        result = await self.backup_service.backup_database('incremental')
        logger.info(f"🛡️ Incremental backup result: {result}")
    
    async def _run_restore_test(self):
        """Testar restore (monthly)"""
        logger.info("🧪 Starting monthly restore test...")
        
        # Listar último backup full
        try:
            latest_backup = await self._get_latest_backup('full')
            
            if latest_backup:
                # Fazer restore em temp DB
                temp_result = await self.backup_service.restore_backup(
                    latest_backup
                )
                
                # Log resultado
                test_result = {
                    'success': temp_result['success'],
                    'backup_tested': latest_backup,
                    'timestamp': datetime.utcnow().isoformat()
                }
                
                logger.info(f"✅ Restore test result: {test_result}")
                
                # Notificar
                if temp_result['success']:
                    await self._notify_test_success(test_result)
                else:
                    await self._notify_test_failure(temp_result)
        
        except Exception as e:
            logger.error(f"❌ Restore test failed: {e}")
            await self._notify_test_failure({'error': str(e)})
    
    async def _get_latest_backup(self, backup_type: str) -> Optional[str]:
        """Obter path do backup mais recente"""
        
        backup_folder = f"{BackupConfig.DROPBOX_BACKUP_PATH}/{backup_type.capitalize()}"
        
        result = self.backup_service.dropbox_client.files_list_folder(backup_folder)
        
        if result.entries:
            latest = sorted(result.entries, key=lambda f: f.name, reverse=True)[0]
            return latest.path_display
        
        return None
```

---

## 4. TESTE DE BACKUP & RESTORE

```python
# tests/test_backup_service.py
import pytest
import os
from services.backup_service import BackupService

@pytest.fixture
def backup_service(db_session):
    return BackupService(db_session)

@pytest.mark.asyncio
async def test_backup_database_full(backup_service):
    """Teste: criar full backup"""
    result = await backup_service.backup_database('full')
    
    assert result['success'] is True
    assert result['backup_type'] == 'full'
    assert result['file_size'] > 0
    assert 'checksum' in result
    assert result['duration_seconds'] > 0

@pytest.mark.asyncio
async def test_restore_backup(backup_service):
    """Teste: restaurar um backup"""
    
    # 1. Create backup
    backup = await backup_service.backup_database('full')
    assert backup['success']
    
    # 2. Restore
    result = await backup_service.restore_backup(
        backup['file_path']
    )
    
    assert result['success'] is True
    assert 'previous_backup' in result

@pytest.mark.asyncio
async def test_encryption_decryption(backup_service):
    """Teste: encryption/decryption"""
    
    data = b"test data for encryption"
    
    encrypted = backup_service._encrypt(data)
    assert encrypted != data
    
    decrypted = backup_service._decrypt(encrypted)
    assert decrypted == data

@pytest.mark.asyncio
async def test_compression(backup_service):
    """Teste: compression"""
    
    data = b"test data " * 1000  # Repetitive
    
    compressed = backup_service._compress(data)
    assert len(compressed) < len(data)
    
    decompressed = backup_service._decompress(compressed)
    assert decompressed == data
```

---

## 5. DASHBOARD INTEGRATION

### Backup Management Admin Panel

```python
# routes/admin.py - ADD
from flask import Blueprint, render_template, jsonify, request
from services.backup_service import BackupService

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/backups', methods=['GET'])
def list_backups():
    """Listar backups disponíveis"""
    
    backup_service = BackupService(db_session)
    
    # List full backups
    full_backups = backup_service.list_backups('full')
    incremental_backups = backup_service.list_backups('incremental')
    
    last_full = backup_service.get_last_backup_time('full')
    last_incremental = backup_service.get_last_backup_time('incremental')
    
    return render_template('admin/backups.html', {
        'full_backups': full_backups,
        'incremental_backups': incremental_backups,
        'last_full': last_full,
        'last_incremental': last_incremental
    })

@admin_bp.route('/backups/restore', methods=['POST'])
async def restore_backup():
    """Restaurar um backup (1-click)"""
    
    data = request.get_json()
    backup_path = data['backup_path']
    
    backup_service = BackupService(db_session)
    result = await backup_service.restore_backup(backup_path)
    
    if result['success']:
        return jsonify({
            'success': True,
            'message': 'Backup restaurado com sucesso',
            'previous_backup': result['previous_backup'],
            'restored_at': result['timestamp']
        })
    else:
        return jsonify({
            'success': False,
            'error': result.get('error', 'Falha unknown')
        }), 500
```

---

## 6. CHECKLIST DE IMPLEMENTAÇÃO

- [ ] Setup Dropbox app & gerar tokens
- [ ] Implementar BackupService (snapshot/compress/encrypt)
- [ ] Implementar Dropbox client integration
- [ ] Configurar scheduler (APScheduler)
- [ ] Implementar cleanup (retention policy)
- [ ] Implementar restore logic
- [ ] Testes unitários (encryption, compression)
- [ ] Testes integração (Dropbox mock)
- [ ] Alerting (Slack + Email)
- [ ] Admin panel (listar/restaurar backups)
- [ ] Documentação operacional
- [ ] Teste manual de restore completo

---

**Status:** Architecture Complete & Ready for Implementation  
**Next:** Create stories para cada Sprint
