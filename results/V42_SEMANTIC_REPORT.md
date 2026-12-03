# SodoNetwork `v4.2.0` — Semantic AST Gates, Plan-Matrix & Blind Audit Report

- **Generated (UTC):** `2026-12-03T08:06:53.629747+00:00`
- **Environment:** `Windows 10` (`AMD64`) • Python `3.9.13`
- **Overall Result:** **`21 / 21` (`100.0%`)** • `p50 = 1.564 ms` • `p95 = 4.776 ms`

| Category | Passed / Total |
| :--- | :---: |
| `consumer_callsite` | **11 / 11** |
| `sibling_symmetry` | **4 / 4** |
| `plan_matrix` | **4 / 4** |
| `feedback_and_mcp` | **2 / 2** |

## Case-by-Case Breakdown

| Category | Case | Expected | Result | Latency (ms) |
| :--- | :--- | :---: | :---: | :---: |
| `consumer_callsite` | `omit_critical_default_param` | `BLOCK` | **PASS** | 1.564 |
| `consumer_callsite` | `explicit_kwarg_pass` | `ALLOW` | **PASS** | 1.257 |
| `consumer_callsite` | `positional_arg_pass` | `ALLOW` | **PASS** | 1.261 |
| `consumer_callsite` | `kwargs_forwarding_pass` | `ALLOW` | **PASS** | 1.33 |
| `consumer_callsite` | `benign_utility_defaults_zero_fpr` | `ALLOW` | **PASS** | 0.226 |
| `consumer_callsite` | `diff_added_sensitive_param_omission` | `BLOCK` | **PASS** | 2.006 |
| `consumer_callsite` | `cross_class_receiver_zero_fpr` | `ALLOW` | **PASS** | 2.212 |
| `consumer_callsite` | `target_class_method_omission` | `BLOCK` | **PASS** | 2.208 |
| `consumer_callsite` | `classmethod_staticmethod_valid_zero_fpr` | `ALLOW` | **PASS** | 2.617 |
| `consumer_callsite` | `classmethod_omission_blocked` | `BLOCK` | **PASS** | 2.498 |
| `consumer_callsite` | `from_pkg_import_module_omission` | `BLOCK` | **PASS** | 2.702 |
| `sibling_symmetry` | `password_reset_asymmetry_blocked` | `BLOCK` | **PASS** | 0.51 |
| `sibling_symmetry` | `symmetric_siblings_allowed` | `ALLOW` | **PASS** | 0.309 |
| `sibling_symmetry` | `delegating_sibling_allowed` | `ALLOW` | **PASS** | 0.196 |
| `sibling_symmetry` | `docstring_and_unrelated_verbs_zero_fpr` | `ALLOW` | **PASS** | 0.147 |
| `plan_matrix` | `incomplete_plan_blocked` | `BLOCK` | **PASS** | 4.724 |
| `plan_matrix` | `complete_plan_verified` | `ALLOW` | **PASS** | 1.321 |
| `plan_matrix` | `post_seal_tamper_blocked` | `BLOCK` | **PASS** | 0.541 |
| `plan_matrix` | `blind_audit_brief_yaml` | `ALLOW` | **PASS** | 4.776 |
| `feedback_and_mcp` | `non_destructive_templates_and_id_header_parse` | `ALLOW` | **PASS** | 1.841 |
| `feedback_and_mcp` | `mcp_13_tools_including_plan_matrix` | `ALLOW` | **PASS** | 103.736 |
