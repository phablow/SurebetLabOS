# 🔒 Backup Service Documentation

## Overview

The **Backup Service** provides automated database backup with local and cloud (Dropbox) storage, integrity verification, and one-click restoration.

**Status:** ✅ Production Ready  
**Tests:** 20/20 passing  
**Coverage:** Full backup lifecycle (create, verify, restore, cleanup)

---

## Features

### 1. **Local Backup Creation**
- Snapshot of SQLite database with timestamp
- Optional gzip compression (reduces size ~90%)
- SHA256 checksum for integrity verification
- Metadata tracking (filename, size, timestamp, checksum)

### 2. **Cloud Integration**
- Dropbox automatic upload (requires `DROPBOX_ACCESS_TOKEN`)
- Remote backup listing and management
- Automatic old backup cleanup in cloud (retention policy)

### 3. **Integrity Verification**
- SQLite `PRAGMA integrity_check` validation
- Gzip decompression verification
- Checksum validation

### 4. **Restoration**
- Automatic decompression for gzipped backups
- Restore to original or alternate location
- Post-restore database validation

### 5. **Retention Policy**
- Configurable retention period (default: 30 days)
- Automatic cleanup of expired backups
- Separate local and remote cleanup

---

## Usage

### CLI Commands

#### Create a Backup
```bash
# Uncompressed
flask backup-create

# Compressed (recommended)
flask backup-create --compress
```

**Output:**
```
✓ Backup created successfully:
  Filename: surebetlab_backup_20260218_131247.gz
  Size: 2,290 bytes
  Path: backups/surebetlab_backup_20260218_131247.gz
  Checksum: 09ffb0571ed7d84e474f9dad8ff9cd0ea8c3866b8517cebc336338dc33054f59
```

#### List Backups
```bash
flask backup-list
```

**Output:**
```
Found 3 backup(s):

  surebetlab_backup_20260218_131247.gz
    Size: 2,290 bytes
    Created: 2026-02-18T13:12:47.531547

  surebetlab_backup_20260218_130000.gz
    Size: 2,290 bytes
    Created: 2026-02-18T13:00:00.000000

  surebetlab_backup_20260217_150000.gz
    Size: 2,290 bytes
    Created: 2026-02-17T15:00:00.000000
```

#### Verify Backup Integrity
```bash
flask backup-verify backups/surebetlab_backup_20260218_131247.gz
```

**Output:**
```
✓ Backup integrity verified: backups/surebetlab_backup_20260218_131247.gz
```

#### Cleanup Old Backups
```bash
# Clean local backups only (default)
flask backup-cleanup

# Clean both local and remote
flask backup-cleanup --remote

# Clean only remote (keep local)
flask backup-cleanup --no-local --remote
```

---

## Configuration

### Environment Variables

Add to `.env` or deployment environment:

```bash
# Backup directory (default: backups/)
BACKUP_DIR=backups

# Retention period in days (default: 30)
BACKUP_RETENTION_DAYS=30

# Dropbox integration (optional)
DROPBOX_ACCESS_TOKEN=your_dropbox_token_here
DROPBOX_BACKUP_FOLDER=/SurebetLab/Backups
```

### Creating Dropbox Token

1. Go to [Dropbox Developer Console](https://www.dropbox.com/developers/apps)
2. Create a new app:
   - Choose "Scoped access"
   - Choose "Full Dropbox"
   - Choose "App folder"
   - Name your app
3. In app settings, go to "OAuth 2" section
4. Generate your access token (Settings tab)
5. Add to `.env`: `DROPBOX_ACCESS_TOKEN=your_token`

---

## Python API

### Basic Usage

```python
from app.services.backup_service import get_backup_service
from flask import current_app

# Get backup service from Flask app context
service = get_backup_service(current_app)

# Create backup
metadata = service.create_backup(compress=True)
print(f"Backup created: {metadata['filename']}")

# List backups
backups = service.list_local_backups()
for backup in backups:
    print(f"{backup['filename']} - {backup['size']} bytes")

# Verify backup
is_valid = service.verify_backup_integrity("backups/surebetlab_backup_20260218_131247.gz")

# Restore from backup
success = service.restore_backup(
    "backups/surebetlab_backup_20260218_131247.gz",
    restore_to="surebetlab_restored.db"
)

# Cleanup old backups
deleted = service.cleanup_old_backups(local=True, remote=False)
print(f"Deleted {deleted} old backups")
```

### Advanced: Custom Backup Service

```python
from app.services.backup_service import BackupService

# Create custom backup service
service = BackupService(
    db_path="surebetlab.db",
    backup_dir="custom_backups",
    dropbox_token="your_token",
    dropbox_folder="/MyApp/Backups",
    retention_days=14
)

metadata = service.create_backup()
```

---

## Architecture

### Backup Lifecycle

```
┌─────────────────────────────────────────────────┐
│  User triggers: flask backup-create --compress  │
└──────────────────────────┬──────────────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ Copy DB file │
                    └──────────┬───┘
                               │
                               ▼
                     ┌──────────────────┐
                     │ Compress (gzip)  │
                     └──────────┬───────┘
                                │
                                ▼
                     ┌──────────────────┐
                     │ Calculate SHA256 │
                     │    checksum      │
                     └──────────┬───────┘
                                │
                   ┌────────────┴────────────┐
                   │                        │
                   ▼                        ▼
         ┌──────────────────┐    ┌──────────────────┐
         │ Save locally in  │    │  Upload to       │
         │  backups/        │    │  Dropbox (async) │
         └──────────────────┘    └──────────────────┘
```

### Database Structure

Backups are stored as gzip-compressed database files with metadata:

```
backups/
├── surebetlab_backup_20260218_131247.gz  (compressed SQLite)
├── surebetlab_backup_20260217_150000.gz
└── surebetlab_backup_20260216_120000.gz
```

Each backup filename includes: `surebetlab_backup_YYYYMMDD_HHMMSS[.gz]`

### Dropbox Structure

When Dropbox integration is enabled:

```
/SurebetLab/Backups/
├── surebetlab_backup_20260218_131247.gz
├── surebetlab_backup_20260217_150000.gz
└── ... (older backups auto-deleted after 30 days)
```

---

## Recovery Procedures

### Scenario 1: Restore Latest Backup

```bash
# List available backups
flask backup-list

# Restore the latest one
flask backup-restore backups/surebetlab_backup_20260218_131247.gz
```

### Scenario 2: Emergency Recovery from Dropbox

```python
from app.services.backup_service import get_backup_service

service = get_backup_service()

# List remote backups
remote_backups = service.list_dropbox_backups()

# Download and restore
# (Dropbox download would be manual via Dropbox API or web interface)
```

### Scenario 3: Point-in-Time Recovery

```bash
# Get all available backups
flask backup-list

# Choose a specific timestamp and restore
flask backup-restore backups/surebetlab_backup_20260215_100000.gz \
                      --restore-to surebetlab_restored.db

# Verify data is what you need
sqlite3 surebetlab_restored.db "SELECT COUNT(*) FROM bets;"

# If correct, swap databases
mv surebetlab.db surebetlab_backup_current.db
mv surebetlab_restored.db surebetlab.db
```

---

## Test Coverage

| Feature | Test Count | Status |
|---------|-----------|--------|
| Backup Creation (compressed/uncompressed) | 4 | ✅ |
| Backup Listing | 3 | ✅ |
| Integrity Verification | 4 | ✅ |
| Restoration | 3 | ✅ |
| Retention & Cleanup | 2 | ✅ |
| Checksums | 2 | ✅ |
| Integration | 2 | ✅ |
| **Total** | **20** | **✅ All Passing** |

Run tests:
```bash
pytest tests/test_backup_service.py -v
```

---

## Operational Guidelines

### Backup Schedule

Recommended backup strategy:

| Frequency | Type | Command |
|-----------|------|---------|
| Daily (2 AM) | Full, Compressed | `flask backup-create --compress` |
| Weekly (Sunday) | Verified upload | Combine create + upload to Dropbox |
| Monthly | Manual review | Verify 3+ backups exist |

### Monitoring

Monitor backup health in logs:

```bash
# Check backup creation logs
grep "backup_created\|backup_failed" app.log

# Check Dropbox sync status
grep "Dropbox\|upload" app.log
```

### Storage Requirements

- **Local:** ~2-5 MB per backup (gzip compressed)
- **Retention:** 30 backups × 5 MB = ~150 MB disk space
- **Dropbox:** Free tier handles this easily

### Troubleshooting

| Issue | Solution |
|-------|----------|
| "Backup creation failed: [Errno 13] Permission denied" | Check directory permissions: `chmod 755 backups/` |
| "Dropbox not configured" | Set `DROPBOX_ACCESS_TOKEN` environment variable |
| "Backup is corrupted" | Restore from previous backup, check disk space |
| "Dropbox upload failed: 401 Unauthorized" | Token expired, refresh at Dropbox console |

---

## Dependencies

- `python` (3.10+)
- `sqlite3` (built-in)
- `gzip` (built-in)
- `dropbox` (optional, install: `pip install dropbox`)

---

## Future Enhancements

- [ ] Incremental backup support (only changed blocks)
- [ ] Encrypted backup option (AES-256)
- [ ] S3/GCS cloud provider support
- [ ] Backup verification scheduled job (APScheduler)
- [ ] Dashboard UI for backup management
- [ ] Backup size tracking and trends

---

**Last Updated:** 2026-02-18  
**Status:** ✅ Production Ready
