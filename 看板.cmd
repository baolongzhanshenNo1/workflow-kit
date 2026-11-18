@echo off
chcp 65001 >nul
setlocal
title SITUATION ROOM · 全局态势大屏

echo [1/3] 前端构建（只改了前端代码时才需要）...
pushd E:\Tools\workflow-kit\situation-room
if not exist node_modules (
  echo     首次运行，安装依赖 ...
  call npm install --registry=https://registry.npmmirror.com --no-audit --no-fund
  node node_modules\esbuild\install.js
)
if not exist dist\index.html (
  echo     首次运行，构建 ...
  call npm run build
)
popd

echo [2/3] 启动只读账本服务 (127.0.0.1:8770，同时托管大屏) ...
pushd E:\Tools\workflow-kit
start "situation-room data" /min cmd /c "node server.mjs --no-open"
popd

timeout /t 4 >nul

echo [3/3] 打开浏览器 ...
start "" http://127.0.0.1:8770/

echo.
echo   全局态势大屏： http://127.0.0.1:8770/
echo   快捷键： T 切深浅主题 / D 切演示录制模式 / Esc 关抽屉
echo   前端改动后： cd situation-room ^&^& npm run build，再刷新
echo   关闭： 关掉那个最小化的命令行窗口即可
echo.
timeout /t 5 >nul
endlocal
