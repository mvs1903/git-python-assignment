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


def write_tree():
    """Write a tree object for the current directory."""
    entries = []

    for fname in sorted(os.listdir(".")):
        if fname == GIT_DIR:
            continue

        if os.path.isdir(fname):
            # skip directories for now (can be extended later)
            continue

        # hash file as blob
        with open(fname, "rb") as f:
            data = f.read()

        header = f"blob {len(data)}\0".encode()
        store = header + data
        sha1 = hashlib.sha1(store).hexdigest()

        # save blob if not already saved
        obj_dir = os.path.join(GIT_DIR, "objects", sha1[:2])
        obj_path = os.path.join(obj_dir, sha1[2:])
        os.makedirs(obj_dir, exist_ok=True)
        if not os.path.exists(obj_path):
            with open(obj_path, "wb") as f:
                f.write(zlib.compress(store))

        mode = "100644"  # regular file mode
        entries.append(f"{mode} {fname}\0".encode() + bytes.fromhex(sha1))

    # build tree object
    tree_data = b"".join(entries)
    header = f"tree {len(tree_data)}\0".encode()
    store = header + tree_data
    sha1 = hashlib.sha1(store).hexdigest()

    # save tree object
    obj_dir = os.path.join(GIT_DIR, "objects", sha1[:2])
    obj_path = os.path.join(obj_dir, sha1[2:])
    os.makedirs(obj_dir, exist_ok=True)
    if not os.path.exists(obj_path):
        with open(obj_path, "wb") as f:
            f.write(zlib.compress(store))

    print(sha1)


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
