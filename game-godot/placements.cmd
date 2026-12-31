@echo off
rem Rebuild placement comparisons in disposable sessions. No live server or player saves.
setlocal
pushd "%~dp0.."
uv run --project engine-backend --locked python game-godot/tools/scenery/encounters.py
if errorlevel 1 (
    popd
    pause
    exit /b 1
)
popd
call "%~dp0start.cmd" --windowed --resolution 1440x810 res://scenes/placements.tscn %*
