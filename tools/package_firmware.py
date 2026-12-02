#!/usr/bin/env python3
"""Package a finished build into firmware/ with the model slug and the version in the file names.

Normally run by tools/build.py. On its own (after `idf.py build`, ESP-IDF terminal):

    python tools/package_firmware.py

Creates in firmware/ (slug from version.json, version = PROJECT_VER of the build, e.g. 1.8.3):
    ACIRMatterS3_v1.8.3.bin                 application: upload on the web page, or flash at 0x40000
                                            (keeps Wi-Fi, pairing, profiles)
    ACIRMatterS3_v1.8.3_factory.bin         merged image, flash at 0x0 (first flash, erases NVS)
    ACIRMatterS3_v1.8.3.ota                 Matter OTA image (VID/PID from version.json, SoftwareVersion = build)
    ACIRMatterS3_v1.8.3_bootloader.bin      bootloader only, flash at 0x0 (keeps NVS data)
    ACIRMatterS3_v1.8.3_partitions.bin      partition table only, flash at 0xC000 (keeps NVS data)
    ACIRMatterS3_v1.8.3_symbols.txt.gz      function addresses, for tools/decode_backtrace.py
removes the files of other versions, and prints the SHA-256 lines for firmware/README.md.
"""
import glob
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
OUT = os.path.join(ROOT, "firmware")
OLD_PREFIX = "ac_matter_ir_"   # names used up to v1.7.0


def write_symbols(desc, out_path):
    """Function symbols of the ELF: '<address> <size> <name>' in hex, sorted by address.

    The first line carries the SHA-256 of the ELF: the device reports its first characters with a crash
    report, so the decoder can tell whether the addresses belong to this build.
    """
    elf = os.path.join(BUILD, desc["app_elf"])
    nm = desc.get("monitor_toolprefix", "xtensa-esp32s3-elf-") + "nm"
    out = subprocess.run([nm, "-n", "-S", "-C", "--defined-only", elf], check=True, capture_output=True, text=True).stdout
    with open(elf, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    lines = [f"# {desc['project_name']} {desc['project_version']} elf_sha256 {sha}"]
    for line in out.splitlines():
        parts = line.split(" ", 3)
        if len(parts) == 4 and parts[2] in "TtWw":      # address size type name: code only
            lines.append(f"{parts[0]} {parts[1]} {parts[3]}")
    # mtime=0 and no file name in the header: the same build gives the same file
    with open(out_path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        gz.write(("\n".join(lines) + "\n").encode("utf-8"))
    print(f"{len(lines) - 1} function symbols -> {os.path.basename(out_path)}")


def find_ota_tool():
    """ota_image_tool.py of the connectedhomeip copy that the build used."""
    for base in (os.environ.get("ESP_MATTER_PATH", ""), os.path.join(ROOT, "managed_components", "espressif__esp_matter")):
        p = os.path.join(base, "connectedhomeip", "connectedhomeip", "src", "app", "ota_image_tool.py")
        if base and os.path.exists(p):
            return p
    return None


def main() -> int:
    desc_path = os.path.join(BUILD, "project_description.json")
    if not os.path.exists(desc_path):
        print("build/project_description.json missing: run `idf.py build` first", file=sys.stderr)
        return 1
    with open(desc_path, encoding="utf-8") as f:
        desc = json.load(f)
    with open(os.path.join(ROOT, "version.json"), encoding="utf-8") as f:
        ver = json.load(f)
    version = desc["project_version"]
    expected = f'{ver["major"]}.{ver["minor"]}.{ver["build"]}'
    if version != expected:
        print(f"build/ is version {version} but version.json says {expected}: build again", file=sys.stderr)
        return 1
    base = f'{ver["slug"]}_v{version}'
    files = {
        "app": f"{base}.bin",
        "factory": f"{base}_factory.bin",
        "ota": f"{base}.ota",
        "boot": f"{base}_bootloader.bin",
        "part": f"{base}_partitions.bin",
        "symbols": f"{base}_symbols.txt.gz",
    }
    os.makedirs(OUT, exist_ok=True)
    keep = set(files.values())
    for old in glob.glob(os.path.join(OUT, f'{ver["slug"]}_v*')) + glob.glob(os.path.join(OUT, OLD_PREFIX + "*")):
        if os.path.basename(old) not in keep:
            os.remove(old)

    name = desc["project_name"]
    subprocess.run([sys.executable, "-m", "esptool", "--chip", desc.get("target", "esp32s3"), "merge-bin",
                    "-o", os.path.join(OUT, files["factory"]), "@flash_args"], cwd=BUILD, check=True)
    shutil.copyfile(os.path.join(BUILD, f"{name}.bin"), os.path.join(OUT, files["app"]))
    shutil.copyfile(os.path.join(BUILD, "bootloader", "bootloader.bin"), os.path.join(OUT, files["boot"]))
    shutil.copyfile(os.path.join(BUILD, "partition_table", "partition-table.bin"), os.path.join(OUT, files["part"]))
    write_symbols(desc, os.path.join(OUT, files["symbols"]))

    tool = find_ota_tool()
    if tool is None:
        print("ota_image_tool.py not found: no .ota file", file=sys.stderr)
        del files["ota"]
    else:
        subprocess.run([sys.executable, tool, "create", "-v", ver["vid"], "-p", ver["pid"], "-vn", str(ver["build"]),
                        "-vs", version, "-da", "sha256", os.path.join(BUILD, f"{name}.bin"),
                        os.path.join(OUT, files["ota"])], check=True)

    print(f"\nfirmware v{version} ({ver['product_name']}, SoftwareVersion {ver['build']}), SHA-256:")
    for key in ("app", "factory", "ota", "boot", "part"):
        if key in files:
            with open(os.path.join(OUT, files[key]), "rb") as f:
                print(f"- `{hashlib.sha256(f.read()).hexdigest()}`  {files[key]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
