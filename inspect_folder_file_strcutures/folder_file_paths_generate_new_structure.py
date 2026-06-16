"""
apply_structure.py

Reads a folder/file tree from new_content_structure.txt and creates any
missing folders and files relative to a given root path.
Existing files and folders are NEVER overridden or deleted.

Usage:
    python apply_structure.py [root_path] [structure_file]

Defaults:
    root_path       = "../"   (parent of this script's directory)
    structure_file  = "new_content_structure.txt"  (next to this script)
"""

import os
import sys
import re

# ─────────────────────────────────────────────
# 1.  Parse the tree text into a list of paths
# ─────────────────────────────────────────────

# Characters used by the tree renderer (and their Unicode variants)
TREE_CHARS = str.maketrans("", "", "│├└─ \t")

# Detect the indentation level of a line.
# Each "level" is represented by one of these prefixes (4 chars wide):
#   "│   "  "    "  "├── "  "└── "
BRANCH_RE = re.compile(r"^((?:(?:│\s{3}|\s{4}))*)(├── |└── )(.+)$")


def parse_tree(text: str) -> list[tuple[int, str, bool]]:
    """
    Returns a list of (depth, name, is_dir) tuples.
    is_dir is True when the name has no extension OR when it appears
    as a parent in subsequent lines (we detect this during a second pass).

    The root line (depth 0, no branch prefix) is the project root and is
    skipped — the caller supplies the actual root path.
    """
    lines = text.splitlines()
    items: list[tuple[int, str]] = []   # (depth, name)

    for line in lines:
        if not line.strip():
            continue

        m = BRANCH_RE.match(line)
        if m:
            indent_block, _connector, name = m.groups()
            # Each "│   " or "    " block = 1 level of depth
            depth = len(indent_block) // 4 + 1
            items.append((depth, name.strip()))
        else:
            # Root line (project name) — depth 0
            if not items:
                continue  # skip; root is provided by the caller

    # Second pass: mark directories.
    # A name is a directory if any subsequent item has a greater depth
    # AND the depth equals current depth + 1 right after this item.
    is_dir: list[bool] = [False] * len(items)
    for i, (depth, _name) in enumerate(items):
        if i + 1 < len(items) and items[i + 1][0] > depth:
            is_dir[i] = True

    return [(d, n, d_flag) for (d, n), d_flag in zip(items, is_dir)]


# ─────────────────────────────────────────────
# 2.  Build full paths from the flat list
# ─────────────────────────────────────────────

def build_paths(parsed: list[tuple[int, str, bool]]) -> list[tuple[str, bool]]:
    """
    Converts the depth-based list into (relative_path, is_dir) pairs
    by maintaining a stack of ancestor names.
    """
    stack: list[str] = []          # names on the current path
    results: list[tuple[str, bool]] = []

    for depth, name, is_dir in parsed:
        # Trim stack to the parent depth (depth - 1)
        stack = stack[: depth - 1]
        stack.append(name)
        rel_path = os.path.join(*stack)
        results.append((rel_path, is_dir))

    return results


# ─────────────────────────────────────────────
# 3.  Apply paths to the filesystem
# ─────────────────────────────────────────────

def apply_structure(root: str, paths: list[tuple[str, bool]]) -> None:
    created_dirs = 0
    created_files = 0
    skipped = 0

    for rel_path, is_dir in paths:
        abs_path = os.path.join(root, rel_path)

        if is_dir:
            if os.path.exists(abs_path):
                print(f"  [skip]   dir  already exists: {rel_path}")
                skipped += 1
            else:
                os.makedirs(abs_path, exist_ok=True)
                print(f"  [create] dir  {rel_path}")
                created_dirs += 1
        else:
            # Ensure parent directory exists
            parent = os.path.dirname(abs_path)
            if parent:
                os.makedirs(parent, exist_ok=True)

            if os.path.exists(abs_path):
                print(f"  [skip]   file already exists: {rel_path}")
                skipped += 1
            else:
                # Create an empty file
                with open(abs_path, "w", encoding="utf-8") as f:
                    pass
                print(f"  [create] file {rel_path}")
                created_files += 1

    print()
    print(f"Done. Created {created_dirs} dir(s), {created_files} file(s). "
          f"Skipped {skipped} existing item(s).")


# ─────────────────────────────────────────────
# 4.  Entry point
# ─────────────────────────────────────────────

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Allow overrides via CLI args
    root_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(script_dir, "../")
    structure_file = sys.argv[2] if len(sys.argv) > 2 else os.path.join(script_dir, "new_content_structure.txt")

    root_path = os.path.abspath(root_path)
    structure_file = os.path.abspath(structure_file)

    if not os.path.isdir(root_path):
        print(f"ERROR: root path does not exist: {root_path}")
        sys.exit(1)

    if not os.path.isfile(structure_file):
        print(f"ERROR: structure file not found: {structure_file}")
        sys.exit(1)

    print(f"Root path      : {root_path}")
    print(f"Structure file : {structure_file}")
    print()

    with open(structure_file, "r", encoding="utf-8") as f:
        content = f.read()

    parsed = parse_tree(content)
    paths = build_paths(parsed)

    if not paths:
        print("No items found in the structure file. Nothing to do.")
        sys.exit(0)

    print(f"Parsed {len(paths)} item(s) from the structure file:")
    print()
    apply_structure(root_path, paths)


if __name__ == "__main__":
    main()