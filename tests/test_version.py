"""版本号与构建标识的测试。

这里最重要的一条是 test_pyproject_version_matches_version_module：
版本号有两处（version.py 与 pyproject.toml），靠这个测试卡住漂移。
"""

import importlib.util
import re
import sys
import tomllib
import types
from pathlib import Path

import pytest

import version

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _clear_build_id_cache():
    """get_build_id 有 lru_cache，每个用例前后都清掉，避免串味。"""
    version.get_build_id.cache_clear()
    yield
    version.get_build_id.cache_clear()


@pytest.fixture(scope="module")
def gen():
    """tools/gen_version_file.py 不是包，按文件加载。"""
    path = ROOT / "tools" / "gen_version_file.py"
    spec = importlib.util.spec_from_file_location("gen_version_file", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- 版本号

def test_version_is_semver():
    assert re.fullmatch(r"\d+\.\d+\.\d+", version.__version__), version.__version__


def test_pyproject_version_matches_version_module():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["version"] == version.__version__, (
        "version.py 与 pyproject.toml 的版本号不一致，改版本时两处都要改"
    )


def test_version_string_has_v_prefix():
    assert version.get_version_string() == f"v{version.__version__}"


# ---------------------------------------------------------------- 构建标识

def test_build_id_degrades_to_version_without_git(monkeypatch):
    monkeypatch.setattr(version, "_resolve_commit", lambda: (None, False))
    assert version.get_build_id() == version.__version__


def test_build_id_contains_commit(monkeypatch):
    monkeypatch.setattr(version, "_resolve_commit", lambda: ("1a2b3c4", False))
    assert version.get_build_id() == f"{version.__version__}+g1a2b3c4"


def test_build_id_marks_dirty_worktree(monkeypatch):
    monkeypatch.setattr(version, "_resolve_commit", lambda: ("1a2b3c4", True))
    assert version.get_build_id() == f"{version.__version__}+g1a2b3c4.dirty"


def test_build_id_uses_build_info_when_frozen(monkeypatch):
    fake = types.ModuleType("build_info")
    fake.GIT_COMMIT = "abcdef1"
    fake.GIT_DIRTY = False
    monkeypatch.setitem(sys.modules, "build_info", fake)
    monkeypatch.setattr(sys, "frozen", True, raising=False)

    assert version.get_build_id() == f"{version.__version__}+gabcdef1"


def test_build_id_survives_missing_build_info(monkeypatch):
    monkeypatch.setitem(sys.modules, "build_info", None)  # 让 import 失败
    monkeypatch.setattr(sys, "frozen", True, raising=False)

    assert version.get_build_id() == version.__version__


def test_build_id_is_cached(monkeypatch):
    calls = []

    def fake():
        calls.append(1)
        return "1a2b3c4", False

    monkeypatch.setattr(version, "_resolve_commit", fake)
    version.get_build_id()
    version.get_build_id()
    assert len(calls) == 1


# ---------------------------------------------------------------- Windows 版本资源

def test_parse_version_pads_to_four_parts(gen):
    assert gen.parse_version("0.1.0") == (0, 1, 0, 0)
    assert gen.parse_version("1.12.3") == (1, 12, 3, 0)


def test_parse_version_rejects_garbage(gen):
    with pytest.raises(ValueError):
        gen.parse_version("v1")


def test_split_build_id(gen):
    assert gen.split_build_id("0.1.0+g1a2b3c4") == ("1a2b3c4", False)
    assert gen.split_build_id("0.1.0+g1a2b3c4.dirty") == ("1a2b3c4", True)
    assert gen.split_build_id("0.1.0") == ("", False)


def test_render_contains_numeric_and_string_version(gen):
    text = gen.render("0.1.0", "0.1.0+g1a2b3c4")

    assert "filevers=(0, 1, 0, 0)" in text
    assert "prodvers=(0, 1, 0, 0)" in text
    assert "StringStruct('FileVersion', '0.1.0')" in text
    assert "build 0.1.0+g1a2b3c4" in text


def test_render_build_info_matches_build_id(gen):
    text = gen.render_build_info("0.1.0", "0.1.0+g1a2b3c4.dirty", "2026-12-02 12:00:00")

    assert "GIT_COMMIT = '1a2b3c4'" in text
    assert "GIT_DIRTY = True" in text


def test_generator_writes_both_files(gen, tmp_path):
    out_dir = tmp_path / "build"
    build_info = tmp_path / "build_info.py"

    assert gen.main(["--out-dir", str(out_dir), "--build-info", str(build_info)]) == 0
    assert "VSVersionInfo(" in (out_dir / "version_info.txt").read_text(encoding="utf-8")
    assert "GIT_COMMIT" in build_info.read_text(encoding="utf-8")
