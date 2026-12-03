from pathlib import Path
from lark import Lark

# Membaca file grammar
grammar = Path("dsl_lark/numeric_dsl.lark").read_text(encoding="utf-8")

# Membaca sumber DSL
source = Path("dsl_lark/cases_order.dsl").read_text(encoding="utf-8")

# Membuat parser Lark
parser = Lark(
    grammar,
    start="start",
    propagate_positions=True
)

# Melakukan parsing
tree = parser.parse(source)

# Menampilkan parse tree
print("=== HASIL PARSING DSL ===")
print(tree.pretty())
