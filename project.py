"""
renamer - A CLI utility for batch-renaming files in a directory
according to user-defined patterns, with dry-run support.

Usage examples:
    python project.py ./photos --find "IMG" --replace "vacation"
    python project.py ./photos --regex "^(\\d{4})-(\\d{2})-(\\d{2})" --template "{2}-{1}-{0}"
    python project.py ./photos --auto-number "photo_{n:03d}" --start 1
    (add --apply to actually rename; without it, runs as a dry-run preview)
"""

import argparse
import os
import re
import sys

class RenamerError(Exception):
    """Base class for renamer-specific errors."""


class RenameCollisionError(RenamerError):
    """Raised when two or more files would be renamed to the same target name."""


class InvalidFilenameError(RenamerError):
    """Raised when a generated filename contains illegal characters."""


# Characters that are unsafe/illegal in filenames across common filesystems
ILLEGAL_CHARS_PATTERN = re.compile(r'[<>:"/\\|?*]')


def main():
    args = parse_args()
    files = get_target_files(args.directory, args.ext)

    if not files:
        print("No matching files found.")
        sys.exit(0)

    rename_map = build_rename_map(files, args)
    validate_new_names(rename_map)
    rename_files(rename_map, args.directory, dry_run=not args.apply)


def parse_args():
    """Parse and return command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Batch-rename files in a directory according to a pattern."
    )
    parser.add_argument("directory", help="Directory containing files to rename")
    parser.add_argument(
        "--ext", help="Only include files with this extension (e.g. jpg)"
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually rename files (default is dry-run preview only)",
    )

    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument("--find", help="Substring to find (used with --replace)")
    mode_group.add_argument("--regex", help="Regex pattern with capture groups")
    mode_group.add_argument(
        "--auto-number",
        dest="auto_number",
        help="Template for sequential numbering, e.g. 'photo_{n:03d}'",
    )

    parser.add_argument(
        "--replace", default="", help="Replacement string (used with --find)"
    )
    parser.add_argument(
        "--template", help="Template used with --regex, e.g. '{2}-{1}-{0}'"
    )
    parser.add_argument(
        "--start",
        type=int,
        default=1,
        help="Starting number for --auto-number (default: 1)",
    )

    args = parser.parse_args()

    if args.find is not None and args.replace is None:
        parser.error("--find requires --replace")
    if args.regex is not None and args.template is None:
        parser.error("--regex requires --template")

    return args


def get_target_files(directory, ext=None):
    """Return a sorted list of filenames in `directory`, optionally filtered by extension."""
    if not os.path.isdir(directory):
        raise NotADirectoryError(f"{directory} is not a valid directory")

    entries = [
        f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))
    ]

    if ext:
        ext = ext.lstrip(".").lower()
        entries = [f for f in entries if f.lower().endswith(f".{ext}")]

    return sorted(entries)


def build_rename_map(files, args):
    """Dispatch to the correct renaming strategy and return {old_name: new_name}."""
    rename_map = {}

    if args.find is not None:
        for name in files:
            rename_map[name] = apply_find_replace(name, args.find, args.replace)

    elif args.regex is not None:
        for name in files:
            rename_map[name] = apply_regex(name, args.regex, args.template)

    elif args.auto_number is not None:
        for index, name in enumerate(files, start=args.start):
            rename_map[name] = apply_auto_number(name, args.auto_number, index)

    return rename_map


def apply_find_replace(filename, find, replace):
    """Replace all occurrences of `find` with `replace` in filename."""
    return filename.replace(find, replace)


def apply_regex(filename, pattern, template):
    """
    Apply a regex pattern to filename and rebuild the name using template,
    where {0}, {1}, ... refer to capture groups. Preserves the original
    filename if the pattern doesn't match.
    """
    match = re.match(pattern, filename)
    if not match:
        return filename

    groups = match.groups()
    _, ext = os.path.splitext(filename)
    new_stem = template.format(*groups)
    return new_stem if new_stem.endswith(ext) else f"{new_stem}{ext}"


def apply_auto_number(filename, template, index):
    """Rename filename using a template with an {n} placeholder, preserving extension."""
    _, ext = os.path.splitext(filename)
    new_stem = template.format(n=index)
    return f"{new_stem}{ext}"


def validate_new_names(rename_map):
    """
    Raise RenameCollisionError if two files would map to the same new name,
    or InvalidFilenameError if a new name contains illegal characters.
    """
    new_names = list(rename_map.values())

    seen = set()
    for name in new_names:
        if name in seen:
            raise RenameCollisionError(f"Multiple files would be renamed to '{name}'")
        seen.add(name)

    for name in new_names:
        if ILLEGAL_CHARS_PATTERN.search(name):
            raise InvalidFilenameError(f"'{name}' contains illegal characters")


def rename_files(rename_map, directory, dry_run=True):
    """
    Rename files according to rename_map ({old_name: new_name}), where
    old/new names are resolved relative to `directory`.
    If dry_run is True, only print the intended changes without renaming.
    """
    # for old_name, new_name in rename_map.items():
    #     if old_name == new_name:
    #         continue
    changes = {old: new for old, new in rename_map.items() if old != new}

    if not changes:
        print("Nothing to rename. all files already match their target names.")
        return

    for old_name, new_name in changes.items():
        if dry_run:
            print(f"[DRY RUN] {old_name} -> {new_name}")
        else:
            old_path = os.path.join(directory, old_name)
            new_path = os.path.join(directory, new_name)
            os.rename(old_path, new_path)
            print(f"{old_name} -> {new_name}")


if __name__ == "__main__":
    main()

