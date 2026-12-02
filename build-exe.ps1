param(
    [string]$SpecPath = "psutil-gui.spec"
)

$ErrorActionPreference = "Stop"

# 用绝对路径，弹窗里能直接看出删的是哪里
$Root = (Resolve-Path (Split-Path -Parent $MyInvocation.MyCommand.Path)).Path

# 旧产物目录：显式删除，而不是让 PyInstaller 在内部悄悄删。
# 否则确认弹窗只显示"批量删除"，看不到具体路径。
$Targets = @(
    (Join-Path $Root 'dist\psutil-gui')
    (Join-Path $Root 'build\psutil-gui')
)

foreach ($Target in $Targets) {
    if (Test-Path -LiteralPath $Target) {
        Write-Host "删除旧产物: $Target"
        Remove-Item -LiteralPath $Target -Recurse -Force
    } else {
        Write-Host "跳过（不存在）: $Target"
    }
}

Write-Host "将生成: $(Join-Path $Root 'build\version_info.txt')"
Write-Host "将生成: $(Join-Path $Root 'build_info.py')"
Write-Host ""

# 1) 生成 exe 的版本资源（build/version_info.txt）和 build_info.py
uv run python tools/gen_version_file.py

# 2) 按仓库里的 spec 打包。用 -m 而不是 pyinstaller.exe：
#    本机 .venv\Scripts\pyinstaller.exe 这个 shim 会报 "Failed to canonicalize script path"
#    不用 --clean：上面的显式删除已经达到同样效果，再加会让内部又删一次、弹窗又看不见
uv run python -m PyInstaller --noconfirm $SpecPath

Write-Host ""
Write-Host "打包完成: $(Join-Path $Root 'dist\psutil-gui\psutil-gui.exe')"
Write-Host "版本信息: 右键 exe -> 属性 -> 详细信息"
