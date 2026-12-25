# mcp-skills/server.py
from mcp.server.fastmcp import FastMCP
import json
import sys
from pathlib import Path
from tooling import ROOT, asset_discovery, clarification_request

# Initialize the MCP Server
mcp = FastMCP("Tactical Engine Skills")

@mcp.tool()
def grill_user(context: str, questions: list[str]) -> dict:
    """
    THE GRILL SKILL: Call this tool when requirements for a mechanic, asset, or edge-case are vague.
    Returns questions for the agent to ask in chat. Never reads the MCP stdin transport.
    """
    return clarification_request(context, questions)

@mcp.tool()
def run_playwright_test(url: str = "http://localhost:3000", delay_seconds: int = 3) -> str:
    """
    VISUAL DEBUGGER SKILL (From Video 1): Opens the Next.js frontend, waits for the scene to render,
    and takes a screenshot for the vision model to analyze UI bugs (like the speech bubble occlusion).
    """
    from playwright.sync_api import sync_playwright
    from urllib.request import urlopen

    if not 0 <= delay_seconds <= 10:
        raise ValueError("delay_seconds must be between 0 and 10")
    with urlopen(url, timeout=5) as response:
        if response.status != 200:
            raise ValueError(f"Frontend probe failed: {response.status}")

    scratch = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "visualizer-playwright" / "scripts"
    if str(scratch) not in sys.path:
        sys.path.insert(0, str(scratch))
    from visual_scratch import resolve_out_dir

    screenshot_path = resolve_out_dir(None) / "latest_test_render.png"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, timeout=10000)
        try:
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(url, timeout=20000, wait_until="domcontentloaded")
            page.wait_for_timeout(delay_seconds * 1000)
            page.screenshot(path=str(screenshot_path), timeout=10000)
        finally:
            browser.close()

    return f"Screenshot saved to {screenshot_path}. Please analyze this image to verify visual alignment."

@mcp.tool()
def generate_asset_index(public_folder_path: str = "") -> str:
    """
    Discover new images into a scratch candidate, preserving existing rich metadata.
    Relative paths are repo-root-relative, independent of the server's cwd.
    """
    folder = Path(public_folder_path) if public_folder_path else ROOT / "map-visualizer/public/assets"
    if not folder.is_absolute():
        folder = ROOT / folder
    candidate = asset_discovery(folder)
    output = ROOT / "tmp/visual-checks/asset-discovery.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(candidate, indent=2), encoding="utf-8")
    return f"Candidate saved to {output}; {len(candidate['new_paths'])} new paths. Review and merge both rich manifests."

if __name__ == "__main__":
    mcp.run()
