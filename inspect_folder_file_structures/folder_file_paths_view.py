import os
import pathspec

IGNORE_LIST = {
    "node_modules",
    ".git", 
}


def load_gitignore(root_path):
    gitignore_path = os.path.join(root_path, ".gitignore")

    if not os.path.exists(gitignore_path):
        return None

    with open(gitignore_path, "r") as f:
        lines = f.readlines()

    return pathspec.PathSpec.from_lines("gitwildmatch", lines)


def is_ignored(spec, path, name):
    # Custom ignores
    if name in IGNORE_LIST:
        return True

    # Gitignore ignores
    if spec and spec.match_file(path):
        return True

    return False


def generate_tree(root_path, spec=None, prefix=""):
    entries = sorted(os.listdir(root_path))

    # Remove ignored entries first
    entries = [
        e for e in entries
        if not is_ignored(
            spec,
            os.path.relpath(os.path.join(root_path, e), start=root_root),
            e
        )
    ]

    for i, name in enumerate(entries):
        full_path = os.path.join(root_path, name)

        connector = "├── " if i < len(entries) - 1 else "└── "
        print(prefix + connector + name)

        if os.path.isdir(full_path):
            extension = "│   " if i < len(entries) - 1 else "    "
            generate_tree(full_path, spec, prefix + extension)


root_root = "../"
spec = load_gitignore(root_root)

print(os.path.basename(os.path.abspath(root_root)))
generate_tree(root_root, spec)