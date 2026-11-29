#!/usr/bin/env python3
"""Check this skill's evidence against the latest xai-org/x-algorithm.

Compares the snapshot commit the skill was written from with the repository's
current HEAD. Reports the files this skill relies on that have changed since,
and every action weight in home-mixer/params/param.rs whose value differs, read
from the live source. Run it before quoting a specific number as current.

Usage:
  check_freshness.py           human-readable report
  check_freshness.py --json    machine-readable report

Exit status: 0 up to date, or only background files changed; 2 a source behind
the skill's claims or an action weight changed; 3 upstream moved but the changed
files could not be listed (no token, rate-limited, or too many) or the weights
could not be compared, and nothing relevant was confirmed; 1 error.
Reads HEAD with `git ls-remote` and file contents from raw.githubusercontent.com,
neither of which counts against GitHub's API rate limit. The list of changed
files needs the API: it uses GITHUB_TOKEN, GH_TOKEN or `gh auth token` when
available, and the weight comparison still works if the API is unavailable.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

REPO = "xai-org/x-algorithm"
SNAPSHOT_SHA = "52d45989090e63992ba04e4f6cfccd73bf8cc05c"
SNAPSHOT_DATE = "2026-11-25"
WEIGHTS_FILE = "home-mixer/params/param.rs"
# Sources behind the skill's claims (see references/refresh.md). A change here
# means the skill may be wrong, so it exits 2.
CORE = (
    "home-mixer/params/",
    "home-mixer/filters/",
    "home-mixer/models/content_features.rs",
    "home-mixer/scorers/author_cold_start.rs",
    "home-mixer/sources/",
    "home-mixer/candidate_pipeline/phoenix_candidate_pipeline.rs",
    "xai-value-model/",
    "vm-ranker/params.rs",
    "vm-ranker/scoring/value_model.rs",
    "visibility-filtering/",
)
# Background the skill mentions but quotes no number from. Reported, exit 0.
CONTEXT = (
    "README.md",
    "docs/",
    "thunder/",
    "simclusters/",
    "grox/",
    "agatha/",
    "bdsm/",
    "user-cred-v2/",
)
# GitHub's compare endpoint pages its file list and stops at 3,000 files.
COMPARE_PAGE = 100
COMPARE_MAX_FILES = 3000
PARAM_RE = re.compile(r'param!\(\s*(\w+)\s*,\s*f64\s*,\s*"[^"]*"\s*,\s*(-?[0-9][0-9_.eE+-]*)\s*,?\s*\)')


def _token():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token and shutil.which("gh"):
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
        token = out.stdout.strip() if out.returncode == 0 else None
    return token


def _fetch(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "x-algorithm-skill", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def api(path):
    headers = {"Accept": "application/vnd.github+json"}
    token = _token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return json.loads(_fetch(f"https://api.github.com/repos/{REPO}/{path}", headers))


def head_sha():
    if shutil.which("git"):
        out = subprocess.run(["git", "ls-remote", f"https://github.com/{REPO}", "HEAD"],
                             capture_output=True, text=True, timeout=60)
        if out.returncode == 0 and out.stdout.split():
            return out.stdout.split()[0]
    return api("commits/HEAD")["sha"]


def compare_files(base, head):
    """Return (commits ahead, every changed path). Raises ValueError if the list is capped."""
    files, page, ahead = [], 1, None
    while True:
        data = api(f"compare/{base}...{head}?per_page={COMPARE_PAGE}&page={page}")
        ahead = data.get("ahead_by") if ahead is None else ahead
        batch = [f["filename"] for f in data.get("files", [])]
        files += batch
        if len(files) >= COMPARE_MAX_FILES:
            raise ValueError(f"more than {COMPARE_MAX_FILES} files changed; GitHub truncates the list")
        if len(batch) < COMPARE_PAGE:
            return ahead, files
        page += 1


def weights_at(ref):
    source = _fetch(f"https://raw.githubusercontent.com/{REPO}/{ref}/{WEIGHTS_FILE}")
    weights = {name: float(value.replace("_", "")) for name, value in PARAM_RE.findall(source)
               if "Weight" in name}
    if not weights:
        raise ValueError(f"no action weights parsed from {WEIGHTS_FILE} at {ref[:7]}")
    return weights


def weight_changes(old_ref, new_ref):
    old, new = weights_at(old_ref), weights_at(new_ref)
    return [{"name": n, "snapshot": old.get(n), "current": new.get(n)}
            for n in sorted(set(old) | set(new)) if old.get(n) != new.get(n)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true", help="print a JSON report")
    args = ap.parse_args(argv)

    try:
        head = head_sha()
    except (OSError, subprocess.SubprocessError, urllib.error.URLError, KeyError, ValueError) as err:
        print(f"check_freshness: could not reach GitHub ({err}); treat the skill's numbers as of "
              f"{SNAPSHOT_DATE}", file=sys.stderr)
        return 1
    report = {"snapshot": SNAPSHOT_SHA, "snapshot_date": SNAPSHOT_DATE, "head": head,
              "commits_behind": None, "changed_files": None, "background_files": None,
              "weight_changes": []}
    if head != SNAPSHOT_SHA:
        try:
            report["commits_behind"], files = compare_files(SNAPSHOT_SHA, head)
            report["changed_files"] = sorted(f for f in files if f.startswith(CORE))
            report["background_files"] = sorted(f for f in files if f.startswith(CONTEXT))
        except (urllib.error.URLError, KeyError, ValueError) as err:
            report["api_error"] = str(err)
        try:
            report["weight_changes"] = weight_changes(SNAPSHOT_SHA, head)
        except (urllib.error.URLError, ValueError) as err:
            report["weights_error"] = str(err)

    relevant = bool(report["changed_files"] or report["weight_changes"])
    unknown = not relevant and head != SNAPSHOT_SHA and (
        report["changed_files"] is None or "weights_error" in report)
    report["files_unknown"] = unknown
    report["compare_url"] = f"https://github.com/{REPO}/compare/{SNAPSHOT_SHA[:7]}...{report['head'][:7]}"
    status = 2 if relevant else 3 if unknown else 0
    if args.json:
        print(json.dumps(report, indent=2))
        return status

    if head == SNAPSHOT_SHA:
        print(f"Up to date: the skill matches {REPO} HEAD ({SNAPSHOT_SHA[:7]}, {SNAPSHOT_DATE}).")
        return 0
    behind = report["commits_behind"]
    print(f"{REPO} HEAD is {head[:7]}; the skill's snapshot is {SNAPSHOT_SHA[:7]} ({SNAPSHOT_DATE})"
          + (f", {behind} commit(s) behind." if behind is not None else "."))
    if report["changed_files"] is None:
        print(f"Could not list changed files (GitHub API: {report.get('api_error')}); review the compare link.")
    elif report["changed_files"]:
        print("Changed sources behind the skill's claims (references/refresh.md maps each to a claim):")
        for name in report["changed_files"]:
            print(f"  - {name}")
    if report["background_files"]:
        print("Background files also changed (no number in the skill depends on them):")
        for name in report["background_files"]:
            print(f"  - {name}")
    if report["weight_changes"]:
        print("Action weights that differ in the live source (use these, not the skill's table):")
        for w in report["weight_changes"]:
            print(f"  - {w['name']}: {w['snapshot']} -> {w['current']}")
    elif "weights_error" in report:
        print(f"Could not compare weights ({report['weights_error']}).")
    else:
        print("No action weight has changed.")
    if unknown and "weights_error" in report:
        print(f"Weights could not be checked; treat all numbers as of {SNAPSHOT_DATE}.")
        return 3
    if unknown:
        print("Weights are current as printed; other claims are unverified since the snapshot.")
        return 3
    if not relevant:
        print("No source behind the skill's claims changed; its evidence still holds.")
        return 0
    print(f"Review: {report['compare_url']}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
