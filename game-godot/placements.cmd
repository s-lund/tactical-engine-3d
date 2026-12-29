@echo off
rem Rebuild the three opening positions in memory. No live server or saved campaign.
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
