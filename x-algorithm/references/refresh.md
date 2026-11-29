# Refreshing the evidence

`xai-org/x-algorithm` changes almost daily. Before quoting a specific weight,
filter or threshold as current, check it against the latest commit.

## Quick check

```bash
python3 <skill-dir>/scripts/check_freshness.py          # report
python3 <skill-dir>/scripts/check_freshness.py --json   # for automation
```

It reads X's HEAD with `git ls-remote` and the weights file from
raw.githubusercontent.com, so it works without a GitHub token. Listing changed
files uses the GitHub API and picks up `GITHUB_TOKEN`, `GH_TOKEN` or
`gh auth token` when available. Without one it may be rate-limited; it then
exits 3: the weights it prints are current, the rest is unverified.

The repository's weekly workflow (`.github/workflows/freshness.yml`) runs the
same check and opens or updates an issue titled "x-algorithm skill: upstream
ranking code changed" when it exits 2. That issue is the cue to refresh.

## Files to re-read

A change to any of these makes the checker exit 2:

| Claim | Path |
|---|---|
| Action weights | `home-mixer/params/param.rs` |
| Post age cutoff | `home-mixer/params/config.rs` |
| Score fusion | `xai-value-model/scoring.rs`, `xai-value-model/weights.rs` |
| Mutual-follow boost | `xai-value-model/inputs.rs` |
| Out-of-network and author-diversity factors | `vm-ranker/params.rs` |
| How the weights and factors are applied | `vm-ranker/scoring/value_model.rs` |
| Which filters and scorers run, in what order | `home-mixer/candidate_pipeline/phoenix_candidate_pipeline.rs` |
| Content features the model sees | `home-mixer/models/content_features.rs` |
| Where candidates come from | `home-mixer/sources/` |
| Filters (age, out-of-network replies, self-reply chains) | `home-mixer/filters/` |
| New-author trial | `home-mixer/scorers/author_cold_start.rs` |
| Labels, interstitials and drops | `visibility-filtering/` |

These are reported but do not change the exit status, because the skill quotes
no number from them: `README.md`, `docs/`, `thunder/`, `simclusters/`,
`grox/`, `agatha/`, `bdsm/`, `user-cred-v2/`.

## Updating this skill

When a number changes, update `references/ranking-evidence.md` and any
consequence in `SKILL.md`, then change the snapshot SHA and date in
`SKILL.md`, `references/ranking-evidence.md` and `SNAPSHOT_SHA` /
`SNAPSHOT_DATE` in `scripts/check_freshness.py`, and close the tracking issue. Keep
the split between code, statements by X, and folklore. Do not add claims from
blogs or growth guides unless you can point to the file that supports them.
