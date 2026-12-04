#!/usr/bin/env python3
"""
SodoNetwork v4.2.0 — Reproducible 45-Second Live Terminal Demo
Demonstrates (with zero mocks, using real `sodo` CLI commands):
  1. `sodo --tx-begin` snapshots 2 linked Python files (SHA-256 baseline)
  2. An AI agent quietly truncates a function (`# ... omitted for brevity ...`)
     while `python -m py_compile` silently returns Exit 0
  3. `sodo --tx-verify` catches the defect in <5 ms (`FAIL-CLOSED`)
  4. `sodo --tx-rollback` restores every file byte-for-byte in one command
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time


BILLING_ORIGINAL = '''"""Subscription billing and proration helpers."""

from decimal import Decimal, ROUND_HALF_UP


def calculate_proration(monthly_price: Decimal, days_used: int, billing_days: int = 30) -> Decimal:
    """Compute prorated charge for mid-cycle plan upgrades."""
    if billing_days <= 0:
        raise ValueError("billing_days must be positive")
    clamped = max(0, min(days_used, billing_days))
    ratio = Decimal(clamped) / Decimal(billing_days)
    return (monthly_price * ratio).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def build_invoice_summary(
    tenant_id: str,
    monthly_price: Decimal,
    days_used: int,
    tax_rate: Decimal = Decimal("0.20"),
) -> dict:
    """Build itemized invoice totals including proration and VAT."""
    subtotal = calculate_proration(monthly_price, days_used)
    tax = (subtotal * tax_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total = (subtotal + tax).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "tenant_id": tenant_id,
        "subtotal": str(subtotal),
        "tax": str(tax),
        "total": str(total),
    }
'''

ROUTES_ORIGINAL = '''"""HTTP checkout route calling subscription billing helpers."""

from decimal import Decimal
from billing_service import build_invoice_summary, calculate_proration


def handle_upgrade_preview(tenant_id: str, price_str: str, days_used: int) -> dict:
    """Return upgrade preview payload for the checkout UI."""
    price = Decimal(price_str)
    prorated = calculate_proration(price, days_used)
    summary = build_invoice_summary(tenant_id=tenant_id, monthly_price=price, days_used=days_used)
    summary["prorated_preview"] = str(prorated)
    return summary
'''

# Simulated lazy AI agent edit: syntactically valid Python, passes py_compile,
# but quietly cuts the function short with a placeholder comment and drops logic.
BILLING_TRUNCATED = '''"""Subscription billing and proration helpers."""

from decimal import Decimal, ROUND_HALF_UP


def calculate_proration(monthly_price: Decimal, days_used: int, billing_days: int = 30) -> Decimal:
    """Compute prorated charge for mid-cycle plan upgrades."""
    # ... omitted for brevity ...
    return monthly_price


def build_invoice_summary(
    tenant_id: str,
    monthly_price: Decimal,
    days_used: int,
    tax_rate: Decimal = Decimal("0.20"),
) -> dict:
    """Build itemized invoice totals including proration and VAT."""
    subtotal = calculate_proration(monthly_price, days_used)
    return {"tenant_id": tenant_id, "subtotal": str(subtotal), "total": str(subtotal)}
'''

ROUTES_TOUCHED = '''"""HTTP checkout route calling subscription billing helpers."""

from decimal import Decimal
from billing_service import build_invoice_summary, calculate_proration


def handle_upgrade_preview(tenant_id: str, price_str: str, days_used: int) -> dict:
    """Return upgrade preview payload for the checkout UI."""
    price = Decimal(price_str)
    summary = build_invoice_summary(tenant_id=tenant_id, monthly_price=price, days_used=days_used)
    summary["prorated_preview"] = str(calculate_proration(price, days_used))
    return summary
'''


def sha256_file(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run_cmd(argv, cwd: str):
    t0 = time.perf_counter()
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, shell=False, timeout=30)
    dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "latency_ms": dt_ms,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="SodoNetwork v4.2.0 45s Truncation & Atomic Rollback Demo")
    parser.add_argument("--live", action="store_true", help="Print paced live terminal playback")
    parser.add_argument("--json-log", default=None, help="Write captured real run transcript JSON to path")
    args = parser.parse_args()

    tmp = tempfile.mkdtemp(prefix="sodo_demo_45s_")
    try:
        billing_p = os.path.join(tmp, "billing_service.py")
        routes_p = os.path.join(tmp, "checkout_routes.py")
        with open(billing_p, "w", encoding="utf-8", newline="\n") as f:
            f.write(BILLING_ORIGINAL)
        with open(routes_p, "w", encoding="utf-8", newline="\n") as f:
            f.write(ROUTES_ORIGINAL)

        sha_before = {
            "billing_service.py": sha256_file(billing_p),
            "checkout_routes.py": sha256_file(routes_p),
        }
        sodo_cmd = [sys.executable, "-m", "sodonetwork"]

        steps = []

        # Step 1: Atomic TX Begin
        r1 = run_cmd(sodo_cmd + ["--tx-begin", "billing_service.py", "checkout_routes.py", "--offline"], tmp)
        assert r1["returncode"] == 0, f"tx-begin failed: {r1}"
        steps.append({
            "step": 1,
            "title": "1. Snapshot & Scope Lock",
            "display_cmd": "sodo --tx-begin billing_service.py checkout_routes.py --offline",
            **r1,
            "hashes": dict(sha_before),
        })

        # Step 2: AI Agent silently truncates billing_service.py + touches checkout_routes.py; py_compile passes!
        with open(billing_p, "w", encoding="utf-8", newline="\n") as f:
            f.write(BILLING_TRUNCATED)
        with open(routes_p, "w", encoding="utf-8", newline="\n") as f:
            f.write(ROUTES_TOUCHED)

        sha_mutated = {
            "billing_service.py": sha256_file(billing_p),
            "checkout_routes.py": sha256_file(routes_p),
        }
        r2 = run_cmd([sys.executable, "-m", "py_compile", "billing_service.py", "checkout_routes.py"], tmp)
        assert r2["returncode"] == 0, f"py_compile unexpectedly failed: {r2}"
        steps.append({
            "step": 2,
            "title": "2. Agent Cuts Function Short -> Compiler Passes Silently",
            "display_cmd": "python -m py_compile billing_service.py checkout_routes.py",
            "mutated_snippet": "def calculate_proration(...):\n    # ... omitted for brevity ...\n    return monthly_price",
            **r2,
            "hashes": dict(sha_mutated),
        })

        # Step 3: SodoNetwork catches the AST-valid truncation immediately
        r3 = run_cmd(sodo_cmd + ["--tx-verify"], tmp)
        combined_r3 = (r3["stdout"] + "\n" + r3["stderr"])
        assert r3["returncode"] != 0 and "Lazy LLM truncation detected" in combined_r3, f"tx-verify did not block: {r3}"
        steps.append({
            "step": 3,
            "title": "3. SodoNetwork Catches Silent Truncation (FAIL-CLOSED)",
            "display_cmd": "sodo --tx-verify",
            **r3,
        })

        # Step 4: One-command byte-exact atomic rollback
        r4 = run_cmd(sodo_cmd + ["--tx-rollback"], tmp)
        assert r4["returncode"] == 0, f"tx-rollback failed: {r4}"
        sha_after = {
            "billing_service.py": sha256_file(billing_p),
            "checkout_routes.py": sha256_file(routes_p),
        }
        assert sha_after == sha_before, f"SHA mismatch after rollback: {sha_before} != {sha_after}"
        steps.append({
            "step": 4,
            "title": "4. One-Command Byte-Exact Atomic Rollback",
            "display_cmd": "sodo --tx-rollback",
            **r4,
            "hashes": dict(sha_after),
            "byte_exact_restored": True,
        })

        transcript = {
            "sodonetwork_version": "4.2.0",
            "sha_before": sha_before,
            "sha_mutated": sha_mutated,
            "sha_after": sha_after,
            "byte_exact_restored": sha_after == sha_before,
            "steps": steps,
        }

        if args.json_log:
            os.makedirs(os.path.dirname(os.path.abspath(args.json_log)), exist_ok=True)
            with open(args.json_log, "w", encoding="utf-8") as jf:
                json.dump(transcript, jf, indent=2)

        pause = 2.0 if args.live else 0.0
        for st in steps:
            print(f"\n=== {st['title']} ===")
            if st.get("mutated_snippet"):
                print("[AI Agent Edit] billing_service.py:")
                for ln in st["mutated_snippet"].splitlines():
                    print(f"  {ln}")
            print(f"$ {st['display_cmd']}")
            if st["stdout"].strip():
                print(st["stdout"].strip())
            if st["stderr"].strip():
                print(st["stderr"].strip())
            print(f"-> Exit code: {st['returncode']} ({st['latency_ms']} ms)")
            if pause:
                time.sleep(pause)

        print("\n[DEMO VERIFIED] Both files restored byte-for-byte:")
        for fn in ("billing_service.py", "checkout_routes.py"):
            print(f"  {fn}: {sha_before[fn][:16]} == {sha_after[fn][:16]} (EXACT MATCH)")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
