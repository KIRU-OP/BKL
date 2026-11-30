"""Safe everyday utilities for BKL/Aera. No eval/exec or shell execution."""
import ast
import operator
import math
import time
import html
from urllib.parse import quote

import httpx
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pyrogram import filters
from aera import aera
from aera.database.aera import utility_logs

NEWTON_API = "https://newton.vercel.app/api/v2"
SYMBOLIC_OPERATIONS = {
    "simplify", "derive", "integrate", "zeroes", "tangent", "area",
}
SYMBOLIC_QUERY_LIMIT = 120
_symbolic_last_request = {}


def _newton_url(operation: str, expression: str) -> str:
    if operation not in SYMBOLIC_OPERATIONS:
        raise ValueError("Unsupported symbolic operation.")
    expression = (expression or "").strip()
    if not expression or len(expression) > SYMBOLIC_QUERY_LIMIT:
        raise ValueError(f"Expression must contain 1–{SYMBOLIC_QUERY_LIMIT} characters.")
    return f"{NEWTON_API}/{operation}/{quote(expression, safe='')}"


async def _newton_result(operation: str, expression: str) -> str:
    url = _newton_url(operation, expression)
    async with httpx.AsyncClient(timeout=httpx.Timeout(8.0, connect=4.0), follow_redirects=False) as client:
        response = await client.get(url)
        response.raise_for_status()
        payload = response.json()
    result = payload.get("result") if isinstance(payload, dict) else None
    if not isinstance(result, str) or not result.strip() or result.strip().lower() == "unable to compute":
        raise ValueError("The math service could not compute that expression.")
    return result.strip()


@aera.on_message(filters.command(sorted(SYMBOLIC_OPERATIONS)))
async def symbolic_math(_, m):
    operation = m.command[0].lower().lstrip("/")
    expression = m.text.split(None, 1)[1].strip() if len(m.command) > 1 else ""
    if not expression:
        examples = {
            "simplify": "/simplify (x+1)^2",
            "derive": "/derive x^2+2x",
            "integrate": "/integrate x^2",
            "zeroes": "/zeroes x^2-4",
            "tangent": "/tangent 2|x^3",
            "area": "/area 2:4|x^3",
        }
        return await m.reply_text(f"Usage: {examples.get(operation, '/' + operation + ' expression')}")
    if len(expression) > SYMBOLIC_QUERY_LIMIT:
        return await m.reply_text(f"Expression must be {SYMBOLIC_QUERY_LIMIT} characters or fewer.")
    if m.from_user:
        now = time.monotonic()
        previous = _symbolic_last_request.get(m.from_user.id, 0)
        if now - previous < 3:
            return await m.reply_text("Please wait a few seconds before another symbolic calculation.")
        _symbolic_last_request[m.from_user.id] = now
        if len(_symbolic_last_request) > 5000:
            _symbolic_last_request.clear()
    status = await m.reply_text("Calculating…")
    try:
        result = await _newton_result(operation, expression)
        await status.edit_text(
            f"<b>{operation.title()}:</b> <code>{html.escape(result)}</code>",
            parse_mode="html",
            disable_web_page_preview=True,
        )
    except (httpx.HTTPError, ValueError, TypeError):
        await status.edit_text(
            "The symbolic math service is unavailable or could not parse the expression. "
            "Try a simpler expression and retry later."
        )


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

@aera.on_message(filters.command(["math", "calc"]))
async def calculate(_, m):
    expression = m.text.split(None, 1)[1] if len(m.command) > 1 else ""
    try:
        result = safe_math(expression)
        if m.from_user:
            await utility_logs.insert_one({"user_id": m.from_user.id, "chat_id": m.chat.id,
                "command": m.command[0].lower(), "input": expression[:200], "result": str(result)[:200],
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


def _single_number(message):
    if len(message.command) < 2:
        raise ValueError("Usage: /command number")
    value = float(message.text.split(None, 1)[1])
    if not math.isfinite(value):
        raise ValueError("Please provide a finite number.")
    return value


@aera.on_message(filters.command("factor"))
async def factor_number(_, m):
    try:
        raw_number = m.text.split(None, 1)[1].strip()
        if not raw_number.lstrip("+-").isdigit():
            raise ValueError("Please provide a whole integer.")
        number = int(raw_number)
        if number == 0:
            raise ValueError("Zero has no finite prime factorization.")
        n = abs(number)
        factors = []
        divisor = 2
        while divisor * divisor <= n and len(factors) < 128:
            while n % divisor == 0:
                factors.append(divisor)
                n //= divisor
            divisor = 3 if divisor == 2 else divisor + 2
        if n > 1:
            factors.append(n)
        prefix = "-1 × " if number < 0 else ""
        await m.reply_text(f"**Prime factors:** `{prefix}{' × '.join(map(str, factors))}`")
    except Exception as exc:
        await m.reply_text(f"Cannot factor: {exc}")


_TRIG = {
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "arcsin": math.asin, "arccos": math.acos, "arctan": math.atan,
    "abs": abs, "log": math.log,
}


async def _math_function(_, m):
    command = m.command[0].lower().lstrip("/")
    try:
        value = _single_number(m)
        result = _TRIG[command](value)
        await m.reply_text(f"**{command}:** `{result}`")
    except (ValueError, TypeError, OverflowError) as exc:
        await m.reply_text(f"Invalid input for /{command}: {exc}")


for _command in _TRIG:
    aera.on_message(filters.command(_command))(_math_function)

__all__ += ["factor_number"]


@aera.on_message(filters.command(["timezones", "tzlist"]))
async def search_timezones(_, m):
    """Search installed IANA timezone names without requiring an external API."""
    from zoneinfo import available_timezones

    query = m.text.split(None, 1)[1].strip().lower() if len(m.command) > 1 else ""
    if not query:
        return await m.reply_text("Usage: /timezones <city, region or keyword>")

    if len(query) > 60:
        return await m.reply_text("Please keep the timezone search under 60 characters.")

    matches = sorted(
        zone for zone in available_timezones()
        if query in zone.lower()
    )
    if not matches:
        return await m.reply_text("No matching timezone found. Try a region or city name.")

    shown = matches[:40]
    result = "**Matching timezones:**\\n" + "\\n".join(f"• `{zone}`" for zone in shown)
    if len(matches) > len(shown):
        result += f"\\n\\nShowing 40 of {len(matches)} matches."
    result += "\\n\\nUse one with /time <timezone>."
    await m.reply_text(result)


__all__ += ["search_timezones", "symbolic_math", "_newton_result", "_newton_url"]
