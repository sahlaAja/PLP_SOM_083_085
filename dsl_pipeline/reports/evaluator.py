from __future__ import annotations

from typing import Any


def _check_numeric_compat(expected: str, actual: str) -> tuple[str, str]:
    if actual == "unknown":
        return "ERROR", f"Tipe aktual untuk target '{expected}' tidak dapat dipastikan."
    if actual == "str":
        return "FAIL", f"Tipe 'str' tidak valid untuk konteks numerik '{expected}'."
    if expected == actual:
        return "PASS", f"Tipe sesuai ({expected})."
    if expected == "float" and actual == "int":
        return "PASS", "Promosi numerik 'int' -> 'float' valid."
    if expected == "int" and actual == "float":
        return "FAIL", "Penyempitan tipe 'float' -> 'int' tidak diperbolehkan."
    return "FAIL", f"Tipe '{actual}' tidak kompatibel dengan '{expected}'."


def evaluate_rule(func_name: str, rule: dict[str, Any], program_info: dict[str, Any]) -> dict[str, Any]:
    rtype = rule.get("type", "")

    if func_name not in program_info:
        return {
            "function": func_name,
            "rule_type": rtype,
            "label": f"{func_name} ({rtype})",
            "status": "ERROR",
            "reason": f"Fungsi/method '{func_name}' tidak ditemukan pada hasil ekstraksi CST.",
        }

    info = program_info[func_name]

    if rtype == "param_type":
        pname = rule["param"]
        expected = rule["expected"]
        label = f"PARAM {pname} TYPE {expected}"
        if pname not in info["params"]:
            return {
                "function": func_name,
                "rule_type": rtype,
                "label": label,
                "status": "FAIL",
                "reason": f"Parameter '{pname}' tidak ditemukan pada '{func_name}'.",
            }
        actual = info["params"][pname]
        status, reason = _check_numeric_compat(expected, actual)
        return {
            "function": func_name,
            "rule_type": rtype,
            "label": label,
            "status": status,
            "reason": reason,
        }

    if rtype == "operator":
        op = rule["operator"]
        label = f"OPERATOR {op}"
        if op in info["operators"]:
            return {
                "function": func_name,
                "rule_type": rtype,
                "label": label,
                "status": "PASS",
                "reason": f"Operator '{op}' digunakan di dalam '{func_name}'.",
            }
        return {
            "function": func_name,
            "rule_type": rtype,
            "label": label,
            "status": "FAIL",
            "reason": f"Operator '{op}' tidak ditemukan pada '{func_name}'.",
        }

    if rtype == "call_args_numeric":
        label = "CALL_ARGS NUMERIC_COMPATIBLE"
        failures: list[str] = []
        errors: list[str] = []
        for call_item in info["calls"]:
            line = call_item["line"]
            for arg in call_item["args"]:
                if arg["expected"] not in {"int", "float"}:
                    continue
                st, rsn = _check_numeric_compat(arg["expected"], arg["actual"])
                if st == "FAIL":
                    failures.append(f"baris {line}: argumen '{arg['text']}' -> {rsn}")
                elif st == "ERROR":
                    errors.append(f"baris {line}: argumen '{arg['text']}' -> {rsn}")
        if failures:
            return {
                "function": func_name,
                "rule_type": rtype,
                "label": label,
                "status": "FAIL",
                "reason": "; ".join(failures),
            }
        if errors:
            return {
                "function": func_name,
                "rule_type": rtype,
                "label": label,
                "status": "ERROR",
                "reason": "; ".join(errors),
            }
        return {
            "function": func_name,
            "rule_type": rtype,
            "label": label,
            "status": "PASS",
            "reason": "Seluruh argumen numerik pada pemanggilan fungsi kompatibel.",
        }

    if rtype == "numeric_op":
        label = "NUMERIC_OP"
        bad_ops = info["invalid_numeric_ops"]
        if bad_ops:
            detail = "; ".join(
                f"baris {item['line']}: '{item['expr']}' ({item['left']} {item['op']} {item['right']})"
                for item in bad_ops
            )
            return {
                "function": func_name,
                "rule_type": rtype,
                "label": label,
                "status": "FAIL",
                "reason": f"Operasi campuran str & numerik ditemukan: {detail}",
            }
        return {
            "function": func_name,
            "rule_type": rtype,
            "label": label,
            "status": "PASS",
            "reason": "Tidak ada operasi campuran str dengan tipe numerik.",
        }

    if rtype == "return_type":
        expected = rule["expected"]
        label = f"RETURN TYPE {expected}"
        ann = info["return_annotation"]
        actuals = info["return_actual_types"]

        if ann not in ("unknown", "None"):
            st, rsn = _check_numeric_compat(expected, ann)
            if st != "PASS":
                return {
                    "function": func_name,
                    "rule_type": rtype,
                    "label": label,
                    "status": st,
                    "reason": f"Anotasi return '->{ann}': {rsn}",
                }

        for act in actuals:
            st, rsn = _check_numeric_compat(expected, act)
            if st != "PASS":
                return {
                    "function": func_name,
                    "rule_type": rtype,
                    "label": label,
                    "status": st,
                    "reason": f"Nilai return '{act}': {rsn}",
                }

        return {
            "function": func_name,
            "rule_type": rtype,
            "label": label,
            "status": "PASS",
            "reason": f"Tipe return sesuai dengan target numerik '{expected}'.",
        }

    return {
        "function": func_name,
        "rule_type": rtype,
        "label": rtype,
        "status": "ERROR",
        "reason": f"Jenis aturan '{rtype}' tidak dikenali oleh evaluator.",
    }


def evaluate_all(rules: list[dict[str, Any]], program_info: dict[str, Any]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for block in rules:
        func_name = block.get("function", "<unknown>")
        for rule in block.get("checks", []):
            results.append(evaluate_rule(func_name, rule, program_info))
    return results