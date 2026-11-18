@echo off
rem wfk-board — 本地大屏：起一个端口（默认 8770），浏览器直接看。
rem 只读：不写任何仓库；只 bind 127.0.0.1，不出网。
rem 用法：双击本文件，或 `wfk-board --port 8800 --no-open`
setlocal
cd /d "%~dp0"

where node >nul 2>nul
if errorlevel 1 (
  echo [wfk-board] 找不到 node，请先装 Node 22+ 或把 node 加进 PATH
  exit /b 1
)

node "%~dp0server.mjs" --port 8770 %*
exit /b %ERRORLEVEL%
