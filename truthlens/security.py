import ast
import ipaddress
import operator
import socket
from urllib.parse import urlparse
from .schemas import TRUSTED_DOMAINS

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_eval_math(expr: str) -> float | None:
    # Avoid eval() on LLM-extracted math strings
    try:
        tree = ast.parse(expr.strip(), mode="eval")

        def _eval(node):
            if isinstance(node, ast.Expression):
                return _eval(node.body)
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return float(node.value)
            if isinstance(node, ast.BinOp) and type(node.op) in OPS:
                return OPS[type(node.op)](_eval(node.left), _eval(node.right))
            if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
                return OPS[type(node.op)](_eval(node.operand))
            raise ValueError("Unsupported op")

        return _eval(tree)
    except Exception:
        return None


def is_safe_public_url(url: str) -> bool:
    # Block localhost / private network SSRF targets before fetching user URLs
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        ip = ipaddress.ip_address(socket.gethostbyname(parsed.hostname))
        return ip.is_global
    except Exception:
        return False


def domain_authority(url: str) -> float:
    host = urlparse(url).netloc.lower()
    return 1.0 if any(host.endswith(d) or d in host for d in TRUSTED_DOMAINS) else 0.6