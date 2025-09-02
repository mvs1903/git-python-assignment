import os
import sys
import zlib
import hashlib


def git_init():
    """Initialize an empty Git repository."""
    try:
        os.makedirs(".git/objects", exist_ok=True)
        os.makedirs(".git/refs", exist_ok=True)
        with open(".git/HEAD", "w") as f:
            f.write("ref: refs/heads/master\n")
        print("Initialized empty Git repository in ./.git")
    except Exception as e:
        print(f"Error initializing repository: {e}", file=sys.stderr)


def hash_object(filename, write=False):
    """Hash file contents and optionally write object to .git/objects."""
    try:
        with open(filename, "rb") as f:
            data = f.read()

        header = f"blob {len(data)}\0".encode()
        store = header + data
        sha1 = hashlib.sha1(store).hexdigest()

        if write:
            path = f".git/objects/{sha1[:2]}/{sha1[2:]}"
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(zlib.compress(store))

        print(sha1)
    except Exception as e:
        print(f"Error in hash-object: {e}", file=sys.stderr)


def cat_file(option, sha1):
    """Print the contents of a blob object."""
    try:
        path = f".git/objects/{sha1[:2]}/{sha1[2:]}"
        with open(path, "rb") as f:
            compressed = f.read()
        store = zlib.decompress(compressed)

        nul_index = store.index(b"\0")
        obj_type, _ = store[:nul_index].split(b" ")
        content = store[nul_index + 1:]

        if option == "-p":
            sys.stdout.buffer.write(content)
        else:
            print(f"Unsupported option: {option}", file=sys.stderr)
    except Exception as e:
        print(f"Error in cat-file: {e}", file=sys.stderr)


def ls_tree(option, sha1):
    """List tree object contents."""
    try:
        path = f".git/objects/{sha1[:2]}/{sha1[2:]}"
        with open(path, "rb") as f:
            compressed = f.read()
        store = zlib.decompress(compressed)

        nul_index = store.index(b"\0")
        obj_type, _ = store[:nul_index].split(b" ")
        if obj_type != b"tree":
            raise RuntimeError("Object is not a tree")

        content = store[nul_index + 1:]

        i = 0
        while i < len(content):
            mode_end = content.find(b" ", i)
            mode = content[i:mode_end].decode()
            name_end = content.find(b"\0", mode_end)
            name = content[mode_end + 1:name_end].decode()
            sha = content[name_end + 1:name_end + 21]

            if option == "--name-only":
                print(name)
            else:
                print(f"{mode} {sha.hex()}\t{name}")

            i = name_end + 21
    except Exception as e:
        print(f"Error in ls-tree: {e}", file=sys.stderr)


def main():
    if len(sys.argv) < 2:
        print("Usage: git <command> [<args>]")
        sys.exit(1)

    command = sys.argv[1]

    if command == "init":
        git_init()
    elif command == "hash-object":
        if len(sys.argv) < 3:
            print("Usage: hash-object [-w] <file>")
            sys.exit(1)
        if sys.argv[2] == "-w":
            hash_object(sys.argv[3], write=True)
        else:
            hash_object(sys.argv[2])
    elif command == "cat-file":
        if len(sys.argv) != 4:
            print("Usage: cat-file -p <sha1>")
            sys.exit(1)
        cat_file(sys.argv[2], sys.argv[3])
    elif command == "ls-tree":
        if len(sys.argv) != 4:
            print("Usage: ls-tree --name-only <sha1>")
            sys.exit(1)
        ls_tree(sys.argv[2], sys.argv[3])
    else:
        raise RuntimeError(f"Unknown command {command}")


if __name__ == "__main__":
    main()
