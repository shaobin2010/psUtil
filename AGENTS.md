# AGENTS.md

## AI 执行打包

`build-exe.ps1` 内部会删除旧产物目录。人手动执行时，终端会明确打印每个要删的绝对路径；AI 直接执行 `pwsh ./build-exe.ps1` 则会触发一个只显示安全删除包装脚本、看不出真实目标的授权弹窗。

AI 打包固定两步：

1. 在项目根目录把删除作为独立命令执行，让授权弹窗显示明确的路径：

   ```bash
   rm -rf dist/psutil-gui build/psutil-gui
   ```

   路径相对项目根目录，换开发目录后仍然有效。这一步只清理上次打包的产物，源码、`dist/psutil-gui-latest/` 和用户数据都不碰。

2. 再执行 `pwsh ./build-exe.ps1`。两个目录已不存在，脚本会跳过删除，不会再次弹窗。

完成标准：`dist/psutil-gui/psutil-gui.exe` 的文件属性里，FileVersion 是当前版本号，Comments 含当前提交号。

AI 代为执行 `pwsh ./tools/release.ps1` 时同样适用：脚本内部会调用 `build-exe.ps1`，先按上面两步清理旧产物再跑，避免内层删除触发看不清目标的授权弹窗。

## 其它约定

运行命令、版本号与仓库卫生见 README.md。
