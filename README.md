# Reclaim MCP Server

<!-- mcp-name: io.github.universalamateur/reclaim-mcp-server -->

Ask your assistant what comes after your next focus block, find a slot for a meeting or put a task back on your calendar. This unofficial [Model Context Protocol](https://modelcontextprotocol.io) server connects a local MCP client to [Reclaim.ai](https://reclaim.ai).

[Install from PyPI](https://pypi.org/project/reclaim-mcp-server/) · [Tool reference](https://gitlab.com/universalamateur1/reclaim-mcp-server/-/blob/main/docs/TOOLS.md) · [GitLab source](https://gitlab.com/universalamateur1/reclaim-mcp-server) · [GitHub mirror](https://github.com/universalamateur/reclaim-mcp-server)

## What can the assistant change?

The server registers tools when it starts. Set `RECLAIM_TOOL_PROFILE` to choose which tools your client sees. Even `minimal` can delete tasks. Use client approvals for writes and check which calendar details your client sends to its model provider.

| Profile | PyPI 0.11.0 | Development | Example |
|---------|------------:|------------:|---------|
| `minimal` | 22 | 22 | Check the next event or create a task |
| `standard` | 39 | 41 | Read working hours or snooze a task |
| `full` | 49 | 51 | Find meeting times or move an event |

The default is `full`. The two extra development tools, `pin_task` and `unpin_task`, manage the Up Next queue. They are **unreleased**. [Changelog](https://gitlab.com/universalamateur1/reclaim-mcp-server/-/blob/main/CHANGELOG.md)

## Try it locally

Use Python 3.12 or later and [uv](https://docs.astral.sh/uv/). This check runs without a Reclaim key or calendar access.

```bash
uv run --no-project --python 3.12 --with reclaim-mcp-server==0.11.0 python -c "from reclaim_mcp.server import health_check; print(health_check())"
```

Expect `OK (v0.11.0)`. For a synthetic calendar example from a source checkout, run `poetry install` and then `poetry run pytest -q tests/test_moments.py`. The tests simulate a focus block followed by a team standup and check the two requests against a mock client.

## Connect a calendar

```text
MCP client  ── stdio ──>  FastMCP server  ── HTTPS ──>  Reclaim API
                          selected tools
                          Pydantic input models
```

Get a [Reclaim API key](https://app.reclaim.ai/settings/developer). Configure the client to supply `RECLAIM_API_KEY` to the server through its secret store or process environment. Keep the key out of shared configuration and logs.

For a client that supports `mcpServers`, start with the following configuration. Make sure the client can find `uvx` and passes the key to its subprocess.

```json
{
  "mcpServers": {
    "reclaim": {
      "command": "uvx",
      "args": ["reclaim-mcp-server==0.11.0"],
      "env": { "RECLAIM_TOOL_PROFILE": "minimal" }
    }
  }
}
```

Restart the client and call `health_check` first. Use `verify_connection` to check the account with Reclaim. Its response includes personal account details. To test a read, ask “What’s next on my calendar?”

### Other ways to run the server

- **pip**. Install with `python -m pip install reclaim-mcp-server` and set the client command to `reclaim-mcp-server` with no arguments.
- **Docker**. With the key already in the environment, run `docker run --rm -i -e RECLAIM_API_KEY -e RECLAIM_TOOL_PROFILE=minimal universalamateur/reclaim-mcp-server:v0.11.0`.
- **Source**. Run `poetry install` in the checkout, then `poetry run reclaim-mcp-server`. See [Contributing](https://gitlab.com/universalamateur1/reclaim-mcp-server/-/blob/main/CONTRIBUTING.md) for development and tests.

## Support

If a tool is missing, check the installed version and profile, then restart the client. For a 429 response, wait for the reported retry interval.

[Browse GitLab work items](https://gitlab.com/universalamateur1/reclaim-mcp-server/-/work_items) or [sign in to report a bug](https://gitlab.com/universalamateur1/reclaim-mcp-server/-/issues/new?issuable_template=Bug). Replace calendar data with synthetic examples. Send sensitive reports through the [private security contact](https://gitlab.com/universalamateur1/reclaim-mcp-server/-/blob/main/SECURITY.md).

[MIT license](https://gitlab.com/universalamateur1/reclaim-mcp-server/-/blob/main/LICENSE) · [Falko Sieverding](https://gitlab.com/UniversalAmateur) · [Glama](https://glama.ai/mcp/servers/universalamateur/reclaim-mcp-server)

This project is independent of Reclaim.ai.
