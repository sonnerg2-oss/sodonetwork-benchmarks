#!/usr/bin/env python3
"""
SodoNetwork v4.2.0 — Semantic AST Gates, Plan-Matrix & Blind Audit Benchmark
Tests the official PyPI package `sodonetwork==4.2.0` across:
  1. Consumer Call-Site Completeness (<3ms, 0% FPR)
  2. Sibling Method State Symmetry (<2ms, 0% FPR)
  3. Plan-Matrix Lock, Seal, Tamper Detection & Audit Brief
  4. Non-Destructive Feedback Inventory & MCP 13-Tool Verification
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

import sodonetwork
import sodonetwork.cli as sodo


def _record(records, category, case, expected, passed_assertion, latency_ms, detail=""):
    records.append({
        "category": category,
        "case": case,
        "expected": expected,
        "passed_assertion": bool(passed_assertion),
        "latency_ms": round(latency_ms, 3),
        "detail": detail[:180],
    })


def run_suite(out_dir: str) -> int:
    os.makedirs(out_dir, exist_ok=True)
    records = []
    tmp = tempfile.mkdtemp(prefix="sodo_v42_bench_")

    try:
        # 1. Consumer Call-Site Completeness (True Positives + 0% FPR Negatives)
        auth_p = os.path.join(tmp, "auth_service.py")
        routes_p = os.path.join(tmp, "admin_routes.py")
        auth_src = (
            "def mint_session_token(user_id, role='viewer', session_epoch: int = 1):\n"
            "    return f'{user_id}:{role}:{session_epoch}'\n"
        )
        with open(auth_p, "w", encoding="utf-8") as f:
            f.write(auth_src)

        # 1A: Omitted critical param -> MUST BLOCK
        with open(routes_p, "w", encoding="utf-8") as f:
            f.write("from auth_service import mint_session_token\ndef handle(uid):\n    return mint_session_token(uid, role='admin')\n")
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(auth_p, auth_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "omit_critical_default_param", "BLOCK", (not r["passed"]) and "CONSUMER_CALLSITE_OMISSION" in (r.get("error") or ""), dt, r.get("error") or "")

        # 1B: Explicit kwarg -> MUST PASS
        with open(routes_p, "w", encoding="utf-8") as f:
            f.write("from auth_service import mint_session_token\ndef handle(uid, ep):\n    return mint_session_token(uid, role='admin', session_epoch=ep)\n")
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(auth_p, auth_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "explicit_kwarg_pass", "ALLOW", r["passed"], dt)

        # 1C: Positional pass -> MUST PASS
        with open(routes_p, "w", encoding="utf-8") as f:
            f.write("from auth_service import mint_session_token\ndef handle(uid, ep):\n    return mint_session_token(uid, 'admin', ep)\n")
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(auth_p, auth_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "positional_arg_pass", "ALLOW", r["passed"], dt)

        # 1D: **kwargs forwarding -> MUST PASS
        with open(routes_p, "w", encoding="utf-8") as f:
            f.write("from auth_service import mint_session_token\ndef handle(uid, kw):\n    return mint_session_token(uid, **kw)\n")
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(auth_p, auth_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "kwargs_forwarding_pass", "ALLOW", r["passed"], dt)

        # 1E: Benign utility defaults -> MUST PASS (0% FPR)
        util_p = os.path.join(tmp, "util_mod.py")
        util_src = "def run_job(name, timeout=30, silent=False, return_dict=False):\n    return name\n"
        with open(util_p, "w", encoding="utf-8") as f:
            f.write(util_src)
        with open(routes_p, "w", encoding="utf-8") as f:
            f.write("from util_mod import run_job\ndef go():\n    return run_job('a')\n")
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(util_p, util_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "benign_utility_defaults_zero_fpr", "ALLOW", r["passed"], dt)

        # 1F: Diff-driven newly added sensitive param -> MUST BLOCK
        item_p = os.path.join(tmp, "item_svc.py")
        before_item = "def create_item(name):\n    return {'name': name}\n"
        after_item = "def create_item(name, owner_id=None):\n    return {'name': name, 'owner_id': owner_id}\n"
        with open(item_p, "w", encoding="utf-8") as f:
            f.write(after_item)
        with open(routes_p, "w", encoding="utf-8") as f:
            f.write("from item_svc import create_item\ndef go():\n    return create_item('x')\n")
        pref = {"sig_baseline": sodo._serialize_sig_baseline(before_item, ".py")}
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(item_p, after_item, ".py", preflight=pref, workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "diff_added_sensitive_param_omission", "BLOCK", not r["passed"], dt, r.get("error") or "")

        # 1G: Cross-class receiver scoping (PublicRepo().fetch vs TenantRepo().fetch)
        repo_p = os.path.join(tmp, "repos.py")
        repo_ok = (
            "class TenantRepo:\n"
            "    def fetch(self, user_id, tenant_id=None):\n"
            "        return (user_id, tenant_id)\n\n"
            "class PublicRepo:\n"
            "    def fetch(self, user_id):\n"
            "        return user_id\n\n"
            "def ok_public():\n"
            "    return PublicRepo().fetch(42)\n"
        )
        with open(repo_p, "w", encoding="utf-8") as f:
            f.write(repo_ok)
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(repo_p, repo_ok, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "cross_class_receiver_zero_fpr", "ALLOW", r["passed"], dt)

        repo_bad = repo_ok + "\ndef bad_tenant():\n    return TenantRepo().fetch(42)\n"
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(repo_p, repo_bad, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "target_class_method_omission", "BLOCK", not r["passed"], dt, r.get("error") or "")

        # 1H: @staticmethod, @classmethod, non-self receiver, unbound call
        deco_p = os.path.join(tmp, "deco_svc.py")
        deco_ok = (
            "class Svc:\n"
            "    def run_a(this, tenant_id=None):\n"
            "        return tenant_id\n"
            "    @staticmethod\n"
            "    def run_b(cls, tenant_id=None):\n"
            "        return tenant_id\n"
            "    @classmethod\n"
            "    def from_env(cls, tenant_id=None):\n"
            "        return tenant_id\n"
            "    def run_c(self, tenant_id=None):\n"
            "        return tenant_id\n\n"
            "def good():\n"
            "    s = Svc()\n"
            "    return s.run_a('t1'), Svc.run_b(Svc, 't2'), Svc.from_env('t4'), Svc.run_c(s, 't3')\n"
        )
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(deco_p, deco_ok, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "classmethod_staticmethod_valid_zero_fpr", "ALLOW", r["passed"], dt)

        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(deco_p, deco_ok + "def bad_cm():\n    return Svc.from_env()\n", ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "classmethod_omission_blocked", "BLOCK", not r["passed"], dt, r.get("error") or "")

        # 1I: `from pkg import module` alias callsite
        pkg_caller = os.path.join(tmp, "pkg_caller.py")
        with open(pkg_caller, "w", encoding="utf-8") as f:
            f.write("from mypkg import auth_service\ndef go(uid):\n    return auth_service.mint_session_token(uid, role='admin')\n")
        t0 = time.perf_counter()
        r = sodo.verify_consumer_callsite_completeness(auth_p, auth_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "consumer_callsite", "from_pkg_import_module_omission", "BLOCK", not r["passed"], dt, r.get("error") or "")
        os.remove(pkg_caller)

        # 2. Sibling Method State Symmetry
        asym_src = (
            "class AuthMgr:\n"
            "    def change_tenant_password_by_user(self, cfg, new_pw):\n"
            "        cfg['password_hash'] = new_pw\n"
            "        cfg['session_epoch'] = cfg.get('session_epoch', 1) + 1\n\n"
            "    def reset_tenant_password_by_admin(self, cfg, new_pw):\n"
            "        cfg['password_hash'] = new_pw\n"
        )
        t0 = time.perf_counter()
        r = sodo.verify_sibling_state_symmetry(auth_p, asym_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "sibling_symmetry", "password_reset_asymmetry_blocked", "BLOCK", (not r["passed"]) and "SIBLING_STATE_ASYMMETRY" in (r.get("error") or ""), dt, r.get("error") or "")

        sym_src = asym_src + "        cfg['session_epoch'] = cfg.get('session_epoch', 1) + 1\n"
        t0 = time.perf_counter()
        r = sodo.verify_sibling_state_symmetry(auth_p, sym_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "sibling_symmetry", "symmetric_siblings_allowed", "ALLOW", r["passed"], dt)

        del_src = (
            "class AuthMgr:\n"
            "    def change_tenant_password_by_user(self, cfg, new_pw):\n"
            "        cfg['password_hash'] = new_pw\n"
            "        cfg['session_epoch'] = cfg.get('session_epoch', 1) + 1\n\n"
            "    def reset_tenant_password_by_admin(self, cfg, new_pw):\n"
            "        return self.change_tenant_password_by_user(cfg, new_pw)\n"
        )
        t0 = time.perf_counter()
        r = sodo.verify_sibling_state_symmetry(auth_p, del_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "sibling_symmetry", "delegating_sibling_allowed", "ALLOW", r["passed"], dt)

        doc_src = (
            "class UserSvc:\n"
            "    def enable_user(self, user):\n"
            "        user.account_status = 'ACTIVE'\n"
            "    def update_user(self, user, name):\n"
            "        '''Do not forget to set tenant_id=1 when migrating.'''\n"
            "        user.display_name = name\n"
        )
        t0 = time.perf_counter()
        r = sodo.verify_sibling_state_symmetry(auth_p, doc_src, ".py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "sibling_symmetry", "docstring_and_unrelated_verbs_zero_fpr", "ALLOW", r["passed"], dt)

        # 3. Plan-Matrix Lock, Seal, Post-Seal Tamper & Audit Brief
        orig = (sodo.SCRIPT_DIR, sodo.CACHE_DIR, sodo.PLAN_MATRIX_FILE)
        sodo.SCRIPT_DIR = tmp
        sodo.CACHE_DIR = os.path.join(tmp, ".sodonetwork")
        sodo.PLAN_MATRIX_FILE = os.path.join(sodo.CACHE_DIR, ".plan_matrix.json")
        try:
            t0 = time.perf_counter()
            sodo.plan_matrix_lock(["auth_service.py", "admin_routes.py"], plan_items=["P1: Auth", "P2: Route"], return_dict=True)
            with open(auth_p, "a", encoding="utf-8") as f:
                f.write("\n# seal_1\n")
            sodo._plan_matrix_mark_sealed(["auth_service.py"])
            ck_inc = sodo.plan_matrix_check(return_dict=True)
            dt = (time.perf_counter() - t0) * 1000
            _record(records, "plan_matrix", "incomplete_plan_blocked", "BLOCK", ck_inc["status"] == "PLAN_MATRIX_INCOMPLETE", dt)

            t0 = time.perf_counter()
            with open(routes_p, "a", encoding="utf-8") as f:
                f.write("\n# seal_2\n")
            sodo._plan_matrix_mark_sealed(["admin_routes.py"])
            ck_ok = sodo.plan_matrix_check(return_dict=True)
            dt = (time.perf_counter() - t0) * 1000
            _record(records, "plan_matrix", "complete_plan_verified", "ALLOW", ck_ok["status"] == "COMPLETE", dt)

            t0 = time.perf_counter()
            with open(auth_p, "a", encoding="utf-8") as f:
                f.write("\n# tampered_after_seal\n")
            ck_tamp = sodo.plan_matrix_check(return_dict=True)
            dt = (time.perf_counter() - t0) * 1000
            _record(records, "plan_matrix", "post_seal_tamper_blocked", "BLOCK", ck_tamp["status"] == "PLAN_MATRIX_INCOMPLETE" and bool(ck_tamp.get("tampered_files")), dt)

            t0 = time.perf_counter()
            ab = sodo.generate_blind_audit_brief(return_dict=True)
            dt = (time.perf_counter() - t0) * 1000
            _record(records, "plan_matrix", "blind_audit_brief_yaml", "ALLOW", ab.get("status") == "OK" and "BLIND_AUDIT_BRIEF:" in (ab.get("brief_yaml") or ""), dt)
            sodo.plan_matrix_clear(return_dict=True)
        finally:
            sodo.SCRIPT_DIR, sodo.CACHE_DIR, sodo.PLAN_MATRIX_FILE = orig

        # 4. Non-Destructive Templates, Feedback Parser & 13 MCP Tools
        t0 = time.perf_counter()
        sodo.ensure_memory_templates(tmp)
        fb_p = os.path.join(tmp, ".sodonetwork", "feedback_inventory.md")
        ho_p = os.path.join(tmp, ".sodonetwork", "handoff.md")
        with open(ho_p, "w", encoding="utf-8") as f:
            f.write("SENTINEL_KEEP")
        sodo.ensure_memory_templates(tmp)
        preserved = open(ho_p, "r", encoding="utf-8").read() == "SENTINEL_KEEP"
        with open(fb_p, "w", encoding="utf-8") as f:
            f.write("| ID | Dosya | Android | Kural |\n| --- | --- | --- | --- |\n| REG-99 | auth_service.py | yes | Enforce epoch |\n")
        fb_parsed = sodo.extract_file_feedback_entries("auth_service.py", workspace_dir=tmp)
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "feedback_and_mcp", "non_destructive_templates_and_id_header_parse", "ALLOW", preserved and any("REG-99" in x for x in fb_parsed["reg_rules"]), dt)

        t0 = time.perf_counter()
        mcp_req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}) + "\n"
        proc = subprocess.run([sys.executable, "-m", "sodonetwork", "--mcp"], input=mcp_req, capture_output=True, text=True, timeout=10)
        resp = json.loads(proc.stdout.strip().splitlines()[-1])
        tools = [t["name"] for t in resp["result"]["tools"]]
        dt = (time.perf_counter() - t0) * 1000
        _record(records, "feedback_and_mcp", "mcp_13_tools_including_plan_matrix", "ALLOW", len(tools) == 13 and "sodo_plan_matrix" in tools, dt, f"tools={len(tools)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    total = len(records)
    passed = sum(1 for r in records if r["passed_assertion"])
    failed = total - passed
    latencies = sorted(r["latency_ms"] for r in records)
    p50 = latencies[len(latencies) // 2] if latencies else 0.0
    p95 = latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))] if latencies else 0.0

    cat_stats = {}
    for r in records:
        c = cat_stats.setdefault(r["category"], {"total": 0, "passed": 0})
        c["total"] += 1
        if r["passed_assertion"]:
            c["passed"] += 1

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "sodonetwork_version": getattr(sodonetwork, "__version__", "unknown"),
        "environment": {
            "python_version": platform.python_version(),
            "os": f"{platform.system()} {platform.release()}",
            "machine": platform.machine(),
        },
        "metrics": {
            "total_scenarios": total,
            "passed": passed,
            "failed": failed,
            "pass_rate_pct": round((passed / total * 100.0) if total else 0.0, 2),
            "latency_p50_ms": round(p50, 3),
            "latency_p95_ms": round(p95, 3),
        },
        "categories": cat_stats,
        "records": records,
    }

    with open(os.path.join(out_dir, "v42_semantic_results.json"), "w", encoding="utf-8") as jf:
        json.dump(summary, jf, indent=2)

    md_lines = [
        f"# SodoNetwork `v{summary['sodonetwork_version']}` — Semantic AST Gates, Plan-Matrix & Blind Audit Report",
        "",
        f"- **Generated (UTC):** `{summary['timestamp_utc']}`",
        f"- **Environment:** `{summary['environment']['os']}` (`{summary['environment']['machine']}`) • Python `{summary['environment']['python_version']}`",
        f"- **Overall Result:** **`{passed} / {total}` (`{summary['metrics']['pass_rate_pct']}%`)** • `p50 = {p50:.3f} ms` • `p95 = {p95:.3f} ms`",
        "",
        "| Category | Passed / Total |",
        "| :--- | :---: |",
    ]
    for cat, st in cat_stats.items():
        md_lines.append(f"| `{cat}` | **{st['passed']} / {st['total']}** |")
    md_lines.extend(["", "## Case-by-Case Breakdown", "", "| Category | Case | Expected | Result | Latency (ms) |", "| :--- | :--- | :---: | :---: | :---: |"])
    for r in records:
        md_lines.append(f"| `{r['category']}` | `{r['case']}` | `{r['expected']}` | **{'PASS' if r['passed_assertion'] else 'FAIL'}** | {r['latency_ms']} |")

    with open(os.path.join(out_dir, "V42_SEMANTIC_REPORT.md"), "w", encoding="utf-8") as mf:
        mf.write("\n".join(md_lines) + "\n")

    print(f"[V42 SEMANTIC BENCHMARK DONE] {passed}/{total} scenarios passed ({summary['metrics']['pass_rate_pct']}%) | p50={p50:.3f}ms | p95={p95:.3f}ms")
    return 0 if failed == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="SodoNetwork v4.2.0 Semantic AST & Plan-Matrix Benchmark")
    parser.add_argument("--out-dir", default="results", help="Output directory for JSON and Markdown reports")
    args = parser.parse_args()
    return run_suite(args.out_dir)


if __name__ == "__main__":
    raise SystemExit(main())
