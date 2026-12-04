from __future__ import annotations

from typing import Any


def generate_report(results: list[dict[str, Any]]) -> None:
    passed = sum(1 for item in results if item.get("status") == "PASS")
    failed = sum(1 for item in results if item.get("status") == "FAIL")
    errored = sum(1 for item in results if item.get("status") == "ERROR")
    total = len(results)

    print("=== STATIC CODE ANALYSIS REPORT (TREE-SITTER + LARK DSL) ===")
    current_func: str | None = None
    for item in results:
        fn = item.get("function", "<unknown>")
        if fn != current_func:
            current_func = fn
            print(f"\n[{current_func}]")
        status = item.get("status", "ERROR")
        label = item.get("label", "")
        reason = item.get("reason", "")
        print(f"  - {label:<30} : {status:<5} ({reason})")

    print("\n" + "=" * 62)
    print(f"Summary -> PASS: {passed} | FAIL: {failed} | ERROR: {errored}")
    print(f"Final result: {passed}/{total} rules passed")
    print("=" * 62)