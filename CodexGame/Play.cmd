@echo off
setlocal
set "GODOT=%~dp0..\Godot_v4.8-stable_win64.exe\Godot_v4.8-stable_win64.exe"
if not exist "%GODOT%" exit /b 2
"%GODOT%" --path "%~dp0." %*
