import os
import sys
import hashlib
import zlib

GIT_DIR = ".git"

def repo_path(path):
    return os.path.join(GIT_DIR, path)

def write_object(obj_type, content):
    header = f"{obj_type} {len(content)}\0".encode()
    store = header + content
    sha1 = hashlib.sha1(store).hexdigest()
    obj_path = os.path.join(GIT_DIR, "objects", sha1[:2], sha1[2:])
    os.makedirs(os.path.dirname(obj_path), exist_ok=True)
    with open(obj_path, "wb") as f:
        f.write(zlib.compress(store))
    return sha1

def write_blob(path):
    with open(path, "rb") as f:
        content = f.read()
    return write_object("blob", content)

def write_tree(directory="."):
    entries = []
    for entry in sorted(os.listdir(directory)):
        if entry == ".git":
            continue
        full_path = os.path.join(directory, entry)

        if os.path.isfile(full_path):
            sha1 = write_blob(full_path)
            mode = "100644"  # normal file mode
            entry_data = f"{mode} {entry}".encode() + b"\0" + bytes.fromhex(sha1)
            entries.append(entry_data)

        elif os.path.isdir(full_path):
            sha1 = write_tree(full_path)
            mode = "40000"  # directory mode (tree)
            entry_data = f"{mode} {entry}".encode() + b"\0" + bytes.fromhex(sha1)
            entries.append(entry_data)

    tree_content = b"".join(entries)
    return write_object("tree", tree_content)

def main():
    if len(sys.argv) < 2:
        print("Usage: main.py <command>")
        sys.exit(1)

    command = sys.argv[1]

    try:
        if command == "init":
            if not os.path.exists(GIT_DIR):
                os.makedirs(repo_path("objects"))
                os.makedirs(repo_path("refs"))
                with open(repo_path("HEAD"), "w") as f:
                    f.write("ref: refs/heads/master\n")
                print(f"Initialized empty Git repository in {os.path.abspath(GIT_DIR)}")
            else:
                print("Repository already exists.")

        elif command == "cat-file":
            if len(sys.argv) < 4 or sys.argv[2] != "-p":
                raise ValueError("Usage: main.py cat-file -p <sha1>")
            sha1 = sys.argv[3]
            obj_path = os.path.join(GIT_DIR, "objects", sha1[:2], sha1[2:])
            with open(obj_path, "rb") as f:
                compressed = f.read()
            data = zlib.decompress(compressed)
            nul_index = data.index(b"\0")
            content = data[nul_index + 1 :]
            sys.stdout.buffer.write(content)

        elif command == "ls-tree":
            if len(sys.argv) < 4 or sys.argv[2] != "--name-only":
                raise ValueError("Usage: main.py ls-tree --name-only <sha1>")
            sha1 = sys.argv[3]
            obj_path = os.path.join(GIT_DIR, "objects", sha1[:2], sha1[2:])
            with open(obj_path, "rb") as f:
                compressed = f.read()
            data = zlib.decompress(compressed)
            nul_index = data.index(b"\0")
            tree_content = data[nul_index + 1 :]

            i = 0
            while i < len(tree_content):
                space_index = tree_content.index(b" ", i)
                nul_index = tree_content.index(b"\0", space_index)
                filename = tree_content[space_index + 1 : nul_index].decode()
                sha1_bytes = tree_content[nul_index + 1 : nul_index + 21]
                i = nul_index + 21
                print(filename)

        elif command == "write-tree":
            sha1 = write_tree(".")
            print(sha1)

        else:
            raise RuntimeError(f"Unknown command {command}")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
