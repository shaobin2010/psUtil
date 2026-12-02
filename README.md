psUtil — 简单密码生成与存储工具

使用 `uv` 管理运行任务 (示例使用 `uv run`):

- 安装依赖（可选，开发依赖用于运行测试）:

```
uv venv --python C:\Python\Python312-64\python.exe
uv add PyQt6
uv add pytest
```

- 启动 GUI:

```powershell
uv run gui
```

- 运行测试:

```powershell
uv run test
```

说明:
- `tests/test_psutil.py` 提供基础单元测试，使用 `pytest`。

### 打包 exe（PyInstaller 窗口模式，不带控制台）:

```powershell
pwsh ./build-exe.ps1
```

等价命令（直接调用 uv + PyInstaller）:

```powershell
uv run pyinstaller --noconfirm --clean --windowed --name psutil-gui --icon icons\app_icon.ico --add-data "icons\app_icon.ico;icons" gui.py
```
