from pprint import pprint

from lark import Transformer

from .parser import parse_dsl, read_rules, RULES_PATH


class DSLRuleInterpreter(Transformer):
    """Mengubah Parse Tree DSL menjadi kumpulan rule objects."""

    def start(self, items):
        return list(items)

    def check_statement(self, items):
        function_name = str(items[0])
        checks = list(items[1:])

        return {
            "function": function_name,
            "checks": checks
        }

    def param_type_rule(self, items):
        return {
            "type": "param_type",
            "param": str(items[0]),
            "expected": str(items[1])
        }

    def operator_rule(self, items):
        return {
            "type": "operator",
            "operator": str(items[0])
        }

    def call_args_rule(self, items):
        return {
            "type": "call_args_numeric"
        }

    def numeric_op_rule(self, items):
        return {
            "type": "numeric_op"
        }

    def return_type_rule(self, items):
        return {
            "type": "return_type",
            "expected": str(items[0])
        }


def execute_rules(dsl_tree) -> list[dict]:
    """Menghasilkan list of rule objects dari Parse Tree DSL."""
    interpreter = DSLRuleInterpreter()
    return interpreter.transform(dsl_tree)


if __name__ == "__main__":
    dsl_code = read_rules(RULES_PATH)
    dsl_tree = parse_dsl(dsl_code)

    rules = execute_rules(dsl_tree)

    print("=== HASIL INTERPRETER DSL ===")
    pprint(rules, sort_dicts=False)
