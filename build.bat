@echo off
chcp 65001 >nul
REM 喝水小助手 一键打包脚本（PyInstaller onefile + windowed）
cd /d %~dp0

echo [1/2] 清理旧构建...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [2/2] 开始打包...
python -m PyInstaller --noconfirm --onefile --windowed ^
  --icon assets\icon.ico ^
  --add-data "assets;assets" ^
  --name 喝水小助手 ^
  app.py

echo.
if exist dist\喝水小助手.exe (
  echo 打包完成：dist\喝水小助手.exe
) else (
  echo 打包失败，请检查上面的报错。
)
pause
