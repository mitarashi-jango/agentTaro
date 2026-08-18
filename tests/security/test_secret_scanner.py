from pathlib import Path

from tools.check_secrets import scan_paths


def test_secret_fixture_is_detected_without_disclosure(tmp_path: Path) -> None:
    suffix = "1234567890ABCD"  # pragma: allowlist secret
    fake_secret = "ghp_" + "abcdefghijklmnopqrstuvwxyz" + suffix  # pragma: allowlist secret
    fixture = tmp_path / "fixture.txt"
    fixture.write_text(f"TOKEN={fake_secret}\n", encoding="utf-8")
    findings = scan_paths([fixture])
    rendered = "\n".join(finding.render() for finding in findings)
    assert len(findings) == 1
    assert findings[0].kind == "github-token"
    assert fake_secret not in rendered
    assert "value redacted" in rendered
