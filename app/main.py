import os
import sys
import hashlib

def get_git_dir():
    git_dir = os.path.join(os.getcwd(), ".git")
    if not os.path.isdir(git_dir):
        raise RuntimeError("Not a git repository (no .git directory found)")
    return git_dir

def init():
    git_dir = os.path.join(os.getcwd(), ".git")
    if os.path.exists(git_dir):
        print("Reinitialized existing Git repository in", git_dir)
        return

    os.makedirs(os.path.join(git_dir, "objects"), exist_ok=True)
    os.makedirs(os.path.join(git_dir, "refs"), exist_ok=True)

    with open(os.path.join(git_dir, "HEAD"), "w") as f:
        f.write("ref: refs/heads/master\n")

    print("Initialized empty Git repository in", git_dir)

def hash_object(data, obj_type="blob", write=False):
    header = f"{obj_type} {len(data)}\0".encode()
    store = header + data
    sha1 = hashlib.sha1(store).hexdigest()

    if write:
        git_dir = get_git_dir()
        obj_dir = os.path.join(git_dir, "objects", sha1[:2])
        obj_path = os.path.join(obj_dir, sha1[2:])
        if not os.path.exists(obj_dir):
            os.makedirs(obj_dir)
        if not os.path.exists(obj_path):
            import zlib
            with open(obj_path, "wb") as f:
                f.write(zlib.compress(store))
    return sha1

def write_tree(path="."):
    entries = []
    for entry in os.listdir(path):
        if entry == ".git":
            continue
        full_path = os.path.join(path, entry)
        if os.path.isfile(full_path):
            with open(full_path, "rb") as f:
                data = f.read()
            sha1 = hash_object(data, "blob", write=True)
            entries.append(f"100644 {entry}\0{bytes.fromhex(sha1)}")
    tree_data = "".join(entries).encode()
    return hash_object(tree_data, "tree", write=True)

def main():
    args = sys.argv[1:]
    if not args:
        print("Usage: your_program <command>")
        sys.exit(1)

    command = args[0]

    if command == "init":
        init()
    elif command == "hash-object":
        if len(args) < 2:
            print("Usage: your_program hash-object <file>")
            sys.exit(1)
        filename = args[1]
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
