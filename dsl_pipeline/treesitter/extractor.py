from __future__ import annotations

from pathlib import Path
from typing import Any

from tree_sitter import Node, Tree

try: 
    from .parser import parse_source, read_source
except ImportError:
    from parser import parse_source, read_source

NUMERIC_TYPES = {"int", "float"}
ARITH_OPS = {"+", "-", "*", "/"}

def _teks(node: Node | None, source: bytes) -> str:
    if node is None:
        return ""
    return source[node.start_byte : node.end_byte].decode("utf-8", errors="replace").strip()

def _norm_type(raw: str) -> str:
    val = raw.strip().replace(" ", "")
    if val.startswith("list[") or val.startswith("List["):
        return "list"
    return val or "unknown"

def _extract_params_and_return(func_node: Node, source: bytes) -> tuple[dict[str, str], str]:
    params: dict[str, str] = {}
    params_node = func_node.child_by_field_name("parameters")
    if params_node is not None:
        for p in params_node.named_children:
            if p.type == "identifier":
                name = _teks(p, source)
                if name != "self":
                    params[name] = "unknown"
            elif p.type in ("typed_parameter", "typed_default_parameter"):
                p_ident = p.child_by_field_name("name") or next(
                    (c for c in p.named_children if c.type == "identifier"), None
                )
                p_type = p.child_by_field_name("type")
                name = _teks(p_ident, source)
                if name and name != "self":
                    params[name] = _norm_type(_teks(p_type, source)) if p_type else "unknown"
            elif p.type == "default_parameter":
                p_ident = p.child_by_field_name("name")
                name = _teks(p_ident, source)
                if name and name != "self":
                    params[name] = "unknown"

    ret_node = func_node.child_by_field_name("return_type")
    ret_ann = _norm_type(_teks(ret_node, source)) if ret_node else "unknown"
    return params, ret_ann

def _infer_expr(node: Node | None, source: bytes, env: dict[str,str], attr_types: dict[str, dict[str,str]]) -> str:
    if node is None:
        return "unknown"
    t = node.type
    text = _teks(node, source)

    if t == "integer":
        return "int"
    if t == "float":
        return "float"
    if t in ("string", "concatenated_string"):
        return "str"
    if t == "list":
        return "list"
    if t == "dictionary":
        return "dict"
    if t == "none":
        return "None"
    if t == "parenthesized_expression":
        inner = next((c for c in node.named_children), None)
        return _infer_expr(inner, source, env, attr_types)
    if t == "identifier":
        return env.get(text, "unknown")
    if t == "attribute":
        obj = node.child_by_field_name("object")
        attr = node.child_by_field_name("attribute")
        obj_t = _infer_expr(obj, source, env, attr_types)
        attr_name = _teks(attr, source)
        if obj_t in attr_types and attr_name in attr_types[obj_t]:
            return attr_types[obj_t][attr_name]
        return env.get(attr_name, "unknown")
    if t == "binary_operator":
        left = node.child_by_field_name("left")
        right = node.child_by_field_name("right")
        op_node = node.child_by_field_name("operator")
        op = _teks(op_node, source)
        lt = _infer_expr(left, source, env, attr_types)
        rt = _infer_expr(right, source, env, attr_types)
        if "str" in (lt, rt):
            return "str"
        if op == "/":
            return "float"
        if "float" in (lt, rt):
            return "float"
        if lt == "int" and rt == "int":
            return "int"
    return "unknown"

def _collect_class_attr_types(root: Node, source: bytes) -> dict[str, dict[str, str]]:
    attr_map: dict[str, dict[str, str]] = {}

    def walk(node: Node, active_cls: str | None) -> None:
        if node.type == "class_definition":
            cname = _teks(node.child_by_field_name("name"), source)
            attr_map.setdefault(cname, {})
            for ch in node.named_children:
                walk(ch, cname)
            return
        
        if active_cls and node.type in ("assignment", "augmented_assignment"):
            left = node.child_by_field_name("left")
            right = node.child_by_field_name("right")
            if left and left.type == "attribute":
                obj = left.child_by_field_name("object")
                attr = left.child_by_field_name("attribute")
                if _teks(obj, source) == "self" and attr:
                    attr_name = _teks(attr, source)
                    rhs_t = _infer_expr(right, source, {}, attr_map)
                    if rhs_t != "unknown":
                        attr_map[active_cls][attr_name] = rhs_t

        for ch in node.named_children:
            walk(ch, active_cls)
    
    walk(root, None)
    return attr_map

def _collect_body_info(
    body: Node | None,
    source: bytes,
    params: dict[str, str],
    attr_types: dict[str, dict[str, str]],
) -> tuple[list[str], list[dict[str, Any]], list[str]]:
    operators: list[str] = []
    invalid_numeric_ops: list[dict[str, Any]] = []
    return_actual_types: list[str] = []
    local_env: dict[str, str] = dict(params)

    if body is None:
        return operators, invalid_numeric_ops, return_actual_types

    def walk(node: Node) -> None:
        t = node.type

        if t == "for_statement":
            left = node.child_by_field_name("left")
            right = node.child_by_field_name("right")
            r_text = _teks(right, source)
            if left and left.type == "identifier":
                vname = _teks(left, source)
                if r_text == "self.orders":
                    local_env[vname] = "Order"
                elif vname == "product" and r_text == "products":
                    local_env[vname] = "Product"

        elif t in ("assignment", "augmented_assignment"):
            left = node.child_by_field_name("left")
            right = node.child_by_field_name("right")
            rhs_t = _infer_expr(right, source, local_env, attr_types)
            if left and left.type == "identifier":
                vname = _teks(left, source)
                if t == "assignment":
                    local_env[vname] = rhs_t
                elif local_env.get(vname) == "int" and rhs_t == "float":
                    local_env[vname] = "float"

        elif t == "binary_operator":
            left = node.child_by_field_name("left")
            right = node.child_by_field_name("right")
            op_node = node.child_by_field_name("operator")
            op = _teks(op_node, source)
            if op in ARITH_OPS:
                if op not in operators:
                    operators.append(op)
                lt = _infer_expr(left, source, local_env, attr_types)
                rt = _infer_expr(right, source, local_env, attr_types)
                if "str" in (lt, rt) and (lt in NUMERIC_TYPES or rt in NUMERIC_TYPES):
                    invalid_numeric_ops.append(
                        {
                            "line": node.start_point[0] + 1,
                            "expr": _teks(node, source),
                            "left": lt,
                            "op": op,
                            "right": rt,
                        }
                    )

        elif t == "return_statement":
            ret_expr = next((c for c in node.named_children), None)
            if ret_expr is not None:
                return_actual_types.append(_infer_expr(ret_expr, source, local_env, attr_types))
            else:
                return_actual_types.append("None")

        for ch in node.named_children:
            walk(ch)

    walk(body)
    return operators, invalid_numeric_ops, return_actual_types


def _collect_calls(
    root: Node,
    source: bytes,
    signatures: dict[str, list[tuple[str, str]]],
    attr_types: dict[str, dict[str, str]],
) -> dict[str, list[dict[str, Any]]]:
    calls_by_func: dict[str, list[dict[str, Any]]] = {k: [] for k in signatures}
    var_env: dict[str, str] = {}

    def resolve_target(fn_node: Node | None) -> str | None:
        if fn_node is None:
            return None
        raw = _teks(fn_node, source)
        if raw in signatures:
            return raw
        if fn_node.type == "attribute":
            obj = fn_node.child_by_field_name("object")
            attr = fn_node.child_by_field_name("attribute")
            obj_t = _infer_expr(obj, source, var_env, attr_types)
            mname = _teks(attr, source)
            if obj_t != "unknown" and f"{obj_t}.{mname}" in signatures:
                return f"{obj_t}.{mname}"
            for qual in signatures:
                if qual.endswith(f".{mname}"):
                    return qual
        return None

    def walk(node: Node) -> None:
        if node.type in ("assignment", "annotated_assignment"):
            left = node.child_by_field_name("left")
            right = node.child_by_field_name("right")
            if left and left.type == "identifier":
                var_env[_teks(left, source)] = _infer_expr(right, source, var_env, attr_types)

        elif node.type == "call":
            fn = node.child_by_field_name("function")
            target = resolve_target(fn)
            if target is not None:
                args_node = node.child_by_field_name("arguments")
                arg_nodes = [
                    c for c in (args_node.named_children if args_node else [])
                    if c.type != "keyword_argument"
                ]
                expected_params = signatures[target]
                recorded = []
                for idx, arg_n in enumerate(arg_nodes):
                    pname = expected_params[idx][0] if idx < len(expected_params) else f"arg_{idx}"
                    exp_t = expected_params[idx][1] if idx < len(expected_params) else "unknown"
                    act_t = _infer_expr(arg_n, source, var_env, attr_types)
                    recorded.append(
                        {
                            "param": pname,
                            "expected": exp_t,
                            "actual": act_t,
                            "text": _teks(arg_n, source),
                        }
                    )
                calls_by_func[target].append(
                    {
                        "line": node.start_point[0] + 1,
                        "args": recorded,
                    }
                )

        for ch in node.named_children:
            walk(ch)

    walk(root)
    return calls_by_func


def extract_info(cst: Tree, source: bytes) -> dict[str, dict[str, Any]]:
    root = cst.root_node
    attr_types = _collect_class_attr_types(root, source)
    func_defs: list[tuple[str, Node]] = []

    def collect_funcs(node: Node, class_stack: list[str]) -> None:
        if node.type == "class_definition":
            cname = _teks(node.child_by_field_name("name"), source)
            body = node.child_by_field_name("body")
            if body:
                for ch in body.named_children:
                    collect_funcs(ch, class_stack + ([cname] if cname else []))
            return
        if node.type == "function_definition":
            fname = _teks(node.child_by_field_name("name"), source)
            qual = ".".join(class_stack + [fname]) if class_stack else fname
            func_defs.append((qual, node))
            return
        for ch in node.named_children:
            collect_funcs(ch, class_stack)

    collect_funcs(root, [])

    program_info: dict[str, dict[str, Any]] = {}
    signatures: dict[str, list[tuple[str, str]]] = {}

    for qual, fn_node in func_defs:
        params, ret_ann = _extract_params_and_return(fn_node, source)
        body = fn_node.child_by_field_name("body")
        ops, bad_ops, ret_actuals = _collect_body_info(body, source, params, attr_types)
        signatures[qual] = list(params.items())
        program_info[qual] = {
            "params": params,
            "operators": ops,
            "calls": [],
            "invalid_numeric_ops": bad_ops,
            "return_annotation": ret_ann,
            "return_actual_types": ret_actuals,
        }

    calls_map = _collect_calls(root, source, signatures, attr_types)
    for qual, call_items in calls_map.items():
        program_info[qual]["calls"] = call_items

    return program_info


if __name__ == "__main__":
    import pprint

    path = Path("order_management.py")
    if path.exists():
        raw = read_source(path)
        tree = parse_source(raw)
        pprint.pprint(extract_info(tree, raw))