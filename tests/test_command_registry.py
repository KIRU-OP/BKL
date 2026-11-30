"""Static command registry audit for active Aera modules."""
import ast
import re
from collections import defaultdict
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
MODULES = ROOT / "aera" / "modules"
DISABLED_MODULES = {"chatbot", "eval"}


def _string_values(node, assignments):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        values = []
        for item in node.elts:
            values.extend(_string_values(item, assignments))
        return values
    if isinstance(node, ast.Name):
        return _string_values(assignments.get(node.id), assignments) if node.id in assignments else []
    if isinstance(node, ast.Dict):
        return [key.value for key in node.keys if isinstance(key, ast.Constant) and isinstance(key.value, str)]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"sorted", "list", "tuple", "set"} and node.args:
        return _string_values(node.args[0], assignments)
    return []


def _module_commands(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    assignments = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assignments[target.id] = node.value

    commands = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.For) and isinstance(node.target, ast.Name):
            if isinstance(node.iter, ast.Name):
                commands.update(_string_values(assignments.get(node.iter.id), assignments))
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute):
                continue
            if decorator.func.attr == "on_cmd" and decorator.args:
                commands.update(_string_values(decorator.args[0], assignments))
            elif decorator.func.attr == "on_message":
                for nested in ast.walk(decorator):
                    if (
                        isinstance(nested, ast.Call)
                        and isinstance(nested.func, ast.Attribute)
                        and nested.func.attr == "command"
                        and nested.args
                    ):
                        commands.update(_string_values(nested.args[0], assignments))
    return commands


def _help_commands():
    path = MODULES / "helpers" / "read.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    commands = set()
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(target, ast.Name) and target.id == "HELP_PAGES" for target in node.targets):
            continue
        if not isinstance(node.value, ast.Dict):
            continue
        for value in node.value.values:
            if isinstance(value, ast.JoinedStr):
                content = "".join(
                    part.value for part in value.values
                    if isinstance(part, ast.Constant) and isinstance(part.value, str)
                )
                commands.update(re.findall(r"(?<![\\w<])/([A-Za-z][A-Za-z0-9_]*)", content))
    return commands


class CommandRegistryTests(unittest.TestCase):
    def test_help_commands_have_registered_handlers(self):
        registry = set()
        for path in MODULES.rglob("*.py"):
            if path.stem in DISABLED_MODULES:
                continue
            registry.update(command.lower() for command in _module_commands(path))
        missing = sorted(command for command in _help_commands() if command.lower() not in registry)
        self.assertEqual(missing, [])

    def test_active_modules_have_no_duplicate_command_handlers(self):
        registry = defaultdict(set)
        for path in MODULES.rglob("*.py"):
            relative = path.relative_to(MODULES)
            module_name = relative.stem
            if module_name in DISABLED_MODULES:
                continue
            for command in _module_commands(path):
                registry[command.lower()].add(str(relative))

        duplicates = {
            command: sorted(paths)
            for command, paths in registry.items()
            if len(paths) > 1
        }
        self.assertEqual(duplicates, {})


if __name__ == "__main__":
    unittest.main()
