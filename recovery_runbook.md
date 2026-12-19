# Recovery Runbook — Simulated Demo Web Deployment (Task 04)

## 1. Purpose & Recovery Objectives
This runbook defines repeatable, step-by-step procedures to **back up**, **roll back**, and **recover** the simulated demo web deployment (`practice-data.csv`, `working-output.json`, and local sandbox configs) if data is accidentally deleted, corrupted, or broken by a bad update.

| Metric | Target (Simulated) | Meaning |
| :--- | :--- | :--- |
| **RPO (Recovery Point Objective)** | **1 hour** | Maximum acceptable data loss window between backups. |
| **RTO (Recovery Time Objective)** | **15 minutes** | Target time to restore service back to a verified working state. |
| **Integrity Verification** | **SHA-256** | Digital fingerprint matched before accepting any backup for restore. |

---

## 2. Backup Procedure (Before Any Change)
1. Confirm the active input file (`practice-data.csv`) passes schema checks:
   - All 5 fields present: `component`, `environment`, `requests`, `storage_gb`, `unit_cost`.
   - Zero blank/missing values (never silently replace missing values with `0`).
2. Copy the clean file to a separate backup location (e.g., `backups/practice-data.backup.csv`).
3. Record its **SHA-256 checksum** immediately so future restores can detect tampering or corruption.
4. Confirm zero passwords, API keys, or personal data exist in the backup.

---

## 3. Rollback Procedure (After a Bad Update)
1. **Stop the bad deployment:** Halt the local sandbox server (`Ctrl + C`) or pause deployment pipelines so broken data cannot spread.
2. **Identify the last known good version:** Locate the most recent verified backup (matching the recorded SHA-256 checksum).
3. **Do not overwrite evidence:** Copy the broken file to an incident folder for post-incident review before replacing it.
4. **Restore the last known good version** and restart the sandbox service (`python demo_server.py` from Task 2).

---

## 4. Recovery Procedure (After Data Loss or Corruption)
1. Verify the backup file exists and is non-empty (**T02 check**).
2. Recompute the backup's **SHA-256 checksum** and compare it with the recorded baseline checksum (**T03 check**):
   - **If checksums match:** Proceed to Step 3.
   - **If checksums do NOT match:** **ABORT immediately** — the backup is corrupted or tampered with. Move to the next older verified backup.
3. Restore the verified backup into the active path.
4. Re-run validation checks:
   ```bash
   python recovery_test.py
   ```
5. Confirm all 24 records are present, `validation-template.csv` reports `PASS` for `T01`–`T03`, and the baseline checksum matches `working-output.json`.

---

## 5. Post-Incident Checklist
- [ ] Service restored within **15-minute RTO** target.
- [ ] Data loss within **1-hour RPO** target.
- [ ] Root cause recorded in a short, blameless incident note.
- [ ] Backup and restore test updated if a new failure mode was discovered.
