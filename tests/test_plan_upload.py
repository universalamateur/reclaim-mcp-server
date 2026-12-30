"""Use synthetic distributions and registry responses. No network or uploads."""

import hashlib
from unittest.mock import MagicMock
from urllib.error import HTTPError

import pytest

from scripts import plan_upload as plan

VERSION = "1.2.3"
WHEEL = f"reclaim_mcp_server-{VERSION}-py3-none-any.whl"
SOURCE = f"reclaim_mcp_server-{VERSION}.tar.gz"


@pytest.fixture(autouse=True)
def build(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CI_PROJECT_ID", "123")
    monkeypatch.setenv("CI_COMMIT_TAG", f"v{VERSION}")
    (tmp_path / "dist").mkdir()
    for name in (WHEEL, SOURCE):
        (tmp_path / "dist" / name).write_bytes(name.encode())


@pytest.mark.parametrize("target", ["pypi", "gitlab", "generic"])
@pytest.mark.parametrize("present", [[], [WHEEL], [SOURCE], [WHEEL, SOURCE]])
def test_resume(target, present, monkeypatch):
    def metadata(url):
        hashes = {name: hashlib.sha256(name.encode()).hexdigest() for name in present}
        if target == "pypi":
            assert url == f"https://pypi.org/pypi/{plan.NAME}/{VERSION}/json"
            if not present:
                raise HTTPError(url, 404, "absent", {}, None)
            files = [
                {"filename": name, "digests": {"sha256": digest}, "yanked": False} for name, digest in hashes.items()
            ]
            return {"info": {"version": VERSION}, "urls": files}
        if url.endswith("/123/packages/7/package_files"):
            return [{"file_name": name, "file_sha256": digest} for name, digest in hashes.items()]
        kind, ref = ("generic", f"v{VERSION}") if target == "generic" else ("pypi", VERSION)
        assert url.endswith(f"/123/packages?package_type={kind}&package_name={plan.NAME}&package_version={ref}")
        return [{"name": plan.NAME, "version": ref, "id": 7, "status": "default"}] if present else []

    monkeypatch.setattr(plan, "read_json", metadata)
    expected = [f"dist/{name}" for name in (WHEEL, SOURCE) if name not in present]
    assert plan.missing_files(target, VERSION) == expected


@pytest.mark.parametrize("name", [WHEEL, SOURCE, "unexpected.whl"])
def test_conflict_blocks_whole_upload(name, monkeypatch):
    monkeypatch.setattr(plan, "inventory", lambda *_: [(name, "wrong")])
    with pytest.raises(ValueError, match="conflicting"):
        plan.missing_files("pypi", VERSION)


def test_failed_lookup_is_not_absence(monkeypatch):
    def unavailable(url):
        raise HTTPError(url, 503, "unavailable", {}, None)

    monkeypatch.setattr(plan, "read_json", unavailable)
    with pytest.raises(HTTPError):
        plan.missing_files("pypi", VERSION)


def test_tag_mismatch_fails_before_lookup(monkeypatch):
    monkeypatch.setenv("CI_COMMIT_TAG", "v0.0.0")
    with pytest.raises(ValueError, match="matching release tag"):
        plan.missing_files("pypi", VERSION)


@pytest.mark.parametrize("header", [{"X-Next-Page": "2"}, {"Link": '<page2>; rel="next"'}])
def test_truncated_inventory_is_unsafe(header, monkeypatch):
    response = MagicMock()
    response.__enter__.return_value.headers = header
    monkeypatch.setattr(plan, "urlopen", response)
    with pytest.raises(ValueError, match="Incomplete"):
        plan.read_json("https://example.invalid/packages")


def test_yanked_file_is_not_reusable(monkeypatch):
    data = {"info": {"version": VERSION}, "urls": [{"yanked": True}]}
    monkeypatch.setattr(plan, "read_json", lambda _: data)
    with pytest.raises(ValueError, match="yanked"):
        plan.missing_files("pypi", VERSION)


def test_gitlab_processing_is_not_absence(monkeypatch):
    package = {"name": plan.NAME, "version": VERSION, "status": "processing"}
    monkeypatch.setattr(plan, "read_json", lambda _: [package])
    with pytest.raises(ValueError, match="not ready"):
        plan.missing_files("gitlab", VERSION)
