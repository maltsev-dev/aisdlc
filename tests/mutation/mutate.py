#!/usr/bin/env python3
"""Generates the mutants of one Python file.

The module holds the operators of the mutation and the engine that applies one
operator to one place of the source. The engine uses the abstract syntax tree
of the standard library. It never writes a file.

It uses the standard library only.
"""

import ast

OPERATORS = [
    "cmp",
    "num",
    "bool",
    "not",
    "ret_none",
    "if_pass",
    "cond_true",
    "str_cmp",
    "default_none",
]

COMPARE_SWAP = {
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
}


class Mutation:
    """Hold one change of the source.

    The field `op` holds the operator. The field `key` locates the node of the
    change in a fresh parse. The field `label` names the change for the
    report. The field `index` holds the position of the change inside the
    node. The field `extra` holds the data that the operator needs.
    """

    def __init__(self, op, key, label, index=-1, extra=None):
        self.op = op
        self.key = key
        self.label = label
        self.index = index
        self.extra = extra

    def __repr__(self):
        return f"{self.op}:{self.label}"


def key_of(node):
    """Return the key of a node. The key locates the node in a fresh parse."""
    return (node.lineno, node.col_offset, type(node).__name__)


def collect(tree):
    """Return the list of the mutations of the tree.

    The function walks the tree and records every place that an operator can
    change. The list holds one mutation for one change.
    """
    mutations = []

    def add(op, node, label, index=-1, extra=None):
        mutations.append(Mutation(op, key_of(node), label, index, extra))

    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for position, operator in enumerate(node.ops):
                if type(operator) in COMPARE_SWAP:
                    add(
                        "cmp",
                        node,
                        f"line {node.lineno}: {type(operator).__name__} -> "
                        f"{COMPARE_SWAP[type(operator)].__name__}",
                        position,
                    )
            operands = [node.left] + list(node.comparators)
            for position, operand in enumerate(operands):
                if isinstance(operand, ast.Constant) and isinstance(operand.value, str):
                    if operand.value:
                        add(
                            "str_cmp",
                            node,
                            f"line {operand.lineno}: '{operand.value}' -> ''",
                            position,
                            {"kind": "operand"},
                        )
            for position, operator in enumerate(node.ops):
                if isinstance(operator, (ast.In, ast.NotIn)):
                    comparator = node.comparators[position]
                    if isinstance(comparator, (ast.List, ast.Tuple, ast.Set)):
                        for place, element in enumerate(comparator.elts):
                            if isinstance(element, ast.Constant) and isinstance(element.value, str):
                                if element.value:
                                    add(
                                        "str_cmp",
                                        node,
                                        f"line {element.lineno}: '{element.value}' -> ''",
                                        position,
                                        {"kind": "element", "place": place},
                                    )
        if isinstance(node, ast.Constant) and isinstance(node.value, bool):
            add(
                "bool",
                node,
                f"line {node.lineno}: {node.value} -> {not node.value}",
            )
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            if not isinstance(node.value, bool):
                add(
                    "num",
                    node,
                    f"line {node.lineno}: {node.value} -> {node.value + 1}",
                    extra={"delta": 1},
                )
                if node.value != 0:
                    add(
                        "num",
                        node,
                        f"line {node.lineno}: {node.value} -> {node.value - 1}",
                        extra={"delta": -1},
                    )
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            add("not", node, f"line {node.lineno}: not is removed")
        if isinstance(node, ast.Return) and node.value is not None:
            add("ret_none", node, f"line {node.lineno}: the return holds no value")
        if isinstance(node, ast.If):
            holds_exit = any(
                isinstance(child, (ast.Return, ast.Raise)) for child in ast.walk(node)
            )
            if holds_exit:
                add("if_pass", node, f"line {node.lineno}: the body of the if is skipped")
            add("cond_true", node, f"line {node.lineno}: the condition is true")
        if isinstance(node, ast.FunctionDef):
            for position, default in enumerate(node.args.defaults):
                if default is not None and not isinstance(default, ast.Constant):
                    add(
                        "default_none",
                        node,
                        f"line {default.lineno}: the default of '{node.name}' is None",
                        position,
                    )
    return mutations


def locate(tree, mutation):
    """Return the node of the mutation in the tree."""
    lineno, col, name = mutation.key
    for node in ast.walk(tree):
        if not hasattr(node, "lineno"):
            continue
        if node.lineno == lineno and node.col_offset == col and type(node).__name__ == name:
            return node
    return None


def apply(tree, mutation):
    """Return the tree with the mutation applied. Return None when the node is gone."""
    node = locate(tree, mutation)
    if node is None:
        return None

    if mutation.op == "cmp":
        operator = node.ops[mutation.index]
        node.ops[mutation.index] = COMPARE_SWAP[type(operator)]()
    elif mutation.op == "num":
        node.value = node.value + mutation.extra["delta"]
    elif mutation.op == "bool":
        node.value = not node.value
    elif mutation.op == "not":
        return node.operand
    elif mutation.op == "ret_none":
        node.value = None
    elif mutation.op == "if_pass":
        node.body = [ast.Pass()]
    elif mutation.op == "cond_true":
        node.test = ast.Constant(value=True)
    elif mutation.op == "str_cmp":
        if mutation.extra["kind"] == "operand":
            operands = [node.left] + list(node.comparators)
            operands[mutation.index].value = ""
        else:
            comparator = node.comparators[mutation.index]
            comparator.elts[mutation.extra["place"]].value = ""
    elif mutation.op == "default_none":
        node.args.defaults[mutation.index] = ast.Constant(value=None)
    else:
        return None
    return tree


def mutate_source(source, mutation):
    """Return the source with the mutation applied. Return None when the change fails."""
    tree = ast.parse(source)
    tree = apply(tree, mutation)
    if tree is None:
        return None
    ast.fix_missing_locations(tree)
    text = ast.unparse(tree)
    if source.startswith("#!"):
        text = source.splitlines()[0] + "\n" + text
    return text
