'''Compute apparent disk usage for immediate child directories.'''

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

EXIT_OK = 0
EXIT_IO = 1
EXIT_USAGE = 2
_UNITS = ('B', 'KiB', 'MiB', 'GiB', 'TiB', 'PiB')


@dataclass(frozen=True)
class DirSize:
    '''Aggregate size information for one immediate child directory.'''

    name: str
    path: Path
    files: int
    bytes: int

    @property
    def empty(self) -> bool:
        '''Return True when the directory contains no measurable files.'''
        return self.files == 0


def human_size(size: int) -> str:
    '''Format a byte count with binary units and one decimal place.'''
    if size < 0:
        raise ValueError('size must be non-negative')
    value = float(size)
    for unit in _UNITS:
        if value < 1024.0 or unit == _UNITS[-1]:
            if unit == 'B':
                return f'{int(value)} {unit}'
            return f'{value:.1f} {unit}'
        value /= 1024.0
    return f'{size} B'


def _walk_files(directory: Path) -> tuple[int, int]:
    '''Return file count and apparent byte total below directory.'''
    files = 0
    total = 0
    for current, dirnames, filenames in os.walk(
        directory,
        topdown=True,
        followlinks=False,
        onerror=lambda _error: None,
    ):
        dirnames[:] = [
            name
            for name in dirnames
            if not (Path(current) / name).is_symlink()
        ]
        for filename in filenames:
            candidate = Path(current) / filename
            try:
                if candidate.is_symlink():
                    continue
                total += candidate.stat().st_size
                files += 1
            except OSError:
                continue
    return files, total


def scan(root: Path) -> list[DirSize]:
    '''Collect sizes for immediate child directories of root.'''
    if not root.exists():
        raise FileNotFoundError(str(root))
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    rows: list[DirSize] = []
    with os.scandir(root) as entries:
        for entry in entries:
            try:
                if not entry.is_dir(follow_symlinks=False):
                    continue
            except OSError:
                continue
            child = Path(entry.path)
            files, total = _walk_files(child)
            rows.append(DirSize(entry.name, child, files, total))
    rows.sort(key=lambda row: (-row.bytes, row.name.lower()))
    return rows


def format_rows(rows: Sequence[DirSize], human: bool = False) -> str:
    '''Render rows as a fixed-width table.'''
    if not rows:
        return 'No child directories found.'
    name_width = max(4, max(len(row.name) for row in rows))
    dir_label = 'DIR'
    files_label = 'FILES'
    bytes_label = 'BYTES'
    header = f'{dir_label:<{name_width}}  {files_label:>7}  {bytes_label:>12}'
    rule = '-' * name_width + '  ' + '-' * 7 + '  ' + '-' * 12
    lines = [header, rule]
    for row in rows:
        size_text = human_size(row.bytes) if human else str(row.bytes)
        lines.append(f'{row.name:<{name_width}}  {row.files:>7}  {size_text:>12}')
    return '\n'.join(lines)


def rows_to_json(rows: Sequence[DirSize], human: bool = False) -> str:
    '''Render rows as a JSON array suitable for other tools.'''
    payload = []
    for row in rows:
        item = {
            'name': row.name,
            'path': str(row.path),
            'files': row.files,
            'bytes': row.bytes,
        }
        if human:
            item['human'] = human_size(row.bytes)
        payload.append(item)
    return json.dumps(payload, indent=2)


def build_parser() -> argparse.ArgumentParser:
    '''Create the command line parser.'''
    parser = argparse.ArgumentParser(
        prog='dirsize',
        description='Print apparent size totals for immediate child directories.',
    )
    parser.add_argument('root', nargs='?', default='.', help='directory to inspect')
    parser.add_argument(
        '--human',
        '-H',
        action='store_true',
        help='format byte counts with binary units',
    )
    parser.add_argument(
        '--json',
        action='store_true',
        help='emit a JSON array instead of a table',
    )
    parser.add_argument(
        '--min-bytes',
        type=int,
        default=0,
        metavar='N',
        help='hide directories smaller than N bytes',
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    '''Run the command and return a process exit code.'''
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.min_bytes < 0:
        parser.error('--min-bytes must be non-negative')
    root = Path(args.root)
    try:
        rows = scan(root)
    except FileNotFoundError:
        print(f'dirsize: not found: {root}', file=sys.stderr)
        return EXIT_IO
    except NotADirectoryError:
        print(f'dirsize: not a directory: {root}', file=sys.stderr)
        return EXIT_IO
    except OSError as exc:
        print(f'dirsize: cannot scan {root}: {exc}', file=sys.stderr)
        return EXIT_IO
    rows = [row for row in rows if row.bytes >= args.min_bytes]
    if args.json:
        print(rows_to_json(rows, args.human))
    else:
        print(format_rows(rows, args.human))
    return EXIT_OK


if __name__ == '__main__':
    raise SystemExit(main())
