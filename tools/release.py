#!/usr/bin/env python3
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
"""Announces a build to the Updater app.

usage: release.py <flashable zip> <download url> <updates/device.json of the manifest>

It only edits the JSON. Upload the zip first, because phones start asking for it as soon as the
change is pushed.
"""
import hashlib
import json
import pathlib
import sys
import zipfile

KEPT = 5


def metadata(path):
    with zipfile.ZipFile(path) as archive:
        return pairs(archive.read("META-INF/com/android/metadata").decode())


def pairs(text):
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        while block := file.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    path, url, feed = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
    if not url.startswith("https://"):
        sys.exit("The download has to use https.")
    meta = metadata(path)
    if feed.stem not in meta["pre-device"].split(","):
        sys.exit(f"{path.name} is for {meta['pre-device']}, not for {feed.stem}.")
    # TheAngelOS-0.3-alpha-20261223-sapphire.zip
    version = path.name.split("-")[1]
    release = {
        "datetime": int(meta["post-timestamp"]),
        "type": "unofficial",
        "version": version,
        "files": [
            {
                "filename": path.name,
                "os_patch_level": meta["post-security-patch-level"],
                "os_sdk_level": int(meta["post-sdk-level"]),
                "ota_property_files": meta["ota-property-files"].strip(),
                "sha256": sha256(path),
                "size": path.stat().st_size,
                "url": url,
            }
        ],
    }
    known = json.loads(feed.read_text()) if feed.exists() else []
    others = [entry for entry in known if entry["datetime"] != release["datetime"]]
    entries = sorted([release, *others], key=lambda entry: -entry["datetime"])[:KEPT]
    feed.write_text(json.dumps(entries, indent=2) + "\n", newline="\n")
    print(f"{feed}: {version} from {release['datetime']}, {len(entries)} in total")


if __name__ == "__main__":
    main()
