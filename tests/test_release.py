"""Offline regression checks for the release contract."""

import hashlib
import json
import os
import re
import subprocess
from string import Template
from unittest.mock import Mock

import pytest
import yaml

from reclaim_mcp import __version__
from reclaim_mcp.profiles import FULL_TOOLS, PROFILES
from reclaim_mcp.server import mcp
from scripts import check_release as checks


def test_manifest() -> None:
    server = json.loads((checks.ROOT / "server.json").read_text())
    checks.check_manifest(server, __version__)
    package = server["packages"][0]
    package["version"] = "0.0.0"
    with pytest.raises(ValueError, match="Package version"):
        checks.check_manifest(server, __version__)
    package["version"] = __version__
    key = next(v for v in package["environmentVariables"] if v["name"] == "RECLAIM_API_KEY")
    package["environmentVariables"].remove(key)
    with pytest.raises(ValueError, match="declaration"):
        checks.check_manifest(server, __version__)
    package["environmentVariables"].append(key)
    del key["isSecret"]
    with pytest.raises(ValueError, match="secret"):
        checks.check_manifest(server, __version__)


# Verified against tools/list on the released wheel. Update from the candidate wheel before tagging.
RELEASE_COUNTS = {"minimal": 22, "standard": 39, "full": 49}


def check_release_docs(readme, reference, tag):
    """Distinguish installed tools from unreleased registrations."""
    version = __version__
    counts = RELEASE_COUNTS
    assert f"| Profile | PyPI {version} | Development |" in readme
    assert f"--with reclaim-mcp-server=={version} python" in readme
    assert f'"args": ["reclaim-mcp-server=={version}"]' in readme
    assert f"OK (v{version})" in readme
    assert f"universalamateur/reclaim-mcp-server:v{version}`" in readme
    assert f"[{version} package](https://pypi.org/project/{checks.NAME}/{version}/)" in reference
    assert f"{counts['minimal']} minimal, {counts['standard']} standard and {counts['full']} full tools" in reference
    for profile, tools in PROFILES.items():
        assert f"| `{profile}` | {counts[profile]} | {len(tools)} |" in readme
    if tag:
        assert counts == {name: len(tools) for name, tools in PROFILES.items()}, "Unreleased tool counts on tag"
        assert "unreleased" not in (readme + reference).lower()


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (f"| `full` | {RELEASE_COUNTS['full']} |", "| `full` | 999 |"),
        (f"--with reclaim-mcp-server=={__version__}", "--with reclaim-mcp-server==0.0.0"),
        (f'"reclaim-mcp-server=={__version__}"', '"reclaim-mcp-server==0.0.0"'),
        (f"server:v{__version__}", "server:v0.0.0"),
        (f"OK (v{__version__})", "OK (v0.0.0)"),
        (f"PyPI {__version__}", "PyPI 0.0.0"),
    ],
)
def test_stale_release_docs(old, new):
    readme = (checks.ROOT / "README.md").read_text()
    reference = (checks.ROOT / "docs/TOOLS.md").read_text()
    with pytest.raises(AssertionError):
        check_release_docs(readme.replace(old, new), reference, None)


@pytest.mark.asyncio
async def test_documented_tools() -> None:
    reference = (checks.ROOT / "docs/TOOLS.md").read_text()
    readme = (checks.ROOT / "README.md").read_text()
    rows = re.findall(r"^\| `(\w+)` \| (minimal|standard|full) \|", reference, re.M)
    assert len(rows) == len(FULL_TOOLS)
    assert {name for name, _ in rows} == FULL_TOOLS
    for name, profile in rows:
        assert profile == next(p for p, tools in PROFILES.items() if name in tools), name
    for profile, tools in PROFILES.items():
        assert f"| `{profile}` | {len(tools)} |" in reference
    check_release_docs(readme, reference, os.getenv("CI_COMMIT_TAG"))
    assert set(await mcp.get_tools()) == PROFILES[os.getenv("RECLAIM_TOOL_PROFILE", "full").lower()]


def test_documentation_links() -> None:
    readme = (checks.ROOT / "README.md").read_text()
    assert f"<!-- mcp-name: {checks.MCP_NAME} -->" in readme
    assert f"({checks.PROJECT}/-/work_items)" in readme
    for url in re.findall(r"\]\(([^)]+)\)", readme):
        assert url.startswith("https://"), f"Relative link breaks on PyPI: {url}"
        prefix = f"{checks.PROJECT}/-/blob/main/"
        if url.startswith(prefix):
            assert (checks.ROOT / url.removeprefix(prefix)).is_file(), url


def test_release_jobs() -> None:
    pipeline = yaml.safe_load((checks.ROOT / ".gitlab-ci.yml").read_text())
    assert pipeline["workflow"]["rules"] == [
        {"if": '$CI_PIPELINE_SOURCE == "merge_request_event"'},
        {"if": '$CI_COMMIT_REF_PROTECTED == "true"'},
    ]
    (rule,) = pipeline["publish-testpypi"]["rules"]
    assert rule["when"] == "manual"
    assert "CI_MERGE_REQUEST_SOURCE_PROJECT_ID == $CI_MERGE_REQUEST_PROJECT_ID" in rule["if"]
    for job in ("build-docker", "publish-gitlab-package", "publish-pypi", "publish-dockerhub", "create-release"):
        assert pipeline[job]["rules"] == [{"if": "$CI_COMMIT_TAG"}]
    assert pipeline["build-package"]["artifacts"]["reports"]["dotenv"] == "version.env"
    assert "PACKAGE_VERSION" not in pipeline["create-release"].get("variables", {})
    assert pipeline["release-preflight"]["needs"] == ["build-package", "quality"]
    for job in ("build-docker", "publish-gitlab-package", "publish-pypi", "publish-dockerhub", "publish-testpypi"):
        assert "release-preflight" in pipeline[job]["needs"]
        assert pipeline[job]["retry"] == 0
    for job, target in (("publish-gitlab-package", "gitlab"), ("publish-pypi", "pypi"), ("create-release", "generic")):
        commands = "\n".join(pipeline[job].get("before_script", []) + pipeline[job]["script"])
        assert f"scripts/plan_upload.py {target}" in commands
        assert "$files" in commands and "dist/*" not in commands
        assert pipeline[job]["retry"] == 0


def test_version_handoff(tmp_path):
    """Run the actual export and downstream guard with no registry or credentials."""
    pipeline = yaml.safe_load((checks.ROOT / ".gitlab-ci.yml").read_text())
    (tmp_path / "pyproject.toml").write_bytes((checks.ROOT / "pyproject.toml").read_bytes())
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path)}
    export = pipeline["build-package"]["script"][-3:]
    subprocess.run(["sh", "-ec", "\n".join(export)], cwd=tmp_path, env=env, check=True)
    receipt = (tmp_path / "version.env").read_text()
    assert receipt == f"PACKAGE_VERSION={__version__}\n"
    guard = "\n".join(pipeline["release-preflight"]["script"])
    for value in (None, "", "0.0.0", __version__):
        variables = env if value is None else dict(env, PACKAGE_VERSION=value)
        result = subprocess.run(["sh", "-ec", guard], cwd=tmp_path, env=variables)
        assert (result.returncode == 0) == (value == __version__)


def test_published_downloads(tmp_path, monkeypatch) -> None:
    """A missing version in a GitLab URL must fail even when the real file exists."""
    version = __version__
    (tmp_path / "dist").mkdir()
    pypi = f"https://pypi.org/project/{checks.NAME}/{version}/"
    release = yaml.safe_load((checks.ROOT / ".gitlab-ci.yml").read_text())["create-release"]["release"]
    substitutions = dict(
        CI_API_V4_URL="https://gitlab.com/api/v4",
        CI_PROJECT_ID="77422896",
        CI_COMMIT_TAG=f"v{version}",
        PACKAGE_VERSION=version,
    )
    links = [
        {"url": Template(a["url"]).substitute(substitutions)}
        for a in release["assets"]["links"]
        if a["name"] in ("Python Wheel (.whl)", "Source Distribution (.tar.gz)", "PyPI")
    ]
    assert {"url": pypi} in links
    monkeypatch.setattr(checks, "ROOT", tmp_path)
    files = []
    responses = {
        f"https://pypi.org/pypi/{checks.NAME}/{version}/json": Mock(
            json=lambda: {"info": {"version": version}, "urls": files}
        ),
        f"{checks.API}/releases/v{version}": Mock(json=lambda: {"tag_name": f"v{version}", "assets": {"links": links}}),
    }
    for suffix in ("-py3-none-any.whl", ".tar.gz"):
        filename = f"reclaim_mcp_server-{version}{suffix}"
        payload = filename.encode()
        (tmp_path / "dist" / filename).write_bytes(payload)
        files.append(
            {"filename": filename, "digests": {"sha256": hashlib.sha256(payload).hexdigest()}, "yanked": False}
        )
        url = f"{checks.API}/packages/generic/{checks.NAME}/v{version}/{filename}"
        assert {"url": url} in links
        responses[url] = Mock(content=payload)
    monkeypatch.setattr(checks, "fetch", responses.__getitem__)
    checks.check_published(version)
    responses[url].content = b"wrong bytes"
    with pytest.raises(ValueError, match="GitLab download mismatch"):
        checks.check_published(version)
    links[:] = [{"url": a["url"].replace(f"server-{version}", "server-")} for a in links]
    with pytest.raises(ValueError, match="Missing release link"):
        checks.check_published(version)
