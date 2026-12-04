# get_share_zip.py — operator notes

Third stage of `get_folder_structure.py` → `get_source.py` → **`get_share_zip.py`**.
Stdlib only, Python 3.8+.

Companion: `triage_exclusions.py`, for reading the audit records back out of a zip.

---

## The gap it closes

`get_folder_structure.py` excludes `.env` as a *directory* name; it has no `.env`
*file* rule. `get_source.py` excludes `.pem/.key/.pfx/.p12/.crt` by extension but
also has no `.env` file rule. Verified: run stage 1 against the cluster tree and
`.env` appears in `file_folder_path.txt`. That is how the HF write token reached
the zip. This stage is the mechanical gate.

## Trust model

Secrets are excluded in **both** modes. A credential is a credential wherever
it's going, so there is no mode in which `.env` ships.

What `--share` switches is **local infrastructure disclosure**:

| | `--share public` | `--share private` |
|---|---|---|
| `SEC-PATH-*` / `SEC-CONT-*` (credentials) | excluded | excluded |
| `LOC-*` (RFC1918 IPs, internal hostnames, UNC/home paths, MACs) | **excluded** | **retained** |
| `OPS-*` (binary, oversize, unreadable, backup) | excluded | excluded |

`private` is for self-hosted, operator-controlled targets where the IPs and
absolute paths are the point. `public` is for any third-party endpoint.

`127.0.0.1` and `localhost` are deliberately **not** `LOC-*` rules — they
disclose nothing about your network, and treating them as local info would drop
nearly every server script in the suite.

## Two hashes, two jobs

- **`content_sha256`** — hash over the sorted `(path, filehash)` list. Depends
  only on *what was packaged*. Two runs over an unchanged tree always agree.
  This is the number to compare when asking "did the payload change?"
- **`zip_sha256`** — hash of the artifact. Differs per run because the manifest
  records when the share was produced. Set `SOURCE_DATE_EPOCH` (or
  `--source-date-epoch`) to pin it and get byte-identical archives.

Both are in `_SHARE/MANIFEST.json`, the `.sha256` sidecar, and `share_history.jsonl`.

---

## Usage

```powershell
# public share for a cloud endpoint
python get_share_zip.py --root .\smartTaskApp --share public

# self-hosted share, keep the cluster IPs
python get_share_zip.py --root .\smartTaskApp --share private

# full pipeline
python get_folder_structure.py --root .\smartTaskApp --path-output file_folder_path.txt
python get_source.py --root .\smartTaskApp
python get_share_zip.py --root .\smartTaskApp --rebuild-tree --prefix _-_v4_-_

# see what would be dropped, write nothing
python get_share_zip.py --root .\smartTaskApp --dry-run --debug

# byte-reproducible
$env:SOURCE_DATE_EPOCH=1700000000; python get_share_zip.py --root .\smartTaskApp

# retention only
python get_share_zip.py --purge-only --retention-days 30 --retention-mb 1024

# verify a received zip
python get_share_zip.py --verify .\extracted_source\share_archive\<name>.zip
```

Accepts the full argv surface of both upstream scripts (`--root --focus --files
--tree-output --path-output --rebuild-tree --exclude-ext --exclude-folders
--exclude-paths --output-folder --prefix --max-chars --source-only --debug`) and
reads the same `patches_config.json`.

---

## Where things land

Generated artifacts live **outside** the scanned project, one level above
`--root`:

```
I:\developerfolder\Smarttasks-App_repo\        <- parent of --root
  extracted_source\                            <- --output-folder (shard staging)
    share_archive\                             <- --archive-dir
      _-_v4_-_20260725T060851Z_share_public.zip
      _-_v4_-_20260725T060851Z_share_public.zip.sha256
      _-_v4_-_20260725T060851Z_share_public.report.md
      share_history.jsonl
  smartTaskApp\                                <- --root, stays clean
```

Nothing is written inside `--root`. That matters for three reasons: the archive
can never become a candidate for the next scan, it never shows up in
`git status`, and you can't accidentally ship last week's zip inside this
week's.

Resolution rules:

- `--output-folder` relative → resolved against **`--root`'s parent**
- `--archive-dir` relative → resolved **inside `--output-folder`**
- either one absolute → used verbatim

```powershell
# pin the archive somewhere else entirely
python get_share_zip.py --root .\smartTaskApp --archive-dir D:\shares
```

## Zip naming and sort order

Default template: `{prefix}{stamp}_share_{mode}` →
`_-_v4_-_20260725T060851Z_share_public.zip`

The stamp is UTC `%Y%m%dT%H%M%SZ`, placed **before** the mode so the archive
sorts chronologically under a plain `dir` or `ls`. With a prefix you get grouping
by prefix, then chronological within each group. Override with `--name-template`
(placeholders `{prefix} {stamp} {mode} {focus}`) or `--zip-name` for a literal.

Retention sorts by mtime, not by name, so it is unaffected by the template.

---

## get_source.py functionality carried over

| get_source.py behaviour | Status here |
|---|---|
| `--source-only` extension filter | implemented (`SOURCE_EXTENSIONS`, incl. extensionless Dockerfile/Makefile) |
| `--max-chars` shard ceiling | implemented — bounds each merged shard |
| merged `source_code_part*.txt` | implemented — `_MERGED/{prefix}source_code_partNN.txt`, same `### relpath` + language fence + 4-column line numbers, smallest-file-first packing |
| `--prefix` on generated names | implemented — applies to the zip name and the shard names |
| `is_backup_file` (`.bak`, `~`, `~$`) | implemented as `OPS-BACKUP` |
| `venv_*` wildcard directories | implemented (also `*_venv`, `*-venv`) |
| `--exclude-paths` subtree matching | implemented — subtree-aware, applied in walk *and* path-list mode |
| `clean_output_folder` | implemented — stale shards removed before each run |
| `save_git_file_list` (`git ls-files`) | implemented — `_SHARE/GIT_TRACKED.txt` plus a tracked-vs-shipped diff in the manifest |
| `included_files_*.txt` / `excluded_files_*.txt` | superseded by `MANIFEST.json` / `EXCLUSIONS.json` (hashes + rule IDs) |
| `file_sizes_*.txt` | superseded by the `size` field per manifest entry |

### The merge ordering matters

`get_source.py` merges file *contents* into the shards **before** any secret
check. A `.env` therefore ends up inlined verbatim inside
`source_code_part1.txt` — sharing that one text file leaks the token just as
surely as sharing the zip did.

This packager merges **after** classification, from the included set only. An
excluded file is absent from the shards rather than taking the whole shard down
with it. Verified: with `.env` present in the tree, the merged output contains
neither the `hf_[A-Za-z0-9]{34}` pattern nor a `### .env` header.

If you keep running `get_source.py` separately, treat `extracted_source/` as
untrusted: this tool will scan those shards like any other file and drop a whole
shard on a single hit.

## Shard staging

Merged shards are written to `--output-folder` as real
`{prefix}source_code_partNN.txt` files, zipped from disk, then deleted. The
delete is in a `finally`, so a failure mid-zip still cleans up. What remains is
the zip, its `.sha256`, its `.report.md`, and the ledger.

- `--keep-txt` retains the staged `.txt` files after zipping.
- Stale shards from a previous run are removed before the new one starts, so a
  run at a smaller `--max-chars` can't leave orphaned high-numbered parts behind.

## Merge control

```
--merge / --no-merge     merged shards on by default
--merged-only            ship only the shards, omit the raw file tree
--max-chars N            character ceiling per shard (default 3,500,000)
--keep-txt               keep staged .txt after zipping
--no-git-list            skip the git ls-files provenance listing
```

Shard numbers are zero-padded (`part01`…`part27`) so they sort correctly;
`get_source.py` does not pad, which orders them part1, part10, part11, part2.

Under `--merged-only`, `MANIFEST.json` still lists all classified files with
their hashes — that stays the audit record — and `--verify` reports the raw
files as intentionally omitted rather than missing.

### Sizing note

The `--max-chars` default of 3,500,000 is inherited from `get_source.py`, whose
own comment describes it as approximating a 32k-token window. It does not:
3.5M characters is roughly 875k tokens. If the shards are destined for a model
rather than a human, `--max-chars 500000` gives about 125k tokens per shard,
which fits a 128k/200k context. You get more shards, but each one is usable on
its own.

Carrying raw files *and* merged shards roughly doubles the archive. If the
merged form is what the recipient consumes, `--merged-only` halves it.

---

## Selection precedence

1. `--files` if given
2. `file_folder_path.txt` from stage 1, unless `--rebuild-tree`
3. direct filesystem walk

## venv

Stdlib only, so a venv is never required. But the surrounding pipeline runs in
one, and mixing interpreters causes confusing subprocess failures. Default
`--venv auto` re-execs under `.venv` / `venv` / `ft-venv` / `env` if one exists
under `--root` or cwd and you aren't already inside a venv. `--venv none`
disables; `--venv <path>` pins.

## Retention

`--retention-days N` (default 30) then `--retention-mb N` (default 1024).
Age pass first, then oldest-first deletion until the size cap is met. `.sha256`
and `.report.md` sidecars go with their zip. The zip just written is never
deleted. `0` disables either cap. Every deletion is logged to the ledger with
its reason.

At ~67 MB per archive, the 1024 MB default holds about 15 shares. Raise
`--retention-mb`, or drop the size with `--merged-only`.

---

## Artifacts

Inside the zip, under `_SHARE/`:

| File | Contents |
|---|---|
| `MANIFEST.json` | every included file: path, size, sha256; plus content_sha256, policy version, merge state, git diff |
| `SHA256SUMS` | `sha256sum -c` compatible; covers raw files and merged shards |
| `EXCLUSIONS.json` | every excluded file, rule ID, reason, byte offset — **never the matched value** |
| `POLICY.json` | the exact ruleset that ran, with its fingerprint |
| `GIT_TRACKED.txt` | `git ls-files` output at package time |
| `SHARE_REPORT.md` | human-readable summary |

Beside the zip: `<zip>.sha256`, `<zip>.report.md`, and append-only
`share_history.jsonl` recording every share and every purge.

Verify a received archive without this tool:

```bash
unzip -p share.zip _SHARE/SHA256SUMS > /tmp/sums
mkdir /tmp/s && unzip -q -d /tmp/s share.zip && (cd /tmp/s && sha256sum -c /tmp/sums)
```

## Reading the audit records

```powershell
python triage_exclusions.py <zip>                        # everything by rule
python triage_exclusions.py <zip> SEC-                   # credential findings
python triage_exclusions.py <zip> SEC-PATH-DBDUMP --ext  # extension histogram
python triage_exclusions.py <zip> OPS-STAT               # unreadable files
python triage_exclusions.py <zip> --git                  # tracked but not shipped
python triage_exclusions.py <zip> SEC- --full            # no 40-line truncation
```

**`--git` is the one that matters most.** Most exclusions in a real repo are
untracked build artifacts nobody cares about. The tracked-but-not-shipped list
is where a wrongly-dropped source file hides — it groups those files by the rule
that dropped each one.

---

## False positives are the intended failure direction

`SEC-CONT-ASSIGN` fires on any secret-named variable assigned a literal ≥8 chars.
On the cluster tree it caught `api_key="not-needed"` in a `scorecard.py` doc
snippet — harmless, but excluded. That is fail-closed working as designed: the
hit is visible in `EXCLUSIONS.json`, and you override it explicitly:

```powershell
python get_share_zip.py --root .\smartTaskApp --allow scorecard.py
```

Every override is recorded in the manifest and the ledger with the rule it
overrode. There is no silent bypass and no `--allow-all`.

**No redaction.** Files are included whole or excluded whole. Rewriting content
to "clean" it would make the shipped artifact differ from the tree you tested,
and partial redaction is the most common way secrets survive a scrubber.

## Rules worth tuning for your repo

Rules live at the top of the script as flat lists of `(id, pattern, description)`.
Editing one changes `policy_sha256`, which is recorded in every manifest and
ledger entry — so you can always tell which policy produced a given share. Bump
`POLICY_VERSION` when you edit.

- **`SEC-PATH-DBDUMP`** globs `*.sql`, `*.dump`, `*.sqlite`, `*.db`. In an app
  repo with SQL migrations this over-fires badly. Check with
  `triage_exclusions.py <zip> SEC-PATH-DBDUMP --ext`; if it's mostly `.sql`,
  drop that glob.
- **`LOC-NIXUSER`** skips `runner`, `user`, `ubuntu` as generic CI usernames.
  Add your own service accounts if they aren't sensitive.
- **`BINARY_SAFE_EXTS`** controls which binaries survive `OPS-BINARY`. Defaults
  cover images and fonts; add anything else you genuinely need to ship.
- **`MAX_SCAN_BYTES`** (8 MB) drives `OPS-OVERSIZE`. Files above it are excluded
  unscanned rather than trusted.

`OPS-STAT` means the file couldn't be read at all. On Windows that is usually a
path over 260 characters; the exclusion record includes the OS error string and
flags long paths explicitly.

---

## Tested

| Check | Result |
|---|---|
| `.env` with live `hf_` token | excluded, `SEC-PATH-ENV` |
| `.env.example` | included (allowlist) |
| 266-file cluster tree, public | 250 in / 16 out |
| same tree, private | 267 in / 3 out — local info retained |
| content hash across two runs | identical |
| `SOURCE_DATE_EPOCH` pinned, two runs | byte-identical zips |
| one byte injected into a zipped file | `--verify` → `CORRUPT`, exit 2 |
| file added to zip but not manifest | `--verify` → `UNLISTED`, exit 2 |
| retention 30d + 4MB over 6 seeded zips | 4 deleted oldest-first, sidecars removed |
| `--source-only` | 266 → 249 candidates |
| `--max-chars 120000` | 13 shards, each under the ceiling |
| `--merged-only` | 0 raw files in zip, 13 shards, verify OK |
| merged output vs `.env` | no token, no `### .env` header |
| `qa_gate.py.BAK`, `notes.txt~` | excluded, `OPS-BACKUP` |
| `venv_old/` directory | not walked |
| default layout on a `repo/app` tree | artifacts in `repo/extracted_source/share_archive`, project folder clean |
| `--keep-txt` with 8 shards | 8 `.txt` retained in `extracted_source` |
| second run after `--keep-txt` | 8 stale shards cleaned, 0 left |
| failure mid-zip | 0 staged `.txt` leaked |
| all get_source + get_folder_structure flags together | accepted, no crash |