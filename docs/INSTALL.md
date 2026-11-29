# Install

Installation guidance checked on 2026-11-28 against official skills documentation and the Agent Skills specification. The host-specific steps below are documented but have not been exercised on a real host.

You need Python 3.10+, and for real changes the Flagsmith CLI v2 (`brew install Flagsmith/tap/flagsmith`, or
`curl -fsSL https://get.flagsmith.com | sh`, or `npm install -g @flagsmith/cli`; see the CLI docs for Windows
and Docker). Then `flagsmith login` (or `flagsmith init` in your project folder). Never paste tokens into a chat.

## Claude Code (folder copy)

```bash
mkdir -p ~/.claude/skills
cp -R skill/flagsmith-operator ~/.claude/skills/flagsmith-operator
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse skill\flagsmith-operator "$HOME\.claude\skills\flagsmith-operator"
```

For one repository only, copy to `.claude/skills/flagsmith-operator/` inside it. Start `claude` and ask
"what skills are available?" to confirm. `SKILL.md` must sit at `~/.claude/skills/flagsmith-operator/SKILL.md`.

## Claude.ai (ZIP upload)

1. `python package_skill.py` creates `dist/flagsmith-operator.zip` (the `flagsmith-operator/` folder is at the ZIP root).
2. In Claude.ai or the desktop app: **Customize > Skills**, upload the ZIP, turn the skill on.
3. Needs code execution enabled. **Limit:** the chat code sandbox normally has no network and no Flagsmith CLI,
   so there the skill runs in **advisory mode** (it explains and gives you the exact commands). Real changes require a local agent with access to the CLI and network.

## Hosts that load skills from `.agents/skills`

Place the skill in the user folder or in the repository folder:

```bash
mkdir -p ~/.agents/skills
cp -R skill/flagsmith-operator ~/.agents/skills/flagsmith-operator
```

For one repository only, use `<repo>/.agents/skills/flagsmith-operator`. Restart the host and ask it to list or use available skills. The current documented location is `.agents/skills`.

## Other Agent Skills hosts

Copy the folder to the host's skills location (see agentskills.io). The skill degrades to advisory mode if the
host cannot run Python or reach the CLI.

## Runtime data

Snapshots and the audit log go to `.flagsmith-operator/` in your working folder (override with
`FLAGSMITH_OPERATOR_HOME`), never inside the skill folder, so read-only skill mounts work.
