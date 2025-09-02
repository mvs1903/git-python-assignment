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
    for entry in sorted(os.listdir(path)):  # sort for deterministic order
        if entry == ".git":
            continue
        full_path = os.path.join(path, entry)

        if os.path.isfile(full_path):
            with open(full_path, "rb") as f:
                data = f.read()
            sha1 = hash_object(data, "blob", write=True)

            # Mode: use "100644" for normal files
            mode = b"100644"  
            entry_data = mode + b" " + entry.encode() + b"\0" + bytes.fromhex(sha1)
            entries.append(entry_data)

        elif os.path.isdir(full_path):
            # Recurse into subdir → write a tree
            sha1 = write_tree(full_path)
            mode = b"40000"
            entry_data = mode + b" " + entry.encode() + b"\0" + bytes.fromhex(sha1)
            entries.append(entry_data)

    body = b"".join(entries)
    header = f"tree {len(body)}\0".encode()
    store = header + body

    return hash_object(body, "tree", write=True)

def ls_tree(args):
    import zlib

    object_hash = args[0]
    obj_path = f".git/objects/{object_hash[:2]}/{object_hash[2:]}"
    with open(obj_path, "rb") as f:
        compressed_data = f.read()

    data = zlib.decompress(compressed_data)

    # Git objects are stored as: "tree <size>\0<entries>"
    _, content = data.split(b'\x00', 1)

    # Each entry in a tree is: "<mode> <filename>\0<20-byte SHA1>"
    i = 0
    while i < len(content):
        # Read mode until space
        j = content.find(b' ', i)
        mode = content[i:j].decode()
        i = j + 1

        # Read filename until \0
        j = content.find(b'\x00', i)
        filename = content[i:j].decode()
        i = j + 1

        # Read 20-byte SHA1 binary
        sha_bin = content[i:i+20]
        i += 20

        # Convert binary sha to hex
        sha1 = sha_bin.hex()

        # For `--name-only`, just print filename
        if "--name-only" in args:
            print(filename)
        else:
            print(f"{mode} {sha1}\t{filename}")


def main():
    if len(sys.argv) < 2:
        raise RuntimeError("No command provided")

    command = sys.argv[1]

    if command == "init":
        init_repo()
    elif command == "cat-file":
        cat_file(sys.argv[2:])
    elif command == "hash-object":
        hash_object(sys.argv[2:])
    elif command == "ls-tree":
        ls_tree(sys.argv[2:])
    else:
        raise RuntimeError(f"Unknown command {command}")



if __name__ == "__main__":
    main()