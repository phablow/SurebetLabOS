"""Test suite for backup service."""
import os
import sqlite3
import gzip
from pathlib import Path
from datetime import datetime, timedelta
import pytest
from app import create_app, db
from app.services.backup_service import BackupService


@pytest.fixture
def app():
    """Create test app with in-memory database."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def backup_service(tmp_path):
    """Create backup service with temporary directory."""
    db_path = tmp_path / "test.db"
    
    # Create a test database
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE test_table (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute("INSERT INTO test_table (name) VALUES ('test_data')")
    conn.commit()
    conn.close()
    
    backup_dir = tmp_path / "backups"
    service = BackupService(
        db_path=str(db_path),
        backup_dir=str(backup_dir),
        dropbox_token=None,  # No Dropbox in tests
        retention_days=7
    )
    
    return service, db_path, backup_dir


class TestBackupCreation:
    """Test backup creation functionality."""

    def test_create_backup_uncompressed(self, backup_service):
        """Test creating an uncompressed backup."""
        service, db_path, backup_dir = backup_service
        
        metadata = service.create_backup(compress=False)
        
        assert metadata is not None
        assert "filename" in metadata
        assert "path" in metadata
        assert "checksum" in metadata
        assert "timestamp" in metadata
        assert metadata["size"] > 0
        
        # Verify file exists
        assert Path(metadata["path"]).exists()

    def test_create_backup_compressed(self, backup_service):
        """Test creating a compressed backup."""
        service, db_path, backup_dir = backup_service
        
        metadata = service.create_backup(compress=True)
        
        assert metadata["filename"].endswith(".gz")
        assert Path(metadata["path"]).exists()
        
        # Verify it's a valid gzip file
        with gzip.open(metadata["path"], "rb") as f:
            data = f.read(1)
            assert len(data) > 0

    def test_create_backup_database_missing(self, backup_service):
        """Test backup creation with missing database."""
        service, db_path, backup_dir = backup_service
        
        # Delete the database
        if os.path.exists(str(db_path)):
            os.remove(str(db_path))
        
        with pytest.raises(FileNotFoundError):
            service.create_backup()

    def test_backup_timestamp_format(self, backup_service):
        """Test backup filename includes proper timestamp."""
        service, db_path, backup_dir = backup_service
        
        metadata = service.create_backup()
        
        # Timestamp should be YYYYMMDD_HHMMSS format
        assert len(metadata["timestamp"]) == 15
        assert metadata["timestamp"][8] == "_"


class TestBackupListing:
    """Test backup listing functionality."""

    def test_list_local_backups_empty(self, backup_service):
        """Test listing backups when none exist."""
        service, db_path, backup_dir = backup_service
        
        backups = service.list_local_backups()
        
        assert backups == []

    def test_list_local_backups_multiple(self, backup_service):
        """Test listing multiple local backups."""
        service, db_path, backup_dir = backup_service
        
        import time
        # Create multiple backups with delays to ensure different timestamps
        service.create_backup(compress=False)
        time.sleep(1.1)  # Ensure different timestamp
        service.create_backup(compress=True)
        time.sleep(1.1)  # Ensure different timestamp
        service.create_backup(compress=False)
        
        backups = service.list_local_backups()
        
        # Should have at least 3 backup files (2 compressed, 1 uncompressed)
        assert len(backups) >= 3
        assert all("filename" in b for b in backups)
        assert all("created" in b for b in backups)

    def test_list_local_backups_includes_metadata(self, backup_service):
        """Test that backup list includes necessary metadata."""
        service, db_path, backup_dir = backup_service
        
        service.create_backup()
        backups = service.list_local_backups()
        
        assert len(backups) == 1
        backup = backups[0]
        assert "filename" in backup
        assert "path" in backup
        assert "size" in backup
        assert "created" in backup
        assert backup["size"] > 0


class TestBackupIntegrity:
    """Test backup integrity verification."""

    def test_verify_backup_valid_compressed(self, backup_service):
        """Test verifying a valid compressed backup."""
        service, db_path, backup_dir = backup_service
        
        metadata = service.create_backup(compress=True)
        is_valid = service.verify_backup_integrity(metadata["path"])
        
        assert is_valid is True

    def test_verify_backup_valid_uncompressed(self, backup_service):
        """Test verifying a valid uncompressed backup."""
        service, db_path, backup_dir = backup_service
        
        metadata = service.create_backup(compress=False)
        is_valid = service.verify_backup_integrity(metadata["path"])
        
        assert is_valid is True

    def test_verify_backup_missing_file(self, backup_service):
        """Test verifying integrity of non-existent backup."""
        service, db_path, backup_dir = backup_service
        
        is_valid = service.verify_backup_integrity("/nonexistent/backup.db")
        
        assert is_valid is False

    def test_verify_backup_corrupted_gzip(self, backup_service, tmp_path):
        """Test verifying a corrupted gzip file."""
        service, db_path, backup_dir = backup_service
        
        # Create a fake corrupted gzip file
        fake_backup = tmp_path / "corrupted.db.gz"
        fake_backup.write_bytes(b"corrupted gzip data")
        
        is_valid = service.verify_backup_integrity(str(fake_backup))
        
        assert is_valid is False


class TestBackupRestore:
    """Test backup restoration functionality."""

    def test_restore_backup_uncompressed(self, backup_service, tmp_path):
        """Test restoring an uncompressed backup."""
        service, db_path, backup_dir = backup_service
        
        # Create backup
        metadata = service.create_backup(compress=False)
        
        # Restore to new location
        restore_path = tmp_path / "restored.db"
        success = service.restore_backup(metadata["path"], str(restore_path))
        
        assert success is True
        assert restore_path.exists()
        
        # Verify restored database is valid
        conn = sqlite3.connect(str(restore_path))
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM test_table")
        rows = cursor.fetchall()
        conn.close()
        
        assert len(rows) > 0

    def test_restore_backup_compressed(self, backup_service, tmp_path):
        """Test restoring a compressed backup."""
        service, db_path, backup_dir = backup_service
        
        # Create compressed backup
        metadata = service.create_backup(compress=True)
        
        # Restore to new location
        restore_path = tmp_path / "restored_compressed.db"
        success = service.restore_backup(metadata["path"], str(restore_path))
        
        assert success is True
        assert restore_path.exists()
        
        # Verify restored database
        conn = sqlite3.connect(str(restore_path))
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM test_table")
        rows = cursor.fetchall()
        conn.close()
        
        assert len(rows) > 0

    def test_restore_missing_backup(self, backup_service):
        """Test restoring from non-existent backup."""
        service, db_path, backup_dir = backup_service
        
        success = service.restore_backup("/nonexistent/backup.db")
        
        assert success is False


class TestBackupCleanup:
    """Test backup retention and cleanup."""

    def test_cleanup_old_backups_local(self, backup_service, tmp_path):
        """Test cleanup of old local backups."""
        service, db_path, backup_dir = backup_service
        
        import time
        # Create first backup
        service.create_backup()
        
        # Wait to ensure different timestamp
        time.sleep(1.1)
        
        # Manually age the first backup
        backups = list(Path(backup_dir).glob("surebetlab_backup_*"))
        if backups:
            old_path = backups[0]
            old_time = datetime.now() - timedelta(days=8)
            os.utime(str(old_path), (old_time.timestamp(), old_time.timestamp()))
        
        # Create another recent backup
        service.create_backup()
        
        # Count backups before cleanup
        backups_before = len(list(Path(backup_dir).glob("surebetlab_backup_*")))
        
        # Cleanup (retention is 7 days)
        deleted = service.cleanup_old_backups(local=True, remote=False)
        
        # Should have deleted at least 1
        assert deleted >= 1
        backups_after = len(list(Path(backup_dir).glob("surebetlab_backup_*")))
        assert backups_after < backups_before

    def test_cleanup_no_backups_to_delete(self, backup_service):
        """Test cleanup when no backups are old enough."""
        service, db_path, backup_dir = backup_service
        
        # Create recent backup
        service.create_backup()
        
        # Cleanup (nothing old enough)
        deleted = service.cleanup_old_backups(local=True, remote=False)
        
        assert deleted == 0
        assert len(service.list_local_backups()) == 1


class TestBackupChecksum:
    """Test backup checksum calculation."""

    def test_checksum_consistency(self, backup_service):
        """Test that checksums are consistent."""
        service, db_path, backup_dir = backup_service
        
        metadata1 = service.create_backup()
        checksum1 = metadata1["checksum"]
        
        # Checksums should be hexadecimal strings
        assert len(checksum1) == 64  # SHA256 is 64 hex chars
        assert all(c in "0123456789abcdef" for c in checksum1)

    def test_different_files_different_checksums(self, backup_service, tmp_path):
        """Test that different files have different checksums."""
        service, db_path, backup_dir = backup_service
        
        # Create first backup
        metadata1 = service.create_backup()
        checksum1 = metadata1["checksum"]
        
        # Modify database and create second backup
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("INSERT INTO test_table (name) VALUES ('new_data')")
        conn.commit()
        conn.close()
        
        metadata2 = service.create_backup()
        checksum2 = metadata2["checksum"]
        
        assert checksum1 != checksum2


class TestBackupServiceIntegration:
    """Integration tests for backup service."""

    def test_full_backup_restore_cycle(self, backup_service, tmp_path):
        """Test complete backup and restore cycle."""
        service, db_path, backup_dir = backup_service
        
        # Create backup
        metadata = service.create_backup(compress=True)
        assert metadata["filename"].endswith(".gz")
        
        # Verify integrity
        assert service.verify_backup_integrity(metadata["path"]) is True
        
        # Restore to new location
        restore_path = tmp_path / "restored_final.db"
        assert service.restore_backup(metadata["path"], str(restore_path)) is True
        
        # Verify restored data
        conn = sqlite3.connect(str(restore_path))
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM test_table")
        count = cursor.fetchone()[0]
        conn.close()
        
        assert count > 0

    def test_backup_directory_creation(self, tmp_path):
        """Test that backup directory is created if it doesn't exist."""
        db_path = tmp_path / "test.db"
        backup_dir = tmp_path / "new_backup_dir"
        
        # Create test database
        conn = sqlite3.connect(str(db_path))
        conn.execute("CREATE TABLE test (id INTEGER)")
        conn.commit()
        conn.close()
        
        # Backup directory doesn't exist yet
        assert not backup_dir.exists()
        
        # Create service (should create backup directory)
        service = BackupService(
            db_path=str(db_path),
            backup_dir=str(backup_dir)
        )
        
        # Directory should be created
        assert backup_dir.exists()
