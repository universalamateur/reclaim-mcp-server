"""Check local distributions and read public release metadata. Never publish."""

import argparse
import hashlib
import json
import os
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import quote

import httpx
import jsonschema

from reclaim_mcp import __version__
from reclaim_mcp.profiles import PROFILES

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "https://gitlab.com/universalamateur1/reclaim-mcp-server"
API = "https://gitlab.com/api/v4/projects/77422896"
SCHEMA = "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
NAME = "reclaim-mcp-server"
MCP_NAME = f"io.github.universalamateur/{NAME}"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def check_manifest(server: dict, version: str) -> None:
    """Check fields the schema permits clients to ignore or omit."""
    require(server["name"] == MCP_NAME and server["version"] == version, "MCP identity or version mismatch")
    (package,) = server["packages"]
    require(package["identifier"] == NAME and package["registryType"] == "pypi", "Unexpected package")
    require(package["version"] == version and package["transport"]["type"] == "stdio", "Package version or transport")
    variables = {entry["name"]: entry for entry in package["environmentVariables"]}
    require(
        len(package["environmentVariables"]) == 2 and set(variables) == {"RECLAIM_API_KEY", "RECLAIM_TOOL_PROFILE"},
        "Expected one API key and one profile declaration",
    )
    key = variables["RECLAIM_API_KEY"]
    require(key.get("isSecret") is True and key.get("isRequired") is True, "API key must be required and secret")
    require("value" not in key and "default" not in key, "Do not ship an API key")
    profile = variables["RECLAIM_TOOL_PROFILE"]
    require(
        set(profile["choices"]) == set(PROFILES) and profile["default"] == "full" and not profile.get("isRequired"),
        "Tool profile mismatch",
    )


def check_local(version: str) -> None:
    """Compare the wheel and source archive with this checkout without executing either."""
    base = f"reclaim_mcp_server-{version}"
    files = {p.relative_to(ROOT / "src").as_posix(): p.read_bytes() for p in (ROOT / "src/reclaim_mcp").rglob("*.py")}
    with zipfile.ZipFile(ROOT / f"dist/{base}-py3-none-any.whl") as wheel:
        wheel_files = {p: wheel.read(p) for p in wheel.namelist() if p.endswith(".py")}
        metadata = wheel.read(f"{base}.dist-info/METADATA")
    with tarfile.open(ROOT / f"dist/{base}.tar.gz") as archive:
        source = {p.name.removeprefix(f"{base}/"): archive.extractfile(p).read() for p in archive if p.isfile()}
    source_files = {
        p.removeprefix("src/"): data for p, data in source.items() if p.startswith("src/") and p.endswith(".py")
    }
    require(files == wheel_files == source_files, "Packaged Python files differ from checkout")
    for path in ("README.md", "LICENSE", "pyproject.toml"):
        require(source[path] == (ROOT / path).read_bytes(), f"Stale {path} in sdist")
    for raw in (metadata, source["PKG-INFO"]):
        info = BytesParser().parsebytes(raw)
        require(info["Name"] == NAME and info["Version"] == version, "Wrong distribution metadata")
        require(f"mcp-name: {MCP_NAME}".encode() in raw, "Missing PyPI ownership marker")
        require(f"Bug Tracker, {PROJECT}/-/work_items" in info.get_all("Project-URL", []), "Wrong support URL")


def fetch(url: str) -> httpx.Response:
    response = httpx.get(url, timeout=20)
    response.raise_for_status()
    return response


def check_published(version: str) -> None:
    """Compare actual public downloads with PyPI and the artifacts from the tag pipeline."""
    tag = f"v{version}"
    pypi = fetch(f"https://pypi.org/pypi/{NAME}/{version}/json").json()
    release = fetch(f"{API}/releases/{tag}").json()
    require(release["tag_name"] == tag and pypi["info"]["version"] == version, "Published version mismatch")
    links = {a["url"] for a in release["assets"]["links"]}
    require(f"https://pypi.org/project/{NAME}/{version}/" in links, "Release must link to versioned PyPI page")
    hashes = {a["filename"]: a["digests"]["sha256"] for a in pypi["urls"] if not a["yanked"]}
    base = f"reclaim_mcp_server-{version}"
    for filename in (f"{base}-py3-none-any.whl", f"{base}.tar.gz"):
        url = f"{API}/packages/generic/{NAME}/{tag}/{filename}"
        require(url in links, f"Missing release link for {filename}")
        built = (ROOT / "dist" / filename).read_bytes()
        require(hashlib.sha256(built).hexdigest() == hashes[filename], f"PyPI mismatch for {filename}")
        require(fetch(url).content == built, f"GitLab download mismatch for {filename}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--links", action="store_true", help="Check schema and public support links")
    mode.add_argument("--published", action="store_true", help="Verify downloads using the original tag build")
    mode.add_argument("--mcp", action="store_true", help="Read back the latest official registry entry")
    args = parser.parse_args()
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    version = config["project"]["version"]
    require(version == config["tool"]["poetry"]["version"] == __version__, "Python versions disagree")
    tag = os.getenv("CI_COMMIT_TAG")
    require(not tag or tag == f"v{version}", "Tag does not match package version")
    server = json.loads((ROOT / "server.json").read_text())
    require(server["$schema"] == SCHEMA, "Review the pinned schema before upgrading")
    check_manifest(server, version)
    if args.links:
        jsonschema.validate(server, fetch(SCHEMA).json())
        for url in set(config["project"]["urls"].values()) | {
            f"{PROJECT}/-/blob/main/{p}" for p in ("CONTRIBUTING.md", "LICENSE", "SECURITY.md")
        }:
            require(url == PROJECT or url.startswith(PROJECT + "/-/"), "Unexpected project URL")
            fetch(url)
    elif args.published:
        check_published(version)
    elif args.mcp:
        url = f"https://registry.modelcontextprotocol.io/v0.1/servers/{quote(MCP_NAME, safe='')}/versions/latest"
        check_manifest(fetch(url).json()["server"], version)
    else:
        check_local(version)
    print(f"Checked {NAME} {version}")


if __name__ == "__main__":
    main()
