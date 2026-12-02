"""生成打包用的构建元数据。

产出两样东西：

    build/version_info.txt   PyInstaller 的 Windows 版本资源，决定 exe 右键
                             "属性 → 详细信息" 里显示的文件版本/产品版本
    build_info.py            冻结后的 exe 用来回显构建标识（源码运行不看它，
                             见 version.py 的 _resolve_commit）

用法：

    uv run python tools/gen_version_file.py
    uv run python tools/gen_version_file.py --out-dir <其他目录>
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from version import __version__, get_build_id  # noqa: E402

PRODUCT_NAME = "psUtil 密码管理"
COMPANY_NAME = "shaobin2010"
EXE_NAME = "psutil-gui.exe"
COPYRIGHT = "© 2026 shaobin2010"

TEMPLATE = """\
# 由 tools/gen_version_file.py 生成，请勿手改
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={vers},
    prodvers={vers},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          '040904B0',
          [
            StringStruct('CompanyName', {company!r}),
            StringStruct('FileDescription', {description!r}),
            StringStruct('FileVersion', {version!r}),
            StringStruct('InternalName', {internal!r}),
            StringStruct('OriginalFilename', {filename!r}),
            StringStruct('ProductName', {product!r}),
            StringStruct('ProductVersion', {version!r}),
            StringStruct('Comments', {comments!r}),
            StringStruct('LegalCopyright', {copyright!r}),
          ]
        )
      ]
    ),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""

BUILD_INFO_TEMPLATE = '''\
"""由 tools/gen_version_file.py 生成，供冻结后的程序回显构建标识。请勿手改。"""

VERSION = {version!r}
GIT_COMMIT = {commit!r}
GIT_DIRTY = {dirty!r}
BUILD_TIME = {build_time!r}
'''

_COMMIT_RE = re.compile(r"\+g([0-9a-f]+)(\.dirty)?$")


def parse_version(text: str) -> tuple[int, int, int, int]:
    """把 ``0.1.0`` 变成 Windows 版本资源要求的四元组 ``(0, 1, 0, 0)``。"""
    match = re.match(r"(\d+)\.(\d+)\.(\d+)", text)
    if not match:
        raise ValueError(f"版本号格式不对（应为 MAJOR.MINOR.PATCH）: {text!r}")
    return (*[int(part) for part in match.groups()], 0)


def split_build_id(build_id: str) -> tuple[str, bool]:
    """从构建标识里拆出 (短提交号, 是否 dirty)，拿不到就返回 ("", False)。"""
    match = _COMMIT_RE.search(build_id)
    if not match:
        return "", False
    return match.group(1), bool(match.group(2))


def render(version: str, build_id: str) -> str:
    return TEMPLATE.format(
        vers=parse_version(version),
        version=version,
        company=COMPANY_NAME,
        description=PRODUCT_NAME,
        internal=Path(EXE_NAME).stem,
        filename=EXE_NAME,
        product=PRODUCT_NAME,
        comments=f"build {build_id}",
        copyright=COPYRIGHT,
    )


def render_build_info(version: str, build_id: str, build_time: str) -> str:
    commit, dirty = split_build_id(build_id)
    return BUILD_INFO_TEMPLATE.format(
        version=version, commit=commit, dirty=dirty, build_time=build_time
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成 exe 的版本资源与构建元数据")
    parser.add_argument("--out-dir", default=str(ROOT / "build"), help="version_info.txt 的输出目录")
    parser.add_argument("--build-info", default=str(ROOT / "build_info.py"), help="build_info.py 的输出路径")
    args = parser.parse_args(argv)

    build_id = get_build_id()
    build_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    version_file = out_dir / "version_info.txt"
    version_file.write_text(render(__version__, build_id), encoding="utf-8")

    build_info_file = Path(args.build_info)
    build_info_file.write_text(
        render_build_info(__version__, build_id, build_time), encoding="utf-8"
    )

    print(f"版本号   {__version__}")
    print(f"构建标识 {build_id}")
    print(f"已写入   {version_file}")
    print(f"已写入   {build_info_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
