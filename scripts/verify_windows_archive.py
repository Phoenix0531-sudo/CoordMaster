"""Verify a frozen Windows ZIP, sidecar, license inventory and project version.

Read-only: does not extract the archive or alter any existing files.
"""

import hashlib
import json
import re
import sys
import tomllib
import zipfile
from pathlib import Path


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main(archive: Path) -> None:
    project = Path(__file__).resolve().parents[1]
    project_version = tomllib.loads((project / "pyproject.toml").read_text("utf-8"))[
        "project"
    ]["version"]
    if not re.search(rf"(?:^|[-_])v?{re.escape(project_version)}(?:[-_]|\.zip$)", archive.name):
        raise RuntimeError(f"Archive filename must include v{project_version}: {archive.name}")

    expected_line = archive.with_name(archive.name + ".sha256").read_text("ascii").strip()
    expected_hash, separator, filename = expected_line.partition("  ")
    if separator != "  " or filename != archive.name or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
        raise RuntimeError("Malformed SHA-256 sidecar or wrong ZIP filename")
    with archive.open("rb") as stream:
        actual_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    if expected_hash != actual_hash:
        raise RuntimeError("ZIP SHA-256 and sidecar do not match")

    with zipfile.ZipFile(archive) as bundle:
        names = bundle.namelist()
        if len(names) != len(set(names)):
            raise RuntimeError("ZIP contains duplicate paths")
        if bundle.testzip() is not None:
            raise RuntimeError("ZIP contains an invalid CRC entry")
        contents = {name for name in names if not name.endswith("/")}
        prefix = "CoordMaster/"
        required_sources = {
            prefix + "README.md": project / "README.md",
            prefix + "README.zh-CN.md": project / "README.zh-CN.md",
            prefix + "LICENSE.txt": project / "LICENSE",
            prefix + "THIRD_PARTY_NOTICES.txt": project / "THIRD_PARTY_NOTICES.txt",
            prefix + "licenses/SOURCE_ACCESS.md": project / "licenses" / "SOURCE_ACCESS.md",
        }
        for member, source in required_sources.items():
            if member not in contents:
                raise RuntimeError(f"ZIP is missing required file: {member}")
            if bundle.read(member) != source.read_bytes():
                raise RuntimeError(f"ZIP file differs from current source: {member}")
        if prefix + "CoordMaster.exe" not in contents:
            raise RuntimeError("ZIP is missing the executable")
        expected_native_names = {
            item.name for item in (project / "licenses/native-deps").iterdir() if item.is_file()
        }
        actual_native_names = {
            path.removeprefix(prefix + "licenses/native-deps/")
            for path in contents
            if path.startswith(prefix + "licenses/native-deps/")
        }
        if expected_native_names != actual_native_names:
            raise RuntimeError("Native license filenames differ from project inventory")
        for name in expected_native_names:
            member = prefix + "licenses/native-deps/" + name
            if bundle.read(member) != (project / "licenses/native-deps" / name).read_bytes():
                raise RuntimeError(f"Native license changed: {member}")
        for name in (
            "libffi-3.4.6-LICENSE.txt",
            "libjpeg-turbo-3.1.4.1-LICENSE.md",
        ):
            member = prefix + "licenses/native-deps/" + name
            if member not in contents:
                raise RuntimeError(f"Missing pinned native license: {member}")
        for obsolete in ("libffi-LICENSE.txt", "libjpeg-turbo-LICENSE.md"):
            if prefix + "licenses/native-deps/" + obsolete in contents:
                raise RuntimeError(f"Obsolete unpinned license still bundled: {obsolete}")

        inventory = json.loads(bundle.read(prefix + "licenses/native-libraries.json"))
        actual_dlls = {
            path[len(prefix + "_internal/") :]: path
            for path in contents
            if path.startswith(prefix + "_internal/") and path.lower().endswith(".dll")
        }
        inventory_paths = [library["path"] for library in inventory]
        if len(inventory_paths) != len(set(inventory_paths)) or set(inventory_paths) != set(actual_dlls):
            raise RuntimeError("DLL inventory must list every packaged DLL exactly once")
        for library in inventory:
            name = library["path"]
            if name not in actual_dlls:
                raise RuntimeError(f"Inventory DLL missing from ZIP: {name}")
            if sha256(bundle.read(actual_dlls[name])) != library["sha256"]:
                raise RuntimeError(f"Inventory digest mismatch: {name}")

        versions = json.loads(bundle.read(prefix + "licenses/versions.json"))
        extension_count = sum(path.lower().endswith(".pyd") for path in contents)
        print(f"ARCHIVE_VERIFY_PASS version={project_version} zip_sha256={actual_hash}")
        print(f"ZIP_ENTRIES={len(names)} DLLS={len(actual_dlls)} PYDS={extension_count}")
        print(f"RUNTIME_VERSIONS={json.dumps(versions, ensure_ascii=False, sort_keys=True)}")
        print("README_NOTICES_SOURCE_ACCESS_AND_PINNED_LICENSES_MATCH_PASS")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/verify_windows_archive.py path/to/ZIP")
    main(Path(sys.argv[1]).resolve())
