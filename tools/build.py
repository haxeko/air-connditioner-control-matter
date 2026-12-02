#!/usr/bin/env python3
"""Haxeko release build: next build number, `idf.py build`, package into firmware/.

    python tools/build.py

1. version.json "build" + 1 (the version becomes MAJOR.MINOR.BUILD, Matter SoftwareVersion = BUILD).
2. idf.py build. On failure version.json gets its old number back.
3. tools/package_firmware.py: firmware/<Slug>_v<version>.bin, _factory.bin, .ota, ...

The build number only grows, also when MAJOR or MINOR change. Commit version.json with every
release. A plain `idf.py build` (debugging) keeps the current number.
"""
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
VF = ROOT / "version.json"


def save(v):
    VF.write_text(json.dumps(v, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    v = json.loads(VF.read_text(encoding="utf-8"))
    old = dict(v)
    v["build"] += 1
    version = f'{v["major"]}.{v["minor"]}.{v["build"]}'
    save(v)
    print(f"building {v['product_name']} v{version} (build {v['build']})", flush=True)
    idf_path = os.environ.get("IDF_PATH")
    cmd = [sys.executable, os.path.join(idf_path, "tools", "idf.py"), "build"] if idf_path else ["idf.py", "build"]
    try:
        subprocess.run(cmd, cwd=ROOT, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        save(old)
        print(f"build failed ({e}); version.json stays at {old['major']}.{old['minor']}.{old['build']}", file=sys.stderr)
        return 1
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "package_firmware.py")], cwd=ROOT)
    if r.returncode != 0:
        return r.returncode
    print(f"OK: {v['slug']}_v{version} (SoftwareVersion {v['build']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
