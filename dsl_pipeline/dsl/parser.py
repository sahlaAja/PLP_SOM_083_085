from pathlib import Path
from lark import Lark


# Lokasi grammar.lark
GRAMMAR_PATH = Path(__file__).with_name("grammar.lark")

# Lokasi aturan DSL default
RULES_PATH = (
    Path(__file__).resolve().parents[1]
    / "rules"
    / "order_numeric.dsl"
)


def read_rules(path: str | Path) -> str:
    """Membaca isi file aturan DSL."""
    return Path(path).read_text(encoding="utf-8")


def parse_dsl(dsl_code: str):
    """Mem-parsing kode DSL menggunakan Lark LALR."""
    parser = Lark.open(
        str(GRAMMAR_PATH),
        parser="lalr",
        start="start",
        propagate_positions=True
    )

    return parser.parse(dsl_code)


if __name__ == "__main__":
    dsl_code = read_rules(RULES_PATH)
    dsl_tree = parse_dsl(dsl_code)

    print("=== HASIL PARSING DSL ===")
    print(dsl_tree.pretty())
