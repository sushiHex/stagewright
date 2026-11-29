"""Run trusted project scripts in background Blender over local MCP stdio."""
import argparse
from pathlib import Path
import subprocess

from mcp.server.fastmcp import FastMCP


def serve(workspace, blender):
    workspace = workspace.resolve(strict=True)
    panel = Path(__file__).with_name("blender_publish.py").resolve()
    server = FastMCP("Stagewright Blender")

    @server.tool()
    def edit_scene(scene: str, script: str) -> str:
        """Run a trusted Python script on a working blend file. Return Blender's report."""
        paths = []
        for name, suffix in ((scene, ".blend"), (script, ".py")):
            path = (workspace / name).resolve(strict=True)
            if not path.is_relative_to(workspace) or path.suffix.lower() != suffix or not path.is_file():
                raise ValueError(f"Expected a {suffix} file in the selected workspace")
            paths.append(str(path))
        result = subprocess.run(
            [blender, "--background", "--threads", "2", paths[0], "--python-exit-code", "1",
             "--python", str(panel), "--python", paths[1]],
            cwd=workspace, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
        report = (result.stdout + result.stderr).strip()
        if result.returncode:
            raise RuntimeError(report or f"Blender exited with code {result.returncode}")
        return report

    server.run(transport="stdio")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--blender", default="blender", help="Blender executable")
    args = parser.parse_args()
    serve(args.workspace, args.blender)
