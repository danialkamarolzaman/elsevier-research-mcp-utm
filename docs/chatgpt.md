# ChatGPT and Codex

The server runs **on your own computer**, with your own API key and your own library limits. Pick the row that fits:

| You use | Way |
|---|---|
| ChatGPT desktop app, Codex CLI or the IDE extension | [A. Local server](#a-chatgpt-desktop-and-codex-local): easiest, start here |
| ChatGPT in the browser | [B. Secure MCP Tunnel](#b-chatgpt-in-the-browser-tunnel) |

The steps follow the OpenAI docs as of November 2026 and have **not yet been tried in ChatGPT or Codex**. Please open an issue if one differs.

## First: save your key

Install [uv](https://docs.astral.sh/uv/) ([setup](setup.md)), then run this in your own terminal. ChatGPT does not show the Claude plugin's key prompt, so the key goes in the config file. Never paste it into a chat.

```
uvx --from git+https://github.com/danialkamarolzaman/elsevier-research-mcp-utm elsevier-research-mcp-utm setup
```

## A. ChatGPT desktop and Codex (local)

The three apps share `~/.codex/config.toml` (Windows: `%USERPROFILE%\.codex\config.toml`). Add:

```toml
[mcp_servers.elsevier]
command = "uvx"
args = ["--from", "git+https://github.com/danialkamarolzaman/elsevier-research-mcp-utm", "elsevier-research-mcp-utm"]
startup_timeout_sec = 120
tool_timeout_sec = 300
```

The long timeouts matter: the first start builds the server, and downloads wait between papers. If `uvx` is not found, use its full path as `command`. If your key is in the `ELSEVIER_API_KEY` environment variable instead of the config file, add `env_vars = ["ELSEVIER_API_KEY"]`, because apps do not pass every variable on.

Or add the same command in the app: *Settings > MCP servers > Add server > STDIO*. Restart the app and ask: *"check my Elsevier access"*.

### As a plugin with the skills (experimental)

The repository also has OpenAI plugin files (`plugin.json`, `mcp.json`), which add the skills. Use this **or** the config above, not both:

```
codex plugin marketplace add danialkamarolzaman/elsevier-research-mcp-utm
```

Then install it from the Plugins directory in the desktop app and restart.

## B. ChatGPT in the browser (tunnel)

ChatGPT on the web cannot start a program on your computer. OpenAI's [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) connects it without a public server.

You need an OpenAI Platform organization where you can create and use tunnels, a runtime API key, and a ChatGPT account or workspace that allows custom MCP servers.

1. Create a tunnel and get `tunnel-client` from [Platform tunnel settings](https://platform.openai.com/settings/organization/tunnels).
2. In your own terminal, set `CONTROL_PLANE_API_KEY` to the runtime key (the tunnel key, not your Elsevier key), then:

   ```
   tunnel-client init --sample sample_mcp_stdio_local --profile elsevier --tunnel-id <tunnel_id> --mcp-command "uvx --from git+https://github.com/danialkamarolzaman/elsevier-research-mcp-utm elsevier-research-mcp-utm"
   tunnel-client doctor --profile elsevier --explain
   tunnel-client run --profile elsevier
   ```

3. Leave it running. At <https://chatgpt.com/plugins>: **+** > **Add custom MCP server** > name it > Connection **Tunnel** > choose your tunnel > **No authentication** > **Create as a plugin**.
4. Install the plugin, start a new chat, type **@** and pick it.

**Keep it private.** Use only your own tunnel. Do not put this server behind a public URL (ngrok, a cloud host) or share the tunnel: it has no login, so anyone who reaches it would use your Elsevier key and your download limits, and some tools read and write files on your computer.

A tunnel request ends after 120 seconds, so use `download_pdf` one paper at a time instead of `download_batch`.

## What is different from Claude

| | Claude Code | ChatGPT / Codex |
|---|---|---|
| Tools and library limits | yes | same; the limits are shared on one computer |
| API key | plugin prompt, config file or environment | config file (`setup`) |
| Skills | yes | plugin only; otherwise paste the [research prompt](../README.md#research-prompt-grounded-drafts-from-real-papers) |
| `claim-verifier` agent | yes | not bundled; the prompt falls back to a separate checking pass |
| Closed papers | Claude in Chrome | open the EZproxy link [by hand](manual-full-text.md), one at a time, then `browser_fetch_done` |

## `search` and `fetch`

ChatGPT deep research looks for two read-only tools with these names. `search` returns DOI, title and link; `fetch` returns the abstract and metadata of one DOI. They never fetch full text and never count toward the limits. Tools that download, write files or use up limits are not marked read-only, so ChatGPT can ask you first.
