# Document Recovery Procedure (SWYNEX Cloud Computing Internship — Task 04)

## 1. Project Overview
This project completes **Task 04 (Document recovery procedure)** — the final task of the simulated demo web deployment internship. It pairs a human-readable **[Recovery Runbook](RECOVERY-RUNBOOK.md)** with an automated Python verification script (**`recovery_test.py`**) that tests **backup**, **rollback**, and **SHA-256 integrity-checked recovery** safely in a local sandbox.

---

## 2. How Task 4 Completes the Full Cloud Lifecycle
- **Task 01:** Design multi-tier architecture (Network, Identity, Storage boundaries).
- **Task 02:** Deploy local sandbox safely with no public secrets.
- **Task 03:** Measure usage and cost with budget limits & 80% warning alerts.
- **Task 04 (This repo):** Document and test backup, rollback, and recovery procedures.

---

## 3. Original-to-Output Workflow (How to Reproduce)
Put `recovery_test.py` and `practice-data.csv` in the same folder, then run:
```bash
python recovery_test.py
```
The script runs all tests inside an isolated temporary directory (so your original `practice-data.csv` is never modified or deleted!) and produces:
1. `working-output.json` — Baseline SHA-256 checksum, RPO/RTO targets, and test summary.
2. `validation-template.csv` — Filled `T01`, `T02`, and `T03` validation results.

---

## 4. Validation Evidence (`validation-template.csv`)

| Test ID | Test Case | Expected Result | Observed Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **T01** | Normal input | Backup created, file loss simulated, restored file matches original SHA-256 and all 24 records. | Restored 24/24 records cleanly; SHA-256 verified. | **PASS** |
| **T02** | Missing or empty input *(synthetic)* | Missing backup file and blank `storage_gb` rejected without defaulting to `0`. | Both missing backup and blank field cleanly rejected. | **PASS** |
| **T03** | Constraint violation *(synthetic)* | Corrupted/tampered backup blocked via SHA-256 mismatch. | Restore blocked due to SHA-256 checksum mismatch. | **PASS** |

---

## 5. Assumptions & Limitations
- **Simulated sandbox:** Backups and deletions run inside a temporary local directory (`tempfile.TemporaryDirectory`) with zero real cloud accounts or production data.
- **Fictional inputs:** Uses `practice-data.csv` (24 records, 5 fields); synthetic failure cases for `T02` and `T03` are explicitly labeled inside `recovery_test.py`.
- **Single-file scope:** Demonstrates file-level backup/checksum recovery; live cloud platforms use automated snapshots, geo-redundant storage, and database point-in-time recovery (PITR).
