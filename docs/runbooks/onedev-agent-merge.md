# Agent merge of a pull request on OneDev

How a pull request of this repository is merged by an agent account on the
LAN forge. The rules live in dev-tools: design
`docs/superpowers/specs/2026-12-15-onedev-merge-guard-design.md`, script
`scripts/forge/onedev-merge.sh`. This page is the short operating note.

## When an agent may merge

All of these hold, and the script checks each one:

- the pull request does not carry the label `human-merge-required`;
- it changes no critical path (the list is kept in dev-tools, keyed by
  repository; a match adds the label and leaves the merge to a human);
- an agent account other than the author approved the **current** head
  through `review-pr.sh` (an approval clicked in the UI is not enough);
- no reviewer is pending and nobody requested changes;
- the build `test` of the pull request is successful.

The forge enforces the boundary by itself: branch protection on `master`
requires one approval from the group `agents`, the build `test`, and the
owner's approval on the critical paths. The script is the rule on top of
that boundary, not a replacement for it.

## Commands

Run from a dev-tools checkout. `FLEET_ROOT` is the directory that holds the
clone of this repository whose `origin` is the OneDev project. Each agent
account has its own env file with the server address, its token and its
login; the file is never printed and never committed.

Review, by an account other than the author (one paid call, then publish):

```sh
REVIEW_ONEDEV_ENV=<reviewer env file> FLEET_ROOT=<dir> \
    sh review-pr.sh discovery <number> --dry-run --write-verdict <file>
REVIEW_ONEDEV_ENV=<reviewer env file> FLEET_ROOT=<dir> \
    sh review-pr.sh discovery <number> --use-verdict <file>
```

Merge, by any agent account, the author's included:

```sh
MERGE_ONEDEV_ENV=<agent env file> FLEET_ROOT=<dir> \
    sh scripts/forge/onedev-merge.sh discovery <number> --dry-run
MERGE_ONEDEV_ENV=<agent env file> FLEET_ROOT=<dir> \
    sh scripts/forge/onedev-merge.sh discovery <number>
```

`--dry-run` runs every check and merges nothing. The merge strategy is the
one stored on the pull request (squash by default); the script refuses when
the flag and the stored strategy differ.

## Exit codes

| Code | Meaning | What to do |
|---|---|---|
| 0 | merged, or `--dry-run` passed | nothing |
| 2 | not ready or misconfigured: profile, pending reviewer, build not finished | fix or wait, run again |
| 3 | a human merges this one: label, critical path, changes requested, no verdict, failed build | hand it to the owner |
| 4 | the forge refused, or something moved after the checks | run again |
| 5 | `--expect-head` or `--expect-base` does not hold | re-review the new state |

## After the merge

`master` here is the reviewed line. It reaches GitHub only as an export
commit made with `export_block.py` from dev-tools and a pull request there.
