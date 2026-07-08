# dirsize-report

`dirsize` reports the apparent size of every immediate child directory under a
chosen root. It is intended for quick, local inspection when a recursive
`du -sh *` is noisier than necessary.

## Quick start

```sh
python dirsize.py . --human
```

The command prints one row per child directory, ordered by descending byte
total. Files directly under the root are not counted; only files nested inside
the immediate child directories are included.

## Flags

| Flag | Argument | Effect |
| --- | --- | --- |
| `root` | path | Directory to inspect. Defaults to `.`. |
| `--human`, `-H` | none | Show binary units such as `KiB` and `MiB`. |
| `--json` | none | Emit a JSON array rather than a table. |
| `--min-bytes` | integer | Hide rows whose apparent total is below this value. |

`--min-bytes` must be zero or greater. Negative values are rejected by the
argument parser before any directory is read.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Scan completed. |
| `1` | Root is missing, is not a directory, or cannot be scanned. |
| `2` | Command line usage error. |

## Sample output

Given a small project tree:

```text
project/
  src/        (12 files)
  tests/      (4 files)
  notes.txt
```

`python dirsize.py project --human` prints:

```text
DIR    FILES         BYTES
-----  -------  ------------
src         12      48.2 KiB
tests        4      12.0 KiB
```

With `--json`, each record includes `name`, `path`, `files`, and `bytes`. When
`--human` is also present, a `human` field is added to each record.

## Measurement notes

- Sizes are apparent file sizes from `stat`, not allocated blocks on disk.
- Symbolic links are skipped, including directory links that could form cycles.
- Entries that cannot be read are ignored rather than aborting the scan.
- Only immediate child directories are reported; deeper directories are folded
  into their nearest top-level parent.

## Tests

```sh
python -m unittest discover -s tests -v
```
