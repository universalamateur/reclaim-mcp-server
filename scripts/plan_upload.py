"""Print only the missing distribution paths. Never write to a registry."""

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

NAME = "reclaim-mcp-server"


def read_json(url: str):
    """Read public metadata without forwarding CI credentials."""
    with urlopen(url, timeout=20) as response:
        if response.headers.get("X-Next-Page") or 'rel="next"' in response.headers.get("Link", ""):
            raise ValueError(f"Incomplete registry inventory at {url}")
        return json.load(response)


def inventory(target: str, version: str):
    """Yield every matching filename and digest, including duplicate uploads."""
    if target == "pypi":
        try:
            release = read_json(f"https://pypi.org/pypi/{NAME}/{version}/json")
        except HTTPError as error:
            if error.code == 404:
                return
            raise
        if release["info"]["version"] != version or not release["urls"]:
            raise ValueError("Unexpected PyPI release metadata")
        for entry in release["urls"]:
            if entry["yanked"]:
                raise ValueError("Refusing to resume a yanked release")
            yield entry["filename"], entry["digests"]["sha256"]
        return

    api = f"https://gitlab.com/api/v4/projects/{int(os.environ['CI_PROJECT_ID'])}/packages"
    kind, ref = ("generic", f"v{version}") if target == "generic" else ("pypi", version)
    for package in read_json(f"{api}?package_type={kind}&package_name={NAME}&package_version={ref}"):
        if package["name"] != NAME or package["version"] != ref:
            continue
        if package["status"] != "default":
            raise ValueError("GitLab package is not ready")
        for entry in read_json(f"{api}/{int(package['id'])}/package_files"):
            yield entry["file_name"], entry["file_sha256"]


def missing_files(target: str, version: str) -> list[str]:
    """Check all remote files before allowing any local path into the upload list."""
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) or os.environ.get("CI_COMMIT_TAG") != f"v{version}":
        raise ValueError("Expected a matching release tag and package version")
    base = f"reclaim_mcp_server-{version}"
    files = [Path("dist") / f"{base}{suffix}" for suffix in ("-py3-none-any.whl", ".tar.gz")]
    hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in files}
    existing = set()
    for name, digest in inventory(target, version):
        if name not in hashes or hashes[name] != digest:
            raise ValueError(f"Unexpected or conflicting file on {target}: {name}")
        existing.add(name)
    return [str(path) for path in files if path.name not in existing]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=["pypi", "gitlab", "generic"])
    args = parser.parse_args()
    for filename in missing_files(args.target, os.environ["PACKAGE_VERSION"]):
        print(filename)
