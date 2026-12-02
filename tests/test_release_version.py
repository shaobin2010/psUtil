"""发布脚本 tools/release.ps1 所依赖的版本号计算与改写逻辑。"""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def rv():
    """tools/release_version.py 不是包，按文件加载。"""
    path = ROOT / "tools" / "release_version.py"
    spec = importlib.util.spec_from_file_location("release_version", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def make_repo(tmp_path: Path, version: str = "0.1.0") -> Path:
    (tmp_path / "version.py").write_text(
        f'"""demo"""\n\n__version__ = "{version}"\n', encoding="utf-8"
    )
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\nname = "psutil"\nversion = "{version}"\n', encoding="utf-8"
    )
    return tmp_path


def test_read_current(tmp_path, rv):
    assert rv.read_current(make_repo(tmp_path)) == "0.1.0"


def test_read_current_missing_version(tmp_path, rv):
    with pytest.raises(ValueError, match="找不到版本文件"):
        rv.read_current(tmp_path)


@pytest.mark.parametrize("bad", ["0.1", "v0.1.0", "0.1.0rc1", "0.1.x", ""])
def test_parse_rejects_non_semver(rv, bad):
    with pytest.raises(ValueError, match="MAJOR.MINOR.PATCH"):
        rv.parse(bad)


@pytest.mark.parametrize(
    ("version", "expected"),
    [("0.1.0", "0.1.1"), ("0.1.9", "0.1.10"), ("1.2.3", "1.2.4")],
)
def test_bump_patch(rv, version, expected):
    assert rv.bump_patch(version) == expected


def test_resolve_target_defaults_to_patch_plus_one(rv):
    assert rv.resolve_target("0.1.0") == "0.1.1"


def test_resolve_target_accepts_explicit_higher_version(rv):
    assert rv.resolve_target("0.1.0", "0.2.0") == "0.2.0"


@pytest.mark.parametrize("target", ["0.1.0", "0.0.9"])
def test_resolve_target_rejects_equal_or_lower(rv, target):
    with pytest.raises(ValueError, match="不高于当前版本"):
        rv.resolve_target("0.1.0", target)


def test_apply_updates_both_files(tmp_path, rv, monkeypatch):
    repo = make_repo(tmp_path)
    monkeypatch.setattr(rv, "ROOT", repo)

    assert rv.main(["apply", "--version", "0.2.0"]) == 0

    version_text = (repo / "version.py").read_text(encoding="utf-8")
    pyproject_text = (repo / "pyproject.toml").read_text(encoding="utf-8")
    assert '__version__ = "0.2.0"' in version_text
    assert '"""demo"""' in version_text
    assert 'version = "0.2.0"' in pyproject_text
    assert 'name = "psutil"' in pyproject_text


def test_apply_does_not_write_on_bad_version(tmp_path, rv, monkeypatch):
    repo = make_repo(tmp_path)
    monkeypatch.setattr(rv, "ROOT", repo)

    assert rv.main(["apply", "--version", "0.0.9"]) == 1

    assert '__version__ = "0.1.0"' in (repo / "version.py").read_text(encoding="utf-8")
    assert 'version = "0.1.0"' in (repo / "pyproject.toml").read_text(encoding="utf-8")


def test_apply_checks_both_files_before_writing(tmp_path, rv, monkeypatch):
    repo = make_repo(tmp_path)
    (repo / "pyproject.toml").write_text(
        '[project]\nversion = "0.1.0"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    monkeypatch.setattr(rv, "ROOT", repo)

    assert rv.main(["apply", "--version", "0.2.0"]) == 1

    assert '__version__ = "0.1.0"' in (repo / "version.py").read_text(encoding="utf-8")


def test_cli_current_and_next(tmp_path, rv, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    monkeypatch.setattr(rv, "ROOT", repo)

    assert rv.main(["current"]) == 0
    assert capsys.readouterr().out.strip() == "0.1.0"

    assert rv.main(["next"]) == 0
    assert capsys.readouterr().out.strip() == "0.1.1"

    assert rv.main(["next", "--version", "0.3.0"]) == 0
    assert capsys.readouterr().out.strip() == "0.3.0"
