"""发布脚本 tools/release.ps1 的版本号计算与改写（只用标准库）。

子命令只向 stdout 打印版本号，方便 PowerShell 捕获：

    python tools/release_version.py current
    python tools/release_version.py next [--version 0.2.0]
    python tools/release_version.py apply --version 0.2.0
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_VERSION_RE = re.compile(r'(?m)^__version__\s*=\s*"([^"]+)"')
_PYPROJECT_VERSION_RE = re.compile(r'(?m)^version\s*=\s*"([^"]+)"')
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def read_current(root: Path = ROOT) -> str:
    """从 version.py 读取当前版本号（唯一来源）。"""
    path = root / "version.py"
    if not path.exists():
        raise ValueError(f"找不到版本文件 {path}")
    text = path.read_text(encoding="utf-8")
    match = _VERSION_RE.search(text)
    if not match:
        raise ValueError(f"在 {path} 中找不到 __version__")
    value = match.group(1)
    if not _SEMVER_RE.fullmatch(value):
        raise ValueError(f"当前版本号格式不对（应为 MAJOR.MINOR.PATCH）: {value!r}")
    return value


def parse(version: str) -> tuple[int, int, int]:
    if not _SEMVER_RE.fullmatch(version):
        raise ValueError(f"版本号应为 MAJOR.MINOR.PATCH: {version!r}")
    major, minor, patch = (int(part) for part in version.split("."))
    return major, minor, patch


def bump_patch(version: str) -> str:
    major, minor, patch = parse(version)
    return f"{major}.{minor}.{patch + 1}"


def resolve_target(current: str, requested: str | None = None) -> str:
    """确定目标版本：显式版本优先，否则 patch + 1。目标是旧版本时报错。"""
    target = requested if requested is not None else bump_patch(current)
    if parse(target) <= parse(current):
        raise ValueError(f"目标版本 {target} 不高于当前版本 {current}")
    return target


def _replace_one(path: Path, pattern: re.Pattern[str], replacement: str) -> None:
    text = path.read_text(encoding="utf-8")
    updated, count = pattern.subn(replacement, text)
    if count != 1:
        raise ValueError(f"在 {path} 中期望恰好匹配 1 处版本号，实际匹配 {count} 处")
    path.write_text(updated, encoding="utf-8")


def apply_target(root: Path, target: str) -> None:
    """把目标版本同时写进 version.py 与 pyproject.toml。"""
    current = read_current(root)
    resolve_target(current, target)

    version_path = root / "version.py"
    pyproject_path = root / "pyproject.toml"
    replacements = (
        (version_path, _VERSION_RE, f'__version__ = "{target}"'),
        (pyproject_path, _PYPROJECT_VERSION_RE, f'version = "{target}"'),
    )
    # 先确认两处都恰好匹配 1 次，避免写了一半才失败。
    for path, pattern, _ in replacements:
        count = len(pattern.findall(path.read_text(encoding="utf-8")))
        if count != 1:
            raise ValueError(f"在 {path} 中期望恰好匹配 1 处版本号，实际匹配 {count} 处")

    for path, pattern, replacement in replacements:
        _replace_one(path, pattern, replacement)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="发布用的版本号计算与改写")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("current", help="打印当前版本号")

    nxt = sub.add_parser("next", help="打印目标版本号（默认 patch + 1）")
    nxt.add_argument("--version", help="显式指定目标版本号")

    apply_cmd = sub.add_parser("apply", help="改写 version.py 与 pyproject.toml")
    apply_cmd.add_argument("--version", required=True, help="目标版本号")

    args = parser.parse_args(argv)

    try:
        if args.command == "current":
            print(read_current())
        elif args.command == "next":
            print(resolve_target(read_current(), args.version))
        else:
            apply_target(ROOT, args.version)
            print(args.version)
    except (OSError, ValueError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
