param(
    [string]$Version,
    [switch]$Release,
    [switch]$Draft,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = (Resolve-Path (Join-Path $ScriptDir '..')).Path
$Helper = Join-Path $Root 'tools\release_version.py'

# 注意：AI 代跑本脚本时，仍需按 AGENTS.md 先把 dist/psutil-gui 与 build/psutil-gui
# 作为独立命令删除，否则脚本内 build-exe.ps1 的删除会触发看不清目标的授权弹窗。

function Get-HelperVersion {
    param([string[]]$HelperArgs)

    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($python) {
        $lines = & python $Helper @HelperArgs
    } else {
        $lines = & uv run python $Helper @HelperArgs
    }
    if ($LASTEXITCODE -ne 0) {
        throw "版本号助手执行失败: $($HelperArgs -join ' ')"
    }
    return (($lines | Out-String).Trim())
}

function Run-Step {
    param([string]$Description, [scriptblock]$Action)

    if ($DryRun) {
        Write-Host "[DRY-RUN] $Description"
        return
    }
    Write-Host "==> $Description"
    $global:LASTEXITCODE = 0
    & $Action
    if ($LASTEXITCODE -ne 0) {
        throw "步骤失败（exit $LASTEXITCODE）: $Description"
    }
}

Push-Location $Root
try {
    $status = & git status --porcelain
    if ($status) {
        throw "工作区不干净，请先提交或清理改动后再发布"
    }

    $branch = (& git branch --show-current).Trim()
    if ($branch -ne 'master') {
        throw "当前分支是 '$branch'，发布必须在 master 上执行"
    }

    $current = Get-HelperVersion -HelperArgs @('current')
    if ($Version) {
        $target = Get-HelperVersion -HelperArgs @('next', '--version', $Version)
    } else {
        $target = Get-HelperVersion -HelperArgs @('next')
    }
    Write-Host "版本号: $current -> $target"

    $localTag = & git rev-parse -q --verify "refs/tags/$target" 2>$null
    if ($LASTEXITCODE -eq 0 -and $localTag) {
        throw "标签 $target 已存在"
    }
    $remoteTag = & git ls-remote --tags origin "refs/tags/$target" 2>$null
    if ($remoteTag) {
        throw "远程已存在标签 $target"
    }

    Run-Step "写入版本号 $target" {
        Get-HelperVersion -HelperArgs @('apply', '--version', $target) | Out-Null
    }

    Run-Step '验证: uv run python -m pytest' {
        & uv run python -m pytest
    }

    Run-Step "提交 chore: 发布 v$target" {
        & git commit -am "chore: 发布 v$target"
    }

    Run-Step "打轻量标签 $target" {
        & git tag $target
    }

    Run-Step "推送 master 与标签 $target" {
        & git push origin master $target
    }

    Run-Step '重新打包 exe' {
        & pwsh -NoProfile -File (Join-Path $Root 'build-exe.ps1')
    }

    if ($Release -or $Draft) {
        $ghCmd = Get-Command gh -ErrorAction SilentlyContinue
        if ($ghCmd) {
            $ghPath = $ghCmd.Source
        } else {
            $ghPath = 'C:\Program Files\GitHub CLI\gh.exe'
        }
        if (-not (Test-Path -LiteralPath $ghPath)) {
            throw "找不到 GitHub CLI: $ghPath"
        }

        $exe = Join-Path $Root 'dist\psutil-gui\psutil-gui.exe'
        if (-not $DryRun -and -not (Test-Path -LiteralPath $exe)) {
            throw "找不到打包产物: $exe"
        }

        $ghArgs = @('release', 'create', "v$target", $exe, '--title', "v$target", '--generate-notes')
        if ($Draft) {
            $ghArgs += '--draft'
        }
        $releaseLabel = if ($Draft) { "创建草稿 Release v$target" } else { "发布 Release v$target" }
        Run-Step $releaseLabel {
            & $ghPath @ghArgs
        }
    }

    Write-Host ''
    if ($DryRun) {
        Write-Host "试运行完成: v$target（未做任何改动）"
    } else {
        Write-Host "发布完成: v$target"
    }
} finally {
    Pop-Location
}
