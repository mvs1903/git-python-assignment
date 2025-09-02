import hashlib
import os
import sys
import zlib

GIT_DIR = ".git"


def get_git_dir():
    if not os.path.isdir(GIT_DIR):
        raise RuntimeError("Not a git repository (no .git directory found)")
    return GIT_DIR


def hash_object(data, obj_type="blob", write=True):
    """Create a git object (blob/tree)."""
    header = f"{obj_type} {len(data)}\0".encode()
    full_data = header + data
    sha1 = hashlib.sha1(full_data).hexdigest()

    if write:
        git_dir = get_git_dir()
        obj_dir = os.path.join(git_dir, "objects", sha1[:2])
        obj_path = os.path.join(obj_dir, sha1[2:])
        if not os.path.exists(obj_path):
            os.makedirs(obj_dir, exist_ok=True)
            with open(obj_path, "wb") as f:
                f.write(zlib.compress(full_data))
    return sha1


def write_tree(directory="."):
    """Write a tree object from the given directory."""
    entries = []

    for entry in sorted(os.listdir(directory)):
        if entry == ".git":
            continue

        path = os.path.join(directory, entry)

        if os.path.isfile(path):
            # Regular file → blob
            with open(path, "rb") as f:
                data = f.read()
            sha1 = hash_object(data, "blob", write=True)
            mode = "100644"  # regular non-executable file
            entries.append((mode, entry, bytes.fromhex(sha1)))

        elif os.path.isdir(path):
            # Directory → recurse into subtree
            sha1 = write_tree(path)
            mode = "40000"  # tree (directory)
            entries.append((mode, entry, bytes.fromhex(sha1)))

    # Build tree object
    tree_data = b""
    for mode, name, sha1_bin in entries:
        tree_data += f"{mode} {name}\0".encode() + sha1_bin

    return hash_object(tree_data, "tree", write=True)


def main():
    if len(sys.argv) < 2:
        raise RuntimeError("Usage: python main.py <command> [args]")

    command = sys.argv[1]

    if command == "hash-object":
        if len(sys.argv) != 3:
            raise RuntimeError("Usage: python main.py hash-object <file>")
        filename = sys.argv[2]
        with open(filename, "rb") as f:
            data = f.read()
        sha1 = hash_object(data, "blob", write=True)
        print(sha1)

    elif command == "write-tree":
        sha1 = write_tree(".")
        print(sha1)

    else:
        raise RuntimeError(f"Unknown command {command}")


if __name__ == "__main__":
    main()
