# Release procedure

The local helper requires Python 3.12+, `uv`, Git and an authenticated GitHub CLI
(`gh auth login`). It can be run directly or through an agent using this skill.

```powershell
git fetch origin --tags
git switch main
git merge --ff-only origin/main
# Confirm HEAD matches origin/main before preparing the bump.
# Invoke the documentation skill; update and validate affected guides.
python scripts/release.py bump VERSION
# Review and commit only the release changes on main.
git push origin main
# Finish the documentation review and checkpoint the final commit.
python scripts/release.py check
git fetch origin main
if ($LASTEXITCODE -ne 0) { throw "Cannot verify origin/main." }
git diff --quiet HEAD origin/main
if ($LASTEXITCODE -ne 0) { throw "Reviewed HEAD differs from origin/main. Stop before drafting." }
python scripts/release.py draft --previous vPREVIOUS --notes-file PATH_TO_SUMMARY.md
```

`bump` updates the package version and refreshes `uv.lock` while retaining existing
dependency resolutions. Choose the target version explicitly.

Stop if any step fails. If the direct push needs permission or automatic review
denies it, ask the user to authorize pushing the reviewed release commit directly
to `main`. Keep the draft pending until the push succeeds. Do not substitute a
release branch. If `main` advances, review the new changes and repeat the checks
before drafting.

The notes file contains the descriptive summary following
[the release-note style](release-notes.md). `draft` appends GitHub's exact generated
PR list, authors, contributor credits and comparison link. It targets HEAD when that
commit is on `main`. Merging a PR can recreate the same contents under a different
commit hash. In that case it targets the commit on `main`, because publishing needs
CI for the exact tagged commit. The previous tag can also match a commit on `main`
by contents. The helper stops if the contents differ and never moves an existing tag.
Use an OS temporary file for notes; no local release-state directory is needed.

Review the draft in GitHub. Edit it, discard it or click **Publish release**.
Publishing triggers `.github/workflows/release.yml`, which requires a successful
`test.yml` push run on `main` for the exact tagged commit, then
builds and validates the wheel and source distribution, uploads them to PyPI,
and attaches the same files to GitHub. The release is visible while the job runs;
check Actions for completion.

The full test suite runs in normal CI rather than again during publishing.
Automatic publishing waits if CI is missing, still running or unsuccessful.
A manual **Publish release** run (`workflow_dispatch`) bypasses this CI requirement
for recovery. It still builds the exact tagged commit and runs the version,
distribution and installation checks before uploading.

## Documentation review

Invoke [the documentation skill](../../multiconn-documentation/SKILL.md) after
requested generation/source reviews and before assembling the release commit.
It reviews the code delta since its last completed checkpoint and updates the
maintained guides. Include those edits in the reviewed release changes.

After the final source/version/documentation commit, inspect any new delta
through that skill before advancing its checkpoint and running `check`/`draft`.
The ignored documentation checkpoint is separate from release state. A failed
or partial review never advances it, and missing history requires a full review.

## One-time publisher setup

Configure a [PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/adding-a-publisher/)
for `multiconn-archicad` with owner `SzamosiMate`, repository
`multiconn_archicad` and workflow filename `release.yml`. Leave the environment
field empty; this workflow does not specify an environment. No PyPI API token
needs to be stored in GitHub.

Merge the automation before using it for a release. To retry a failed publisher,
re-run the workflow or manually run **Publish release** with the existing published
tag. Manual runs bypass CI; automatic retries retain the CI gate. Drafts are
rejected. Identical PyPI uploads can be retried; investigate
conflicting files instead of deleting or replacing a published version. GitHub
attachments are replaced by the same tag's build on retry.

For a Tapir update, finish the authorized generation and upstream-refinement work
first. Keep generated changes and the upstream report as the two commits in the
update PR. Retain patches until released upstream input actually replaces them.
