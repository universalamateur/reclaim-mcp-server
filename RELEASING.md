# Release Process

This document describes the release process for reclaim-mcp-server.

## Overview

Releases are published to multiple registries via GitLab CI/CD:

| Registry | URL | Auth Method |
|----------|-----|-------------|
| **PyPI** | https://pypi.org/project/reclaim-mcp-server/ | OIDC Trusted Publishing |
| **TestPyPI** | https://test.pypi.org/project/reclaim-mcp-server/ | OIDC Trusted Publishing |
| **GitLab Package Registry** | Project → Packages | `$CI_JOB_TOKEN` (automatic) |
| **GitLab Container Registry** | Project → Container Registry | `$CI_REGISTRY_*` (automatic) |
| **DockerHub** | https://hub.docker.com/r/universalamateur/reclaim-mcp-server | Access token |
| **GitHub** (mirror) | https://github.com/universalamateur/reclaim-mcp-server | GitLab Push Mirroring |

## Validate without publishing

Merge requests run quality checks and build both distributions. The TestPyPI job is optional, manual and available only for same-project merge requests. Leave it untouched during review. A TestPyPI upload is a publication.

Run these commands from the repository root with Python 3.12 and Poetry 2.x.

```bash
poetry install
poetry run pytest
poetry build --clean
poetry run python scripts/check_release.py
poetry run python scripts/check_release.py --links
```

The default check reads local files. It compares both Python version declarations, the runtime version, the MCP manifest, the ownership marker and the packaged sources. The link check downloads the pinned MCP schema and checks the public project URLs without credentials. A registry outage can fail this check. Retry after checking the relevant service.

## Prepare a new Python release

1. Choose a new version. Update both version fields in `pyproject.toml`, `src/reclaim_mcp/__init__.py`, the assertion in `tests/test_server.py` and both versions in `server.json`. Run `poetry lock` and review the diff.
2. Run `tools/list` against the candidate wheel for each profile. Update `RELEASE_COUNTS` in `tests/test_release.py`, the changelog, README examples, profile counts and tool reference. The tag checks reject differences between the documented release and the source profiles. Move only the features being released out of Unreleased. Confirm the PyPI links use absolute URLs.
3. Review the build on GitLab. Check that the release tag would match the package version and that the version is unused on PyPI. TestPyPI is optional and its version can differ from production.
4. Obtain explicit release approval before creating a tag. **Pushing a release tag starts production publication automatically.** Use a protected `vX.Y.Z` tag at the reviewed commit. Preserve existing tags and distributions.

## Verify the tag pipeline

The build exports `PACKAGE_VERSION` from Poetry. A separate job checks the value GitLab passes to downstream jobs on every merge request. On tags it also checks the tag and all three production package inventories before Python or Docker publication. The pipeline publishes Python distributions and container images. It checks the Python version inside both tagged images, then creates the GitLab release with versioned asset links.

The final job runs the command below with the original build artifacts. A rebuild may have different archive timestamps.

```bash
poetry run python scripts/check_release.py --published
```

It verifies the versioned PyPI link, both GitLab release URLs and the downloaded bytes against the original distributions and PyPI hashes. If this fails, inspect the existing uploads before retrying. Repair broken links in place. Never replace a published package or move a tag.

## Resume a partial upload

Production uploads have no automatic retries. Keep the original pipeline and build artifacts. Check which job failed and whether the registry has finished processing the files. Retry only the failed upload job with the original artifacts. It checks the registry again, skips identical filenames with matching SHA-256 digests and sends only missing files. An unexpected file, hash conflict or failed lookup stops the job. Inspect the cause before retrying. Never rebuild a missing artifact for the same version.

This recovery covers PyPI, GitLab Python packages and GitLab generic downloads. Check Docker tags and any existing GitLab release separately before retrying those jobs. A failed release creation can leave a release record behind.

## Publish the MCP listing separately

The registry entry points at an existing PyPI distribution. It needs no new Python tag. For a metadata-only correction, verify the published files against their original release tag, including the `mcp-name` ownership marker. Keep changes from the development branch out of the published package.

1. Check the [current listing](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.universalamateur%2Freclaim-mcp-server/versions/latest) and retain a copy. Review the target PyPI version and the manifest. Confirm that the API key is required and secret and has no saved value.
2. After separate approval, follow the [official publisher instructions](https://modelcontextprotocol.io/registry/quickstart) for the GitHub namespace in `server.json`. Use the reviewed manifest. No pipeline job publishes this listing.
3. Run `poetry run python scripts/check_release.py --mcp` to read back the latest version, package and environment declarations. A mismatch is expected before an approved update if the live registry is behind.

## CI/CD Variables

### Required Variables (Settings → CI/CD → Variables)

| Variable | Type | Description |
|----------|------|-------------|
| `DOCKERHUB_USERNAME` | Protected | DockerHub account username |
| `DOCKERHUB_TOKEN` | Protected, Masked | DockerHub access token |

### Automatic Variables (No Configuration Needed)

| Variable | Source |
|----------|--------|
| `CI_JOB_TOKEN` | GitLab CI (auto-provided) |
| `CI_REGISTRY_*` | GitLab CI (auto-provided) |
| `PYPI_ID_TOKEN` | OIDC (declared in `.gitlab-ci.yml`) |

## OIDC Trusted Publishing Setup

PyPI and TestPyPI use OIDC Trusted Publishing instead of API tokens.

### One-Time Setup (PyPI)

1. Go to https://pypi.org/manage/account/publishing/
2. Add a new pending publisher:
   - **PyPI Project Name**: `reclaim-mcp-server`
   - **Owner**: `universalamateur1`
   - **Repository**: `reclaim-mcp-server`
   - **Workflow name**: `.gitlab-ci.yml`
   - **Environment**: `release`

### One-Time Setup (TestPyPI)

1. Go to https://test.pypi.org/manage/account/publishing/
2. Add a new pending publisher with same details, except:
   - **Environment**: `release-test`

## GitLab Environments

The pipeline uses GitLab Environments for tracking:

| Environment | URL | Purpose |
|-------------|-----|---------|
| `release-test` | https://test.pypi.org/project/reclaim-mcp-server/ | TestPyPI tracking |
| `release` | https://pypi.org/project/reclaim-mcp-server/ | Production PyPI |
| `docker` | https://hub.docker.com/r/universalamateur/reclaim-mcp-server | DockerHub tracking |

## Troubleshooting

### OIDC Token Exchange Failed

If PyPI/TestPyPI publish fails with "Token exchange failed":

1. Verify OIDC publisher is configured on PyPI/TestPyPI
2. Check environment name matches (`release` or `release-test`)
3. Verify repository path matches exactly

### DockerHub Authentication Failed

1. Verify `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` variables are set
2. Check token hasn't expired (DockerHub → Security → Access Tokens)
3. Ensure variables are marked as "Protected" if publishing from protected branches

### Container Scan Failures

Trivy container scanning is set to `allow_failure: true`. Critical vulnerabilities will be reported but won't block the pipeline. Review and address as needed.

## Security Notes

- **No PyPI tokens stored** - OIDC Trusted Publishing eliminates token management
- **DockerHub token only** - Single secret to manage
- **Production tags** - Only create a release tag after approval
- **Protected variables** - Secrets only available on protected branches/tags
