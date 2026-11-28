# Install

Checked on 2026-11-28 against: Claude's skills how-to (claude.com/docs/skills/how-to), OpenAI's Codex skills
page (developers.openai.com/codex/skills) and the Agent Skills specification. Nothing below has been run on a
real host by Claude web; Codex confirms in Part B.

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
   so there the skill runs in **advisory mode** (it explains and gives you the exact commands). Real changes
   need Claude Code, Codex or another local agent.

## Codex

Codex scans `.agents/skills` from the working directory up to the repo root, and `$HOME/.agents/skills` for the user.

```bash
mkdir -p ~/.agents/skills
cp -R skill/flagsmith-operator ~/.agents/skills/flagsmith-operator
```

(or `<repo>/.agents/skills/flagsmith-operator` for one repository). Restart Codex, then mention Flagsmith in a
prompt. Some older third-party guides say `.codex/skills`; the official page lists `.agents/skills`.

## Other Agent Skills hosts

Copy the folder to the host's skills location (see agentskills.io). The skill degrades to advisory mode if the
host cannot run Python or reach the CLI.

## Runtime data

Snapshots and the audit log go to `.flagsmith-operator/` in your working folder (override with
`FLAGSMITH_OPERATOR_HOME`), never inside the skill folder, so read-only skill mounts work.
