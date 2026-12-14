import ast
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ROOT / "mini_redis"
CORE_CLASSES = {
    "dlinkedlist": ("Node", "DoublyLinkedList"),
    "hashmap": ("HashMap",),
    "minheap": ("MinHeap",),
}
CLI_IMPORTS = {
    "parser": {("typing", 0)},
    "resp": {("typing", 0), ("store", 1)},
    "commands": {("typing", 0), ("resp", 1), ("store", 1)},
    "cli": {("sys", 0), ("typing", 0), ("resp", 1), ("commands", 1), ("parser", 1),
            ("store", 1)},
    "__main__": {("cli", 1)},
}


def import_modules(tree):
    """Yield each imported module name and its relative import level."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, 0
        elif isinstance(node, ast.ImportFrom):
            if node.module is None:
                for alias in node.names:
                    yield alias.name, node.level
            else:
                yield node.module, node.level


class ConstraintTests(unittest.TestCase):
    def test_product_avoids_forbidden_collections_and_helpers(self):
        """T-CON-01: Limit imports and inspect syntax and calls for shortcuts."""
        forbidden_imports = {
            "collections", "heapq", "bisect", "shlex", "functools", "queue", "array"
        }
        forbidden_calls = {"dict", "set", "frozenset", "hash", "sorted"}
        forbidden_methods = {"append", "extend", "insert", "sort"}
        forbidden_nodes = (ast.Dict, ast.Set, ast.DictComp, ast.SetComp)

        for path in sorted(PRODUCT.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for module, level in import_modules(tree):
                with self.subTest(file=path.name, module=module):
                    self.assertNotIn(module.split(".")[0], forbidden_imports)
                    if path.stem in CORE_CLASSES:
                        allowed = {("typing", 0), ("__future__", 0)}
                        if path.stem == "hashmap":
                            # The required bucket chains reuse the sibling list module.
                            allowed.add(("dlinkedlist", 1))
                        self.assertIn((module, level), allowed)
                    elif path.stem == "store":
                        allowed = {
                            ("typing", 0), ("time", 0), ("math", 0),
                            ("hashmap", 1), ("dlinkedlist", 1), ("minheap", 1),
                        }
                        self.assertIn((module, level), allowed)
                    elif path.stem in CLI_IMPORTS:
                        self.assertIn((module, level), CLI_IMPORTS[path.stem])

            for node in ast.walk(tree):
                with self.subTest(file=path.name, line=getattr(node, "lineno", None)):
                    self.assertNotIsInstance(node, forbidden_nodes)
                    if isinstance(node, ast.Call):
                        func = node.func
                        if isinstance(func, ast.Name):
                            self.assertNotIn(func.id, forbidden_calls)
                        elif isinstance(func, ast.Attribute):
                            self.assertNotIn(func.attr, forbidden_methods)

    def test_product_uses_python_38_syntax_and_annotations(self):
        """T-CON-02: Parse as Python 3.8 and check annotations for newer APIs."""
        builtin_generics = {"list", "dict", "tuple", "set", "type"}
        for path in sorted(PRODUCT.glob("*.py")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                tree = ast.parse(source, filename=str(path), feature_version=(3, 8))
                for node in ast.walk(tree):
                    if isinstance(node, (ast.AnnAssign, ast.arg)):
                        annotation = node.annotation
                    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        annotation = node.returns
                    else:
                        continue
                    if annotation is None:
                        continue
                    if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
                        annotation = ast.parse(annotation.value, mode="eval").body
                    for part in ast.walk(annotation):
                        if isinstance(part, ast.Subscript) and isinstance(part.value, ast.Name):
                            self.assertNotIn(part.value.id, builtin_generics)
                        if isinstance(part, ast.BinOp):
                            self.assertNotIsInstance(part.op, ast.BitOr)

    def test_each_core_class_is_defined_in_its_own_module(self):
        """T-CON-03: The linked list, hash map, and heap have separate modules."""
        for module, expected in CORE_CLASSES.items():
            with self.subTest(module=module):
                path = PRODUCT / (module + ".py")
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                classes = {node.name for node in tree.body if isinstance(node, ast.ClassDef)}
                self.assertTrue(set(expected) <= classes)

    def test_core_public_api_and_growth_helpers_have_docstrings(self):
        """T-CON-04: Modules, public classes, public functions, and helpers are documented."""
        required_helpers = {
            "HashMap": {"_resize"},
            "MinHeap": {"_heapify_up", "_heapify_down", "_grow"},
        }
        for path in sorted(PRODUCT.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            with self.subTest(module=path.name):
                self.assertTrue(ast.get_docstring(tree))
            for definition in tree.body:
                if not isinstance(definition, (ast.ClassDef, ast.FunctionDef)):
                    continue
                if definition.name.startswith("_"):
                    continue
                with self.subTest(module=path.name, definition=definition.name):
                    self.assertTrue(ast.get_docstring(definition))
                if isinstance(definition, ast.ClassDef):
                    helpers = required_helpers.get(definition.name, set())
                    methods = {node.name: node for node in definition.body
                               if isinstance(node, ast.FunctionDef)}
                    self.assertTrue(helpers <= methods.keys())
                    for name, method in methods.items():
                        if not name.startswith("_") or name.startswith("__") or name in helpers:
                            with self.subTest(class_name=definition.name, method=name):
                                self.assertTrue(ast.get_docstring(method))

    def test_imports_use_only_stdlib_and_local_packages(self):
        """T-CON-05: Check an explicit import allowlist compatible with Python 3.8."""
        allowed_stdlib = {
            "__future__", "ast", "io", "math", "os", "pathlib", "random",
            "subprocess", "sys", "time", "typing", "unittest",
        }
        local_packages = {"mini_redis", "tests"}
        for package in sorted(local_packages):
            for path in sorted((ROOT / package).glob("*.py")):
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for module, level in import_modules(tree):
                    with self.subTest(file=path.name, module=module):
                        if level:
                            self.assertEqual(level, 1)
                        else:
                            self.assertIn(module.split(".")[0], allowed_stdlib | local_packages)
