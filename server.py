from pathlib import Path
import yaml
from fastmcp import FastMCP

mcp = FastMCP("studio-brain")
ROOT = Path(__file__).parent

@mcp.tool()
def get_studio_overview() -> dict:
    """Returns current studio_state.yaml plus lists of all documented device profiles and manuals."""
    state_file = ROOT / "studio_state.yaml"
    state = yaml.safe_load(state_file.read_text()) if state_file.exists() and state_file.stat().st_size > 0 else {}
    return {
        "studio_state": state,
        "device_profiles": sorted(p.stem for p in (ROOT / "devices").glob("*.yaml") if not p.stem.startswith("_")),
        "manuals": sorted(p.name for p in (ROOT / "manuals").glob("*")),
    }

@mcp.tool()
def get_device_profile(device_id: str) -> dict:
    """Loads the hardware definition YAML for a specific device ID."""
    path = ROOT / "devices" / f"{device_id}.yaml"
    if not path.exists():
        return {"error": f"Device '{device_id}' not found."}
    return yaml.safe_load(path.read_text())

if __name__ == "__main__":
    mcp.run()