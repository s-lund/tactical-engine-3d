@echo off
rem Offline 3D scenery review. This scene does not open a campaign or start a rules server.
setlocal
if not exist "%~dp0models\sun_headstone\sun_headstone.glb" (
    echo Build the scenery with game-godot\tools\scenery\build.py and run the Godot import first.
    pause
    exit /b 1
)
call "%~dp0start.cmd" --windowed --resolution 1280x720 res://scenes/scenery.tscn %*
