"""Repost one benchmark CamCraft inch project with the Mastercam outside-profile leads."""

import argparse
import gzip
import json
from pathlib import Path

from run_camcraft_mcp import CamCraftMcpClient


def generate(cli, source, out):
    out.mkdir(parents=True, exist_ok=False)
    project = out / "source.camproj"
    project.write_bytes(gzip.decompress(source.read_bytes()))
    client = CamCraftMcpClient(cli, out / "stderr.txt")
    try:
        client.rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "profile-leads", "version": "1"},
            },
        )
        client.notify("notifications/initialized")
        client.call_tool("open_project", {"path": str(project)})
        rough = "OP4 OUTER CONTOUR 120X80"
        finish = "OUTER PROFILE WALL FINISH"
        names = {op["name"] for op in client.call_tool("get_job", {})["operations"]}
        if rough not in names:
            raise ValueError("Expected the demo bracket outside contour")
        for op in [rough, finish] if finish in names else [rough]:
            # CamCraft calls the vertical move at the remote lead start a plunge.
            # The caller can check its stock clearance with check_demo_bracket_entries.
            params = {
                "entry": "plunge",
                "lead": {"linear": None, "arc": {"radius": 5}},
                "links": {
                    "approach": {
                        "ext_in": 10,
                        "ext_out": 10,
                        "start_point": [60, 84.7625],
                    }
                },
            }
            if op == rough:
                params["top_z"] = 15
            else:
                # Bind the finish to the same bottom perimeter as roughing. A whole
                # solid slice at the stock top would be above the faced model.
                geometry = client.call_tool(
                    "get_operation_geometry", {"operation": rough}
                )
                picks = [
                    {k: p[k] for k in ("model", "id")}
                    for p in geometry["source"]["picks"]
                ]
                client.call_tool(
                    "set_operation_geometry", {"operation": op, "picks": picks}
                )
                params.update(top_z=21, stepdown=21)
            client.call_tool("edit_operation", {"name": op, "params": params})
        client.call_tool("generate", {}, timeout=180)
        verification = client.call_tool("verify", {}, timeout=180)
        if not verification["gate"]["ok"] or verification["findings"]:
            raise ValueError(f"CamCraft verification failed: {verification}")
        (out / "native-verification.json").write_text(
            json.dumps(verification, indent=2) + "\n", encoding="utf8"
        )
        client.call_tool("save_project", {"path": str(out / "program.camproj")})
        client.call_tool("post", {"post": "Haas", "output": str(out / "program.nc")})
    finally:
        client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    generate(args.cli.resolve(), args.source.resolve(), args.out.resolve())
