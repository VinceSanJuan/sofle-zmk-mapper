"""Build ZMK firmware inside the zmk-build-arm Docker container.

Mirrors zmkfirmware/zmk build-user-config.yml (v0.3.0) for selected build.yaml entries.
Repo is mounted at /zmk-config, west workspace (cached volume) at /west.
Usage: python3 build_targets.py <artifact-name> [<artifact-name> ...]
"""
import hashlib
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

REPO = Path("/zmk-config")
WS = Path("/west")
OUT = REPO / "firmware"


def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=WS, **kw)


def main(artifacts):
    entries = {e.get("artifact-name"): e for e in yaml.safe_load((REPO / "build.yaml").read_text())["include"]}
    missing = [a for a in artifacts if a not in entries]
    if missing:
        sys.exit(f"Not in build.yaml: {missing}. Known: {sorted(k for k in entries if k)}")

    # Fresh copy of config/ in the workspace (same as the GitHub workflow).
    cfg = WS / "config"
    shutil.rmtree(cfg, ignore_errors=True)
    shutil.copytree(REPO / "config", cfg)

    if not (WS / ".west").exists():
        run(["west", "init", "-l", str(cfg)])
    west_hash = hashlib.sha256((cfg / "west.yml").read_bytes()).hexdigest()
    stamp = WS / ".west_yml.sha256"
    if not stamp.exists() or stamp.read_text() != west_hash:
        run(["west", "update", "--fetch-opt=--filter=tree:0"])
        run(["west", "zephyr-export"])
        stamp.write_text(west_hash)

    OUT.mkdir(exist_ok=True)
    for name in artifacts:
        e = entries[name]
        cmd = ["west", "build", "-p", "auto", "-s", "zmk/app", "-d", f"/west/build/{name}", "-b", e["board"]]
        if e.get("snippet"):
            for s in e["snippet"].split():
                cmd += ["-S", s]
        cmd += ["--", f"-DZMK_CONFIG={cfg}", f"-DZMK_EXTRA_MODULES={REPO}"]
        if e.get("shield"):
            cmd.append(f"-DSHIELD={e['shield']}")
        cmd += shlex.split(e.get("cmake-args", ""))
        run(cmd)
        shutil.copy(f"/west/build/{name}/zephyr/zmk.uf2", OUT / f"{name}.uf2")
        print(f"==> firmware/{name}.uf2", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or ["nice_sofle_left_oled", "nice_sofle_right_oled"])
