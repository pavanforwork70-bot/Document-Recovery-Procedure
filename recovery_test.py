

import csv
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

REQUIRED_FIELDS = ["component", "environment", "requests", "storage_gb", "unit_cost"]


def sha256_file(path: Path) -> str:
    """Return the hexadecimal SHA-256 checksum of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_csv_schema(path: Path) -> tuple[bool, str, int]:
    """Validate that a CSV file exists, has all required fields, and has no blanks."""
    if not path.exists():
        return False, f"File not found: {path.name}", 0

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        return False, f"File is empty: {path.name}", 0

    for idx, row in enumerate(rows, start=1):
        for field in REQUIRED_FIELDS:
            val = row.get(field)
            if val is None or str(val).strip() == "":
                return False, f"Row {idx}: Missing or empty value for '{field}'", len(rows)

    return True, "OK", len(rows)


def create_backup(source: Path, backup_dir: Path) -> tuple[Path, str]:
    """Copy source file into backup_dir and return (backup_path, sha256_checksum)."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / f"{source.stem}.backup{source.suffix}"
    shutil.copy2(source, backup_path)
    return backup_path, sha256_file(backup_path)


def restore_from_backup(backup_path: Path, expected_sha256: str, target_path: Path) -> tuple[bool, str]:
    """Restore target_path from backup_path only if backup exists and checksum matches."""
    if not backup_path.exists():
        return False, f"Restore aborted: backup file '{backup_path.name}' is missing"

    actual_sha256 = sha256_file(backup_path)
    if actual_sha256 != expected_sha256:
        return (
            False,
            f"Restore blocked: SHA-256 mismatch (expected {expected_sha256[:12]}..., got {actual_sha256[:12]}...)",
        )

    shutil.copy2(backup_path, target_path)
    restored_ok, msg, row_count = validate_csv_schema(target_path)
    if not restored_ok:
        return False, f"Restore failed validation: {msg}"

    return True, f"Restored {row_count} records cleanly; SHA-256 verified ({actual_sha256[:12]}...)"


def locate_input_csv(base_dir: Path) -> Path:
    candidates = [
        base_dir / "practice-data.csv",
        Path("/working_dir/c_b20a4b91df5c7ebf/user_uploaded_files/ttl=63d/user_uploaded/practice-data.csv"),
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError("practice-data.csv not found in script folder.")


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    input_csv = locate_input_csv(base_dir)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        active_file = tmp_dir / "active-practice-data.csv"
        backup_dir = tmp_dir / "backups"
        shutil.copy2(input_csv, active_file)

        # Baseline schema & checksum
        base_ok, base_msg, base_count = validate_csv_schema(active_file)
        if not base_ok:
            raise ValueError(f"Baseline invalid: {base_msg}")
        orig_sha256 = sha256_file(active_file)

        # --- T01: Normal Backup -> Simulated Failure -> Restore -> Verify ---
        backup_path, backup_sha256 = create_backup(active_file, backup_dir)
        active_file.unlink()  # Simulate accidental deletion/loss
        t01_ok, t01_msg = restore_from_backup(backup_path, backup_sha256, active_file)
        t01_pass = t01_ok and (sha256_file(active_file) == orig_sha256)

        # --- T02: Missing backup file & synthetic empty field ---
        missing_backup = backup_dir / "does-not-exist.backup.csv"
        t02a_ok, t02a_msg = restore_from_backup(missing_backup, backup_sha256, tmp_dir / "t02a.csv")

        synthetic_missing_csv = tmp_dir / "synthetic-missing.csv"
        synthetic_missing_csv.write_text(
            "component,environment,requests,storage_gb,unit_cost\n"
            "storage,preview,6694,,30\n",
            encoding="utf-8",
        )
        t02b_ok, t02b_msg, _ = validate_csv_schema(synthetic_missing_csv)
        t02_pass = (not t02a_ok) and (not t02b_ok)

        # --- T03: Constraint violation — corrupted / tampered backup ---
        corrupt_backup = backup_dir / "corrupted.backup.csv"
        shutil.copy2(backup_path, corrupt_backup)
        with open(corrupt_backup, "a", encoding="utf-8") as f:
            f.write("storage,preview,9999,99,99\n")  # Simulate silent tampering/corruption
        t03_ok, t03_msg = restore_from_backup(corrupt_backup, backup_sha256, tmp_dir / "t03.csv")
        t03_pass = not t03_ok

    validation_rows = [
        {
            "test_id": "T01",
            "test_case": "Normal input",
            "expected": "Backup created, active file loss simulated, restored file matches original SHA-256 and all 24 records.",
            "observed": t01_msg,
            "pass_fail": "PASS" if t01_pass else "FAIL",
            "evidence": "practice-data.csv -> recovery_test.py (backup -> delete -> restore -> SHA-256 verify)",
        },
        {
            "test_id": "T02",
            "test_case": "Missing or empty input",
            "expected": "Missing backup file and blank storage_gb field are rejected cleanly without silently defaulting to 0.",
            "observed": f"Missing backup: {t02a_msg}; Blank field: {t02b_msg}",
            "pass_fail": "PASS" if t02_pass else "FAIL",
            "evidence": "Synthetic missing-backup & blank-field tests in recovery_test.py",
        },
        {
            "test_id": "T03",
            "test_case": "Constraint violation",
            "expected": "Corrupted/tampered backup fails SHA-256 integrity check and is blocked from restoring.",
            "observed": t03_msg,
            "pass_fail": "PASS" if t03_pass else "FAIL",
            "evidence": "Synthetic tampered-backup test in recovery_test.py (extra injected row)",
        },
    ]

    working_output = {
        "task": "Task 04 - Document recovery procedure",
        "baseline_file": input_csv.name,
        "baseline_records": base_count,
        "baseline_sha256": orig_sha256,
        "recovery_targets": {
            "rpo_simulated": "1 hour (max acceptable data loss window)",
            "rto_simulated": "15 minutes (target time to restore service)",
            "integrity_check": "SHA-256 checksum verified before restoring",
        },
        "validation_summary": {r["test_id"]: r["pass_fail"] for r in validation_rows},
    }

    with open(base_dir / "working-output.json", "w", encoding="utf-8") as f:
        json.dump(working_output, f, indent=2)

    with open(base_dir / "validation-template.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"],
        )
        writer.writeheader()
        writer.writerows(validation_rows)

    print("Task 4 backup, rollback & recovery tests complete!")
    for r in validation_rows:
        print(f"  [{r['pass_fail']}] {r['test_id']} ({r['test_case']}): {r['observed']}")


if __name__ == "__main__":
    main()