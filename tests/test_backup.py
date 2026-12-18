import os
from deployment.backup import backup, restore, restore_latest


def test_backup_copies_csv_files(tmp_path):
    source = tmp_path / "data"
    backup_dir = tmp_path / "backups"

    source.mkdir()
    (source / "users.csv").write_text("id,name\n1,Aya", encoding="utf-8")
    (source / "notes.txt").write_text("not a csv", encoding="utf-8")

    backup_path = backup(str(source), str(backup_dir))

    assert os.path.exists(os.path.join(backup_path, "users.csv"))
    assert not os.path.exists(os.path.join(backup_path, "notes.txt"))


def test_restore_copies_csv_files(tmp_path):
    backup_dir = tmp_path / "backup"
    target_dir = tmp_path / "data"

    backup_dir.mkdir()
    (backup_dir / "users.csv").write_text("id,name\n1,Aya", encoding="utf-8")

    restore(str(backup_dir), str(target_dir))

    restored_file = target_dir / "users.csv"

    assert restored_file.exists()
    assert restored_file.read_text(encoding="utf-8") == "id,name\n1,Aya"


def test_restore_latest_uses_latest_backup(tmp_path):
    backup_dir = tmp_path / "backups"
    target_dir = tmp_path / "data"

    older = backup_dir / "20261217_100000"
    newer = backup_dir / "20261218_100000"

    older.mkdir(parents=True)
    newer.mkdir()

    (older / "users.csv").write_text("id,name\n1,Old", encoding="utf-8")
    (newer / "users.csv").write_text("id,name\n1,New", encoding="utf-8")

    restored_from = restore_latest(str(backup_dir), str(target_dir))

    assert restored_from == str(newer)
    assert (target_dir / "users.csv").read_text(encoding="utf-8") == "id,name\n1,New"
