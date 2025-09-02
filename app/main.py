import os
import sys
import hashlib
import zlib

GIT_DIR = ".git"


def init_repo():
    """Initialize a new git repository structure."""
    if os.path.exists(GIT_DIR):
        print("Reinitialized existing Git repository in", os.path.abspath(GIT_DIR))
        return

    os.makedirs(os.path.join(GIT_DIR, "objects"), exist_ok=True)
    os.makedirs(os.path.join(GIT_DIR, "refs"), exist_ok=True)

    head_file = os.path.join(GIT_DIR, "HEAD")
    with open(head_file, "w") as f:
        f.write("ref: refs/heads/master\n")

    print("Initialized empty Git repository in", os.path.abspath(GIT_DIR))


def hash_object(filepath):
    """Store a blob object for the given file and return its SHA-1 hash."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File '{filepath}' not found")

    with open(filepath, "rb") as f:
        data = f.read()

    header = f"blob {len(data)}\0".encode()
    store = header + data
    sha1 = hashlib.sha1(store).hexdigest()

    # store compressed object
    obj_dir = os.path.join(GIT_DIR, "objects", sha1[:2])
    obj_path = os.path.join(obj_dir, sha1[2:])
    os.makedirs(obj_dir, exist_ok=True)

    if not os.path.exists(obj_path):
        with open(obj_path, "wb") as f:
            f.write(zlib.compress(store))

    print(sha1)

GIT_DIR = ".git"  # adjust if needed


def store_object(data: bytes, obj_type: str) -> str:
    """Store a git object and return its SHA1 hash."""
    header = f"{obj_type} {len(data)}\0".encode()
    full_data = header + data
    sha = hashlib.sha1(full_data).hexdigest()

    # Git stores objects compressed under .git/objects/xx/yyyy...
    obj_path = os.path.join(GIT_DIR, "objects", sha[:2], sha[2:])
    os.makedirs(os.path.dirname(obj_path), exist_ok=True)

    if not os.path.exists(obj_path):
        with open(obj_path, "wb") as f:
            f.write(zlib.compress(full_data))

    return sha


def hash_blob(path: str) -> str:
    """Create a blob object for a file."""
    with open(path, "rb") as f:
        content = f.read()
    return store_object(content, "blob")


def write_tree(dir_path=".") -> str:
    """Recursively write a tree object for the given directory."""
    entries = []

    for entry in sorted(os.listdir(dir_path)):
        if entry == GIT_DIR.strip("./"):  # skip .git
            continue

        path = os.path.join(dir_path, entry)

        if os.path.isdir(path):
            sha = write_tree(path)  # recurse into subdir
            mode = "40000"
        else:
            sha = hash_blob(path)
            mode = "100644"  # regular non-executable file

        entry_header = f"{mode} {entry}\0".encode()
        entry = entry_header + bytes.fromhex(sha)
        entries.append(entry)

    tree_data = b"".join(entries)
    return store_object(tree_data, "tree")

def main():
    if len(sys.argv) < 2:
        print("Usage: main.py <command> [args...]")
        sys.exit(1)

    command = sys.argv[1]

    try:
        if command == "init":
            init_repo()
        elif command == "hash-object":
            if len(sys.argv) < 3:
                raise ValueError("hash-object requires a filename argument")
            hash_object(sys.argv[2])
        elif command == "write-tree":
            write_tree()
        else:
            raise RuntimeError(f"Unknown command {command}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
