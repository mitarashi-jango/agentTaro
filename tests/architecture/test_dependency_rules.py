from pathlib import Path

from tools.check_architecture import scan


def test_current_source_obeys_dependency_rules() -> None:
    assert scan(Path("src")) == []


def test_planner_tool_import_fixture_is_rejected(tmp_path: Path) -> None:
    source_root = tmp_path / "src"
    planner = source_root / "taro/domain/planning/planner.py"
    planner.parent.mkdir(parents=True)
    planner.write_text("from taro.adapters.tools.shell import run\n", encoding="utf-8")
    violations = scan(source_root)
    assert len(violations) == 1
    assert violations[0].rule == "Planning cannot access tools"


def test_domain_framework_import_fixture_is_rejected(tmp_path: Path) -> None:
    source_root = tmp_path / "src"
    policy = source_root / "taro/domain/policy/service.py"
    policy.parent.mkdir(parents=True)
    policy.write_text("from fastapi import Depends\n", encoding="utf-8")
    violations = scan(source_root)
    assert len(violations) == 1
    assert violations[0].rule == "Domain must remain framework-independent"
