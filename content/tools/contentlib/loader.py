"""Import a sibling tool (`content/tools/<name>.py`) as a module by name.

The tools are scripts, not a package, and several of them call each other
(`sync_content` -> `extract_structural_facts`, `build_book_structure`, ...).
Loading through one helper keeps that dependency in a single place and registers
the module in `sys.modules` (dataclasses and pickling need it).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

TOOLS = Path(__file__).resolve().parent.parent


def load_tool(name: str, path: Path | None = None) -> ModuleType:
    if name in sys.modules:
        return sys.modules[name]
    target = Path(path) if path is not None else TOOLS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, target)
    if spec is None or spec.loader is None:
        raise ImportError(f"tool topilmadi: {target}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # before exec: @dataclass looks itself up
    spec.loader.exec_module(module)
    return module


def call_tool(name: str, argv: list[str]) -> int:
    """Run a tool's `main(argv)` in-process and normalise `SystemExit` to an int."""
    module = load_tool(name)
    try:
        return int(module.main(argv) or 0)
    except SystemExit as exc:  # argparse error / early exit
        return int(exc.code or 0)
