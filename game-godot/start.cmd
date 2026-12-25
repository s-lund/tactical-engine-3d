@echo off
rem Starts the Godot version of the game while it is being built.  It starts and ends its own rules server.
rem   start.cmd                          credits and main menu
rem   start.cmd -- --start               straight into a sandbox fight with ready-made heroes
rem   start.cmd -- --play --pace 3       a script plays it
rem Another Godot than the one found here: set GODOT to the full path of the program.
setlocal enabledelayedexpansion
set "HERE=%~dp0"
set "PROJECT=%HERE%.."

if not defined GODOT for /f "delims=" %%f in ('where godot 2^>nul') do if not defined GODOT set "GODOT=%%f"
if not defined GODOT for /d %%d in ("%LOCALAPPDATA%\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_*") do for %%f in ("%%d\Godot_v4*_win64.exe") do set "GODOT=%%f"
if not defined GODOT (
	echo Godot 4.7 was not found.  Install it with   winget install GodotEngine.GodotEngine   or set GODOT to the program.
	pause
	exit /b 1
)
if not exist "%PROJECT%\engine-backend\.venv\Scripts\python.exe" (
	echo The rules server is prepared once ...
	uv sync --project "%PROJECT%\engine-backend" --locked --python 3.12 || (pause & exit /b 1)
)
if not exist "%HERE%sprites\fighter\sprite.json" (
	echo The drawings and models are missing.  Bring them in with   python game-godot\tools\import_models.py   and   python game-godot\tools\import_art.py
	pause
	exit /b 1
)
if not exist "%HERE%.godot\imported" (
	echo Godot reads all pictures and models once, that takes some minutes ...
	"%GODOT%" --headless --path "%HERE%." --import >nul
	"%GODOT%" --headless --path "%HERE%." --import >nul
)
start "" "%GODOT%" --path "%HERE%." %*
