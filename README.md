psUtil — 简单密码生成与存储工具

使用 `uv` 管理依赖与运行（示例使用 `uv run`）。

## 安装依赖

```powershell
# 分步安装
#uv venv --python C:\Python\Python312-64\python.exe
uv venv --python 3.12
uv add PyQt6
uv add pytest

# 统一安装
uv venv
uv sync --frozen
```

## 启动 GUI

```powershell
uv run gui.py
```

## 运行测试

```powershell
uv run python -m pytest
```

- `tests/test_version.py`：版本号格式、与 `pyproject.toml` 是否一致、构建标识的取值。
- `tests/test_gui.py`：标题、状态栏、关于对话框里是否真的显示了版本号（无显示环境也能跑）。
- `tests/test_add_password.py`：「添加密码」的数据层与界面流程，含重名确认与输入校验。

> 为什么不是 `uv run pytest`：项目路径含中文时，uv 生成的 `.exe` 启动器会报
> `Failed to canonicalize script path`。用 `python -m pytest` 绕过；打包同理用
> `python -m PyInstaller`，不要直接调 `pyinstaller`。

## 版本号

版本号只有一处来源：`version.py` 里的 `__version__`。

- `pyproject.toml` 里的 `version` 必须与它一致，`tests/test_version.py` 会校验，改漏一处测试就红；
- 发新版时改这两处即可，没有生成步骤；
- 界面上：窗口标题与状态栏显示 `v0.1.0`，`帮助 → 关于` 里还能看到构建标识。

**构建标识**回答“这份 exe 是哪次源码打出来的”：`0.1.0+g1a2b3c4`，工作区有未提交改动时带 `.dirty`。源码运行时直接读 git；打包后没有 `.git`，改读构建时写进包里的 `build_info.py`。

## 添加密码

「添加」Tab 用于录入已有的密码：输入服务器名和密码后，若该服务器名不存在则直接新增；若已存在会弹窗确认，确认后追加一条新记录，新密码成为最新密码，**旧记录仍保留**。服务器名和密码均不能包含逗号或换行。

## 发布脚本

`tools/release.ps1` 串起一次发布，默认不创建 GitHub Release：

```powershell
pwsh ./tools/release.ps1              # patch + 1：0.1.0 -> 0.1.1
pwsh ./tools/release.ps1 0.2.0        # 显式版本号
pwsh ./tools/release.ps1 -Release     # 打包后创建并发布 GitHub Release
pwsh ./tools/release.ps1 -Draft       # 同上，但先建草稿
pwsh ./tools/release.ps1 -DryRun      # 只打印将执行的步骤
```

流程：前置检查（工作区干净 / 当前分支 `master` / tag 不存在）→ 改 `version.py` 与 `pyproject.toml`（由 `tools/release_version.py` 计算并改写）→ `uv run python -m pytest` → `git commit -am "chore: 发布 vX.Y.Z"` → 打轻量标签 `X.Y.Z` → `git push origin master X.Y.Z` → 调 `build-exe.ps1` 重新打包 → 可选 GitHub Release（标题 `vX.Y.Z`，自动生成 notes，附 `dist\psutil-gui\psutil-gui.exe`）。

用轻量标签并显式推送，而不是 `--follow-tags`：现有 `0.1.0` 是轻量标签，`--follow-tags` 只推附注标签，不会把 tag 推上去。任一步失败脚本即停，已改的版本号文件不回滚，方便排查。

## 打包 exe（PyInstaller 窗口模式，不带控制台）

```powershell
pwsh ./build-exe.ps1
```

脚本先调 `tools/gen_version_file.py` 生成 `build/version_info.txt`（exe 的文件属性）和 `build_info.py`（构建标识），再按 `psutil-gui.spec` 打包。等价的手工命令：

```powershell
uv run python tools/gen_version_file.py
uv run python -m PyInstaller --noconfirm --clean psutil-gui.spec
```

产物在 `dist\psutil-gui\`。右键 exe → 属性 → 详细信息，可看到文件版本、产品版本与构建标识。
