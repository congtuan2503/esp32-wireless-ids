# G08 · Publication review

December 26, 2026 · Asia/Saigon · Day 7 Block 3C

## Block 4C.2 design selection

January 1, 2027 · The [137-file merged baseline](https://github.com/congtuan2503/esp32-wireless-ids/commit/7ad550ee900cda7f32f7c834784c406cc40cdf53) plus the [design](../benchmarks/performance-design.md), [example TOML](../../configs/benchmark.example.toml) and [Vietnamese note](../learning/32-performance-benchmark-design.md) give 140 paths. The profile references an existing synthetic fixture. It carries no captured identifiers, credentials, machine-specific destinations or results. The design adds no generated datasets or runtime dependencies. Keep any future local measurements and scratch data excluded.

## Block 4C.1 review

January 1, 2027 · [Main baseline](https://github.com/congtuan2503/esp32-wireless-ids/commit/0f136552ba364e3a0c184a9c690e8375bf577f20) plus the [evidence matrix](final-evidence-review.md) and [learning note](../learning/31-final-evidence-review.md). Block 4C.1 selected 137 paths. The 130 and 135 counts below describe earlier snapshots.

| Scope | Review result |
| --- | --- |
| Selection | PASS · Reconciled 135 baseline paths plus two documents. Checked 21 shared ignore probes, the eight locally excluded original files, tracked exclusions, document links, anchors and the HTML walkthrough targets. Build outputs and private files remain outside the selection. |
| Local Git at baseline | PASS with historical caveat · 25 commits reachable from refs, 29 with reflogs. Read all 466 blobs including 251 in the reviewed history and 215 outside it. The previously recorded local path remains outside committed history. No history rewrite or local cleanup. |
| Content | No confirmed credential or real wireless identifier in the reviewed selection. Checked token, key, path, IP, MAC and capture patterns with context. The nine MAC spellings match the prior examples. Other candidates included fixture bytes, UUID fragments, job IDs, public links, integrity metadata and signature text. No credential was tested. |
| Public Actions | Reviewed the returned logs and artifact lists for [PR run 1](https://github.com/congtuan2503/esp32-wireless-ids/actions/runs/51939515326), [PR run 2](https://github.com/congtuan2503/esp32-wireless-ids/actions/runs/53128340157) and [main](https://github.com/congtuan2503/esp32-wireless-ids/actions/runs/53130930329). Each had one successful job and zero artifacts. Checkout authorization was masked. No exposed project credential, raw wire record or real wireless identifier was identified. Logs are public even without artifacts. |

This review covers those three runs and the local objects available at inspection. Recheck new revisions, logs and exports before distribution. The limitations at the end of this record still apply.

## Block 4B scope extension

Block 4B added five files to the original 130 paths. They are the [workflow](../../.github/workflows/ci.yml), [result validator](../../scripts/check_ci_results.py), [validator tests](../../tests/unit/test_ci_results.py), [G02 evidence](github-actions-g02.md) and [learning note](../learning/30-github-actions-ci.md).

The CI review includes the official action pins, read-only permissions, synthetic fixtures, temporary XML handling and the allowlisted summary fields. The workflow does not upload raw XML or the contents of the temporary directory. GitHub job logs are public. Keep real input and credentials out of tests.

**PASS before the PR.** Compared the selection with the 130 paths at `1e38c4f` plus the five files above. All local references resolved. The two new 40-character matches in the YAML were verified action commit IDs. No new credential, real wireless identifier, raw report or capture was found. All 21 shared exclusions and eight local files remained excluded on the review workstation.

## Original Block 3C selection

The **original local handoff candidate** was based on `29fe03c7a8510719739b2017ee78b9effd959577`. That review covered the file contents on disk, including changes since that commit. No release was published in Block 3C. Repeat the checks if the selection or bytes change.

## File selection

Use all 126 paths returned by `git ls-files` at the baseline, taking their current working copies, plus these four paths. The resulting **130 files** include both demo documents, this report and the learning note. They are all UTF-8 text. The index had no staged changes.

| Additional path | Reason |
| --- | --- |
| [SOC runbook](../demos/soc-demo-walkthrough.md) | Offline Replay and optional historical lookup |
| [Presenter script](../learning/28-soc-demo-walkthrough.md) | Vietnamese demo |
| [Publication review](publication-review-g08.md) | G08 evidence |
| [Learning note](../learning/29-publication-security-review.md) | Review method and interview practice |

The initial ten untracked files comprised the first two documents and eight local tools or notes. Two root-relative rules in `.git/info/exclude` now cover `/docs/learning/13-graphify-codex-setup.md` and `/firmware/tools/beacon_rx_smoke/`. All eight original files remain on disk. These rules apply only to this checkout. The shared [.gitignore](../../.gitignore) needed no change.

Build output, caches, Graphify output, lab configuration, raw captures, temporary logs, Dashboard exports and Git metadata are outside the selection. Paths to ignored evidence in historical notes describe past runs. Those files are private and are not handoff dependencies. Share only the reviewed selection. A copy of the full working directory would also include private local material.

## Evidence

| Check | Result and basis |
| --- | --- |
| Inventory and ignore rules | PASS. No tracked file matched active exclusions. Checked 21 shared ignore examples, all eight local exclusions and six inclusion controls. The controls covered `.env.example`, the Live template, both Block 3B documents, the HTML model and the positive fixture. |
| Local history | PASS for the stated scope. The checkout was not shallow. The seven refs reached 18 distinct commits. Reflogs added four. Enumerated all 22 local commits and 127 distinct historical file paths. The only historical path outside the candidate was the former `.github/README.md`. |
| Object contents | PASS with a local privacy finding below. Reviewed commit contents and all 435 Git blobs, including 220 distinct blobs attached to the 22 commits and 215 outside them. No binary blob required separate media inspection. |
| Credential patterns | PASS. No confirmed credential in the selection or scanned history. Reviewed private-key headers, provider token formats, authorization headers, credential assignments, URL credentials, command options and long token-like strings. Hits included parser parameters, test sentinels, PASS labels, configuration placeholders, public URLs, hashes and a Git signature. No value was tested against a service. |
| Network and device identifiers | PASS. The same nine distinct six-octet MAC spellings appeared in the handoff and local object scan. Checked synthetic examples, broadcast, zero and multicast rejection cases, uppercase and alternate separators. Also checked compact and truncated examples and C byte arrays. IPv4 literals were loopback or documentation examples. |
| Files and rendered content | PASS. No selected capture, screenshot, private key file, raw log, archive or original Dashboard export. Reviewed the [HTML model](../learning/25-wids-flow.html) for embedded traces, assets and source links. Its model data is synthetic. |
| Evidence minimization | PASS. The [F07 record](live-to-wazuh-f07.md) preserves the Agent and alert IDs, timestamps, synthetic sensor, rule and counts needed for correlation. The [runbook](../demos/soc-demo-walkthrough.md) separates that record from new local alerts. The raw Dashboard export stays private. |
| Handoff dependencies | PASS. Resolved local Markdown links and heading anchors against the selection, the HTML link to the walkthrough and seven JavaScript source targets. The four added documents and all linked demo assets were present. |
| Remote systems, external links and lab | NOT RUN. No remote history fetch, GitHub publication, private Dashboard lookup, RF observation or new lab alert was needed. |

**Provenance.** The [fixture policy](../../tests/fixtures/README.md), [contract tests](../../tests/contracts/test_schemas.py) and [native sensor tests](../../tests/firmware/test_sensor_core.c) explain the address values. The [HTML walkthrough](../learning/25-wids-flow.md) identifies the source data. A locally administered prefix alone cannot establish that a sample is synthetic.

**Local finding.** A Graphify artifact in an unattached local tree contained a user-specific filesystem path. It was absent from every reviewed commit and the handoff files. The artifact was left intact. Git commit identities and attribution trailers also contain ordinary author contact metadata. Anyone distributing Git history should account for this metadata. No private path, email value or raw scan output is reproduced here.

## Repeat the review

Run from the repository root in Windows 11 PowerShell. The review used Git 2.52.0 and Python 3.14.2. These read-only commands verify scope, list unexpected paths, check ignore behavior and count local objects. A changed baseline requires a fresh decision.

```powershell
git rev-parse HEAD
git status --short --untracked-files=all
git diff --cached --name-only
git rev-parse --is-shallow-repository
git rev-list --all --count
git rev-list --all --reflog --count
git cat-file --batch-all-objects --batch-check="%(objecttype)" | Group-Object
git ls-files -ci --exclude-standard
git check-ignore -v --no-index -- configs/demo.local.toml .tmp/demo.jsonl trace.pcapng docs/learning/13-graphify-codex-setup.md firmware/tools/beacon_rx_smoke/main/main.c

$extra = @(
    'configs/benchmark.example.toml'
    'docs/benchmarks/performance-design.md'
    'docs/learning/32-performance-benchmark-design.md'
)
$selected = @((git ls-tree -r --name-only 7ad550ee900cda7f32f7c834784c406cc40cdf53) + $extra | Sort-Object -Unique)
$changedPaths = Compare-Object -CaseSensitive $selected @(git ls-files)
$unexpected = @(git ls-files --others --exclude-standard | Where-Object { $_ -notin $extra })
$missing = @($selected | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) })
if ($changedPaths -or $unexpected.Count -or $missing.Count -or $selected.Count -ne 140) {
    throw 'Review the changed handoff selection before publishing.'
}
git diff --check
```

For the content pass, scan each selected file and each unique blob returned by `git cat-file --batch-all-objects`. Read contents locally with `git cat-file --batch`. Resolve blob membership with `git ls-tree -r` for each commit from `git rev-list --all --reflog`. Match credential and identifier patterns above, inspect flagged contexts privately and record only the category and disposition. Check every relative Markdown target and heading against the selected files, including HTML references constructed by JavaScript. Repeat after edits.

**Block 3C decision.** G08 accepted for the original 130-file selection. No unresolved credential, real MAC/BSSID or private capture was identified in that scope. The updated scope check above verifies file membership and Git state for Block 4C.2. It does not repeat the content review.

**Limits.** Pattern matching with contextual review can miss unfamiliar encodings or secret formats. The review covers the local objects present at inspection time. It cannot establish what exists in other clones, remote-only refs, forks, prior downloads, external services or ignored private files. A new screenshot, export, generated report or changed source file requires review before inclusion.
