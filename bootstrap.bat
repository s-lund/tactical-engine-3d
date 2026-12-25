@echo off
echo ==================================================
echo   Bootstrapping Tactical Engine Environment...
echo ==================================================

echo.
echo [1/3] Syncing Backend (Game Logic Engine)...
cd engine-backend
uv sync
cd ..

echo.
echo [2/3] Syncing Frontend (Visualizer)...
cd map-visualizer
call npm install
cd ..

echo.
echo [3/3] Syncing AI Agent Skills (MCP Server)...
cd mcp-skills
uv sync
echo Installing Playwright browsers for Visual Debugger Skill...
uv run playwright install chromium
cd ..

echo.
echo ==================================================
echo   Environment ready! 
echo   Your AI agent can now use the workspace tools.
echo ==================================================