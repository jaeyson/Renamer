# Renamer

#### Video Demo: [youtube](https://youtu.be/GyjAT4mP998) or [asciinema](https://asciinema.org/a/UC0VU7pTPKPPncJT)

![Renamer](demo.gif)

#### Description:

**Renamer** is a command-line utility for CS50P's final project that batch-renames
files in a directory according to a user-defined pattern, with a built-in dry-run
mode so you can preview changes before anything actually happens on disk.

I built this because i was tired of manually renaming batches of photos, exported
files, and downloads by hand. Rather than clicking through a GUI file manager one
file at time, thsi tool lets you describ a rule once and apply it to an entire
folder in one command with a safety net so a typo in the pattern cant silently
wreck a directory of files.

## Installation

Clone the project, then install the one dependency (`pytest` used only
for running the test suite, the tool itself has no third-party dependencies):

```bash
pip install -r requirements.txt
```

or, if you're using [`uv`](https://docs.astral.sh/uv/):

```bash
uv pip install -r requirements.txt
```

## Formatting project code (uv)

```bash
uv tool run ruff format .
```

## How it works

> [!NOTE] By default it will _dry-run_ the process. in order to apply it,
> you have to pass `--apply` option.

The tool supports three mutually exclusive renaming modes, chosen with a flag:

### 1. Find and replace (`--find` / `--replace`)

Swaps every occurrence of a substring in each filename:

```bash
python main.py ./some_folder --find "IMG" --replace "vacation"
```

`IMG_001.jpg` becomes `vacation_001.jpg`. This operates on the whole filename and
including the extension, so searching for something that also happens to match
part of the extension (e.g. `--find "JPG"` on a file named `image.JPG`) will
affect the extension too, so it's worth double-checking in the dry-run output.

### 2. Using a simple regex

For example, suppose you have file like `README.md` and you want to dry-run and
find all files that contains the word "**read**" (case-insensitive word in
beginning, end, or middle):

```bash
python main.py ./some_folder --regex "(?i)(.*read.*)" --template "[MATCH]_{0}"
```

### 3. Regex with capture groups (`--regex` / `--template`)

For more complex renames, `--regex` captures groups from the original filename
(the part before the extension), and `--template` rebuilds the name using
`{0}`, `{1}`, `{2}`, to reference each captured group in order:

```bash
python main.py ./some_folder --regex "^(\d{4})-(\d{2})-(\d{2})" --template "{2}-{1}-{0}"
```

This turns `2026-07-27_notes.txt` into `27-07-2026_notes.txt`, reordering a
`YYYY-MM-DD` date prefix into `DD-MM-YYYY`. The original extension is preserved
automatically; you never have to include it in `--template`. If a filename
doesnt match the regex at all, it's left untouched rather than raising an error.

### 4. Auto-numbering (`--auto-number` / `--start`)

Renames every matched file sequentially using a template with an `{n}`
placeholder. Python's [format spec mini-language](https://docs.python.org/3/library/string.html#format-specification-mini-language)
controls the number's formatting. For example `{n:03d}` zero-pads the number
to 3 digits (`0` → `000`, `1` → `001`, `42` → `042`):

> [!NOTE] `"test_{n:03d}"` is a python format for numbering. Sorry i had to repeat it :/

```bash
python main.py ./example --auto-number "test_{n:03d}" --ext txt --start 0
```

Given a folder containing `1_000.txt`, `example.txt`, `super_catchy.txt`, and
`tough.txt`, this renames them (in sorted filename order) to `test_000.txt`,
`test_001.txt`, `test_002.txt`, and `test_003.txt`. `--start` controls the
first number used (defaults to `1` if omitted). The original extension is
preserved automatically here too.

## Filtering by extension

Any of the 3 modes above can be combined with `--ext` to only target files
with a specific extension, leaving everything else in the directory untouched:

```bash
python main.py ./some_folder --auto-number "photo_{n:03d}" --ext jpg
```

## Dry-run by default, `--apply` to commit

By default Renamer operates in dry-run. Every command above only
prints a preview of what will happen:

```
[DRY RUN] 1_000.txt -> test_000.txt
[DRY RUN] example.txt -> test_001.txt
```

Once you've confirmed the preview looks right, re-run the exact same command
with `--apply` added to actually perform the renames:

```bash
python main.py ./example --auto-number "test_{n:03d}" --ext txt --start 0 --apply
```

I made dry-run the default, rather than opt-in, intentionally: renaming is a
destructive, hard-to-reverse operation on a whole batch of files at once, and
I'd rather someone have to actively opt in to changing their filesystem than
accidentally do so with a mistyped pattenr.

## Running with `uv`

If you use [`uv`](https://docs.astral.sh/uv/) instead of a manually-managed
virtual environment, `uv run` handles the environment for you automatically:

```bash
uv run python main.py ./some_folder --find "IMG" --replace "vacation"
uv run pytest
```

## File overview

- `main.py`: contains `main()` and all supporting functions:
  - `parse_args()`: builds the CLI with `argparse`
  - `get_target_files()`: lists and optionally filters files in the target directory
  - `build_rename_map()`: dispatches to the correct renaming mode and builds an
    `{old_name: new_name}` mapping
  - `apply_find_replace()`, `apply_regex()`, `apply_auto_number()`: pure functions
    implementing each renaming mode
  - `validate_new_names()`: checks the rename map for collisions (two files
    mapping to the same new name) or illegal filename characters before anything
    is renamed, raising `RenameCollisionError` or `InvalidFilenameError`
  - `rename_files()`: either prints a dry-run preview or actually calls
    `os.rename()` for each file
- `test_main.py`: pytest tests for the pure functions (`apply_find_replace`,
  `apply_regex`, `apply_auto_number`, `validate_new_names`), since these have no
  filesystem side effects and are the easiest to test in isolation
- `requirements.txt`: lists `pytest`, the only third-party dependency;
  everything else the project uses (`argparse`, `os`, `re`) is part of the Python
  standard library

## Design decisions worth knowing about

- Validation happens before any renaming starts: `validate_new_names()` checks
  the *entire* batch for collisions and illegal characters up front, so a problem
  discovered halfway through never leaves a directory in a half-renamed state.
- Extensions are auto preserved: in regex and auto-number mode, so
  templates only need to describe the filename stem, not the full name.
- Non-matching files are left alone: not errored on in regex mode. This
  makes it safe to run a pattern against a mixed folder without first manually
  separating out the files you actually want to touch (combined with `--ext` for
  fine control).

## Known limitations / possible improvements

- `--find`/`--replace` matches against the full filename (including ext),
  which can produce unuusual results if the search string happens to also
  match part of the extension.
- There's currently no undo/rollback log once `--apply` runs. The only way to
  reverse a rename is to run the inverse pattern manually. A logged undo file
  (e.g. a JSON mapping written before each `--apply` run) will be a natural
  next step.
- Filename collisions with files outside the current batch (eg a generated
  name that happens to match a file elsewhere in the directory not part of this
  rename operation) arent currently checked, only collisions within the
  batch are caught.

