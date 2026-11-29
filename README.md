# Agent skills

Agent Skills I've written and use in production with Claude Code and OpenAI Codex. They use the open `SKILL.md` format, so the same folder works in both.

## x-algorithm

Write and review X posts using what X's open-source For You ranker actually rewards and penalises, instead of growth-hacker folklore.

- Every claim cites the file in [`xai-org/x-algorithm`](https://github.com/xai-org/x-algorithm) that supports it ([references/ranking-evidence.md](x-algorithm/references/ranking-evidence.md)). The evidence is kept in three groups: what's in the code, what X has said, and folklore.
- A freshness checker ([scripts/check_freshness.py](x-algorithm/scripts/check_freshness.py)) compares the snapshot with X's latest commit and prints any ranking weight that has changed. X changes this code almost daily, so the skill tells the agent to run the check first.
- It gives a ten-step writing procedure, a pre-publish check, and corrections for common myths (Premium reach multipliers, "link in the first reply", hashtags, 2023-era reply weights, threads being boosted).

Install: copy or symlink `x-algorithm/` into your agent's skills directory: `~/.claude/skills/` for Claude Code, `~/.codex/skills/` for Codex. The agent loads it when you ask it to write or review an X post. `agents/openai.yaml` gives Codex its display name and default prompt.

```bash
python3 x-algorithm/scripts/check_freshness.py   # exit 0 current, 2 stale, 3 unverified, 1 offline
python3 -m unittest discover x-algorithm/scripts # tests
```

A weekly GitHub workflow runs the checker and opens an issue when X's ranking code changes something the skill depends on.

Snapshot: `xai-org/x-algorithm` at `52d4598` (25 Nov 2026).
