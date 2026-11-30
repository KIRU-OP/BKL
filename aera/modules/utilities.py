"""Safe everyday utilities for BKL/Aera. No eval/exec or shell execution."""
import ast
import operator
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pyrogram import filters
from aera import aera
from aera.database.gojo import utility_logs

OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}

def safe_math(source):
    if len(source) > 100 or not source.strip():
        raise ValueError("Expression is empty or too long.")
    tree = ast.parse(source, mode="eval")
    def visit(node):
        if isinstance(node, ast.Expression): return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float): return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 8: raise ValueError("Exponent too large.")
            value = OPS[type(node.op)](left, right)
            if abs(value) > 10**15: raise ValueError("Result too large.")
            return value
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](visit(node.operand))
        raise ValueError("Only basic arithmetic is supported.")
    return visit(tree)

@aera.on_message(filters.command("calc"))
async def calculate(_, m):
    expression = m.text.split(None, 1)[1] if len(m.command) > 1 else ""
    try:
        result = safe_math(expression)
        if m.from_user:
            await utility_logs.insert_one({"user_id": m.from_user.id, "chat_id": m.chat.id,
                "command": "calc", "input": expression[:200], "result": str(result)[:200],
                "created_at": datetime.now(timezone.utc)})
        await m.reply_text(f"Result: {result}")
    except Exception as exc:
        await m.reply_text(f"Cannot calculate: {exc}")

@aera.on_message(filters.command("time"))
async def show_time(_, m):
    zone = m.command[1] if len(m.command) > 1 else "Asia/Kolkata"
    try:
        now = datetime.now(ZoneInfo(zone))
        if m.from_user:
            await utility_logs.insert_one({"user_id": m.from_user.id, "chat_id": m.chat.id,
                "command": "time", "timezone": zone[:100],
                "created_at": datetime.now(timezone.utc)})
        await m.reply_text(f"Time in {zone}: {now:%d %b %Y, %I:%M:%S %p}")
    except (ZoneInfoNotFoundError, ValueError):
        await m.reply_text("Unknown timezone. Example: /time Asia/Kolkata")

__all__ = ["calculate", "show_time", "safe_math"]
