"""Restricted Python-literal equality for single output predictions. Standard library only."""
from __future__ import annotations

import ast
import io
import math
import tokenize
from collections.abc import Mapping

CALL_MARK = "\n\nFunction call:\n"
MAX_CHARS = 1024
MAX_TOKENS = 256
MAX_DEPTH = 20


def _value(node: ast.AST, depth: int = 0):
    if depth > MAX_DEPTH:
        raise ValueError("Too much nesting")
    if isinstance(node, ast.Constant):
        v = node.value
        if type(v) in (int, bool, str, bytes, type(None)):
            return v
        if type(v) is float and math.isfinite(v):
            return v
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        if isinstance(node.operand, ast.Constant):
            number = _value(node.operand, depth + 1)
            if type(number) in (int, float):
                return -number if isinstance(node.op, ast.USub) else number
    elif isinstance(node, (ast.Tuple, ast.List)):
        items = [_value(elem, depth + 1) for elem in node.elts]
        return tuple(items) if isinstance(node, ast.Tuple) else items
    elif isinstance(node, ast.Dict):
        return {_value(k, depth + 1): _value(v, depth + 1)
                for k, v in zip(node.keys, node.values)}
    raise ValueError("Unsupported literal")


def parse_literal(text: str):
    """Read a bounded literal. Parse syntax only. No expression or task code is run."""
    if type(text) is not str or len(text) > MAX_CHARS or not text.strip():
        raise ValueError("Expected a short literal")
    text = text.strip()
    depth = 0
    for count, token in enumerate(tokenize.generate_tokens(io.StringIO(text).readline), 1):
        if count > MAX_TOKENS:
            raise ValueError("Too many tokens")
        t, s = token.type, token.string
        if t in (tokenize.ENDMARKER, tokenize.NEWLINE, tokenize.NL, tokenize.NUMBER):
            continue
        if t == tokenize.NAME and s in ("None", "True", "False"):
            continue
        if t == tokenize.STRING and not s.lower().startswith(("f", "rf", "t", "rt")):
            continue
        if t == tokenize.OP and s in ("(", ")", "[", "]", "{", "}", ":", ",", "+", "-"):
            depth += int(s in "([{") - int(s in ")]}")
            if not 0 <= depth <= MAX_DEPTH:
                raise ValueError("Unbalanced or deeply nested literal")
            continue
        raise ValueError("Only literal tokens are accepted")
    # Mirror the official equality's parsing of a top-level comma. A bare
    # '1, 2' would supply an assertion message, not the tuple '(1, 2)'.
    module = ast.parse("assert None == " + text)
    stmt = module.body[0]
    if (len(module.body) != 1 or not isinstance(stmt, ast.Assert) or stmt.msg is not None
            or not isinstance(stmt.test, ast.Compare) or len(stmt.test.ops) != 1
            or not isinstance(stmt.test.ops[0], ast.Eq)):
        raise ValueError("Expected one literal")
    return _value(stmt.test.comparators[0])


def is_correct(prediction: str, gold: str, *, call: str | None = None) -> bool:
    """Compare with Python value equality, keeping bool/int equivalence."""
    if type(prediction) is not str or len(prediction) > MAX_CHARS:
        return False
    if call and call in prediction:
        return False
    try:
        return parse_literal(gold) == parse_literal(prediction)
    except (ValueError, SyntaxError, TypeError, tokenize.TokenError, OverflowError, RecursionError):
        return False


def score(item: Mapping[str, str], prediction: str) -> bool:
    """Score one exact-format prediction with the benchmark's input-echo guard."""
    _, marker, call = item["prompt"].rpartition(CALL_MARK)
    if not marker or not call:
        raise ValueError("Unexpected prompt format")
    return is_correct(prediction, item["gold"], call=call)
