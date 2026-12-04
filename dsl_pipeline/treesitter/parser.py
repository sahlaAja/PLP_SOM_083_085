from __future__ import annotations

from pathlib import Path

from tree_sitter import Language, Parser, Tree
import tree_sitter_python as tspython

_LANGUAGE: Language | None = None
_PARSER: Parser | None = None

def get_python_parser() -> Parser:
    global _LANGUAGE, _PARSER
    if _LANGUAGE is None:
        _LANGUAGE = Language(tspython.language())
    if _PARSER is None:
        _PARSER = Parser(_LANGUAGE)
    return _PARSER

def read_source(path: str | Path) -> bytes:
    return Path(path).read_bytes()

def parse_source(source: bytes) -> Tree:
    parser = get_python_parser()
    return parser.parse(source)

if __name__ == "__main__":
    target = Path("order_management.py")
    if target.exists():
        raw = read_source(target)
        cst = parse_source(raw)
        print("Root node:", cst.root_node.type)
        print("Has error:", cst.root_node.has_error)
        print("Jumlah child root:", len(cst.root_node.children))
    else:
        print("File order_management.py belum ditemukan di direktori aktif.")