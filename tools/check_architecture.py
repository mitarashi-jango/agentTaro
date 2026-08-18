"""Fail when source imports violate Taro's architectural dependency rules."""

from __future__ import annotations

import argparse
import ast
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ImportViolation:
    path: Path
    line: int
    source_module: str
    imported_module: str
    rule: str

    def render(self) -> str:
        return (
            f"{self.path}:{self.line}: {self.source_module} -> {self.imported_module} "
            f"violates {self.rule}"
        )


FORBIDDEN_DEPENDENCIES: tuple[tuple[str, str, str], ...] = (
    ("taro.domain.planning", "taro.domain.execution", "Planning cannot execute"),
    ("taro.domain.planning", "taro.adapters.tools", "Planning cannot access tools"),
    ("taro.domain.memory", "taro.domain.authority", "Memory cannot grant authority"),
    ("taro.domain.capability", "taro.adapters.tools", "Availability is not permission"),
)
DOMAIN_FRAMEWORKS = ("anthropic", "fastapi", "mcp", "openai", "qdrant_client", "sqlalchemy")


def module_name(path: Path, source_root: Path) -> str:
    parts = list(path.relative_to(source_root).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def imported_modules(tree: ast.AST) -> Iterable[tuple[str, int]]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, node.lineno
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module, node.lineno


def scan(source_root: Path) -> list[ImportViolation]:
    violations: list[ImportViolation] = []
    if not source_root.exists():
        return violations
    for path in sorted(source_root.rglob("*.py")):
        source = module_name(path, source_root)
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for imported, line in imported_modules(tree):
            if source.startswith("taro.domain") and imported.startswith(DOMAIN_FRAMEWORKS):
                violations.append(
                    ImportViolation(
                        path, line, source, imported, "Domain must remain framework-independent"
                    )
                )
            for source_prefix, target_prefix, rule in FORBIDDEN_DEPENDENCIES:
                if source.startswith(source_prefix) and imported.startswith(target_prefix):
                    violations.append(ImportViolation(path, line, source, imported, rule))
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", nargs="?", type=Path, default=Path("src"))
    violations = scan(parser.parse_args().source_root)
    for violation in violations:
        print(violation.render())
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
