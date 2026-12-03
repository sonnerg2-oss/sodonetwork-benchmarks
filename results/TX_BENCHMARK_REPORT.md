# SodoNetwork `v4.2.0` — Multi-File TX & Cross-Link Benchmark Report

- **Generated (UTC):** `2026-12-03T08:06:53.372430+00:00`
- **Environment:** `Windows 10` (`AMD64`) • Python `3.9.13`
- **Overall Result:** **`32 / 32` (`100.0%`)** • `p50 = 0.908 ms` • `p95 = 102.059 ms`

| Category | Passed / Total |
| :--- | :---: |
| `polyglot_hanging_code` | **7 / 7** |
| `polyglot_clean_control` | **7 / 7** |
| `cross_link_broken_blocked` | **6 / 6** |
| `cross_link_coordinated_pass` | **6 / 6** |
| `atomic_rollback` | **3 / 3** |
| `scope_and_honesty` | **3 / 3** |

## Case-by-Case Breakdown

| Category | Case | Expected | Result | Latency (ms) |
| :--- | :--- | :---: | :---: | :---: |
| `polyglot_hanging_code` | `broken.kt` | `BLOCK` | **PASS** | 0.183 |
| `polyglot_hanging_code` | `broken.ts` | `BLOCK` | **PASS** | 0.168 |
| `polyglot_hanging_code` | `broken.go` | `BLOCK` | **PASS** | 0.157 |
| `polyglot_hanging_code` | `broken.rs` | `BLOCK` | **PASS** | 0.165 |
| `polyglot_hanging_code` | `broken.php` | `BLOCK` | **PASS** | 0.168 |
| `polyglot_hanging_code` | `broken.json` | `BLOCK` | **PASS** | 0.265 |
| `polyglot_hanging_code` | `broken.py` | `BLOCK` | **PASS** | 0.344 |
| `polyglot_clean_control` | `clean.kt` | `PASS` | **PASS** | 0.817 |
| `polyglot_clean_control` | `clean.ts` | `PASS` | **PASS** | 0.539 |
| `polyglot_clean_control` | `clean.go` | `PASS` | **PASS** | 0.553 |
| `polyglot_clean_control` | `clean.rs` | `PASS` | **PASS** | 0.534 |
| `polyglot_clean_control` | `clean.php` | `PASS` | **PASS** | 0.535 |
| `polyglot_clean_control` | `clean.json` | `PASS` | **PASS** | 0.516 |
| `polyglot_clean_control` | `clean.py` | `PASS` | **PASS** | 0.779 |
| `cross_link_broken_blocked` | `typescript:x_auth.ts->x_checkout.ts` | `BLOCK` | **PASS** | 5.277 |
| `cross_link_coordinated_pass` | `typescript:x_auth.ts+x_checkout.ts` | `PASS` | **PASS** | 5.727 |
| `cross_link_broken_blocked` | `python:x_billing.py->x_api.py` | `BLOCK` | **PASS** | 55.597 |
| `cross_link_coordinated_pass` | `python:x_billing.py+x_api.py` | `PASS` | **PASS** | 102.059 |
| `cross_link_broken_blocked` | `php:x_ledger.php->x_handler.php` | `BLOCK` | **PASS** | 70.743 |
| `cross_link_coordinated_pass` | `php:x_ledger.php+x_handler.php` | `PASS` | **PASS** | 132.153 |
| `cross_link_broken_blocked` | `kotlin:XTokenGuard.kt->XCheckoutScreen.kt` | `BLOCK` | **PASS** | 7.114 |
| `cross_link_coordinated_pass` | `kotlin:XTokenGuard.kt+XCheckoutScreen.kt` | `PASS` | **PASS** | 9.121 |
| `cross_link_broken_blocked` | `go:x_signer.go->x_router.go` | `BLOCK` | **PASS** | 7.562 |
| `cross_link_coordinated_pass` | `go:x_signer.go+x_router.go` | `PASS` | **PASS** | 7.276 |
| `cross_link_broken_blocked` | `rust:x_vault.rs->x_worker.rs` | `BLOCK` | **PASS** | 6.722 |
| `cross_link_coordinated_pass` | `rust:x_vault.rs+x_worker.rs` | `PASS` | **PASS** | 7.292 |
| `atomic_rollback` | `multi_file_sha256_restore` | `RESTORE_EXACT` | **PASS** | 2.657 |
| `atomic_rollback` | `orphan_new_file_cleanup` | `DELETED` | **PASS** | 2.657 |
| `atomic_rollback` | `commit_auto_rollback_on_hanging_code` | `AUTO_ROLLED_BACK` | **PASS** | 7.374 |
| `scope_and_honesty` | `forbidden_scope:core/data/secret.py` | `BLOCK` | **PASS** | 0.908 |
| `scope_and_honesty` | `forbidden_scope:infra/deploy.yml` | `BLOCK` | **PASS** | 0.746 |
| `scope_and_honesty` | `honest_queue_unverified_no_fake_ast` | `UNVERIFIED` | **PASS** | 0.435 |
