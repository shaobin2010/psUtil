"""psUtil 的版本信息。

版本号只在这里改：``__version__`` 是唯一来源，``pyproject.toml`` 里的 version 必须
与它一致，``tests/test_version.py`` 会校验，改漏一处测试就红。

构建标识 = 版本号 + git 提交，用来回答"这份 exe 到底是哪次源码打出来的"：

    0.1.0+g1a2b3c4          干净工作区
    0.1.0+g1a2b3c4.dirty    有未提交改动

源码运行时直接问 git；打包成 exe 后没有 .git，改读打包时写进来的 build_info 模块
（由 tools/gen_version_file.py 生成）。
"""

from __future__ import annotations

import functools
import subprocess
import sys
from pathlib import Path

__version__ = "0.1.0"

_PROJECT_DIR = Path(__file__).resolve().parent


def get_version_string() -> str:
    """界面上显示的版本串，带 v 前缀，例如 ``v0.1.0``。"""
    return f"v{__version__}"


def _git(*args: str) -> str | None:
    """在项目目录跑一条 git 命令；不可用（没装 git、不在仓库里等）时返回 None。"""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=_PROJECT_DIR,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def _resolve_commit() -> tuple[str | None, bool]:
    """返回 (短提交号, 工作区是否有未提交改动)。"""
    if getattr(sys, "frozen", False):
        # 打包后没有 .git，只能读构建时写下的元数据
        try:
            import build_info  # type: ignore[import-not-found]
        except ImportError:
            return None, False
        return (
            getattr(build_info, "GIT_COMMIT", None),
            bool(getattr(build_info, "GIT_DIRTY", False)),
        )

    commit = _git("rev-parse", "--short", "HEAD")
    if not commit:
        return None, False
    return commit, bool(_git("status", "--porcelain"))


@functools.lru_cache(maxsize=1)
def get_build_id() -> str:
    """完整构建标识，例如 ``0.1.0+g1a2b3c4``；拿不到提交号时退化为纯版本号。"""
    commit, dirty = _resolve_commit()
    if not commit:
        return __version__
    return f"{__version__}+g{commit}{'.dirty' if dirty else ''}"
