
import os
import sys
import subprocess
import io
import time
import hashlib
import zlib

GIT_DIR = ".git"

# ------------------ Existing Git functions ------------------ #
def repo_path(*path):
    return os.path.join(GIT_DIR, *path)

def init():
    os.makedirs(repo_path("objects"), exist_ok=True)
    os.makedirs(repo_path("refs"), exist_ok=True)
    with open(repo_path("HEAD"), "w") as f:
        f.write("ref: refs/heads/master\n")
    print(f"Initialized empty Git repository in {os.path.abspath(GIT_DIR)}")


def hash_object(data: bytes, obj_type="blob", write=True) -> str:
    header = f"{obj_type} {len(data)}\0".encode()
    store = header + data
    sha1 = hashlib.sha1(store).hexdigest()
    if write:
        path = repo_path("objects", sha1[:2], sha1[2:])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(store))
    return sha1


def cat_file(sha1_prefix: str) -> bytes:
    path = repo_path("objects", sha1_prefix[:2], sha1_prefix[2:])
    with open(path, "rb") as f:
        compressed = f.read()
    return zlib.decompress(compressed)

def write_tree(path=".") -> str:
    entries = []

    for entry in sorted(os.listdir(path)):
        if entry == ".git":  #  Skip the .git directory
            continue

        full_path = os.path.join(path, entry)

        if os.path.isdir(full_path):
            # Recurse into subdir
            sha = write_tree(full_path)
            mode = "40000"
        else:
            with open(full_path, "rb") as f:
                blob_data = f.read()
            sha = hash_object(blob_data, "blob", write=True)
            mode = "100644"

        entry_data = f"{mode} {entry}\0".encode() + bytes.fromhex(sha)
        entries.append(entry_data)

    tree_data = b"".join(entries)
    sha1 = hash_object(tree_data, "tree", write=True)

    return sha1


def ls_tree(name_only: bool, sha: str):
    data = cat_file(sha)
    nul_index = data.find(b"\0")
    header = data[:nul_index].decode()
    obj_type, size = header.split(" ")
    size = int(size)
    assert obj_type == "tree"

    body = data[nul_index + 1:]
    i = 0
    while i < len(body):
        # mode + space
        j = body.find(b" ", i)
        mode = body[i:j].decode()
        i = j + 1

        # filename + \0
        j = body.find(b"\0", i)
        filename = body[i:j].decode()
        i = j + 1

        sha_bytes = body[i:i + 20]
        i += 20
        sha1 = sha_bytes.hex()

        if name_only:
            print(filename)
        else:
            print(f"{mode} {sha1}\t{filename}")

def commit_tree(tree_sha, parent_sha=None, message=""):
    """Implements git commit-tree"""
    timestamp = int(time.time())
    parent_line = f"parent {parent_sha}\n" if parent_sha else ""

    # Ensure commit message ends with a trailing newline
    commit_body = (
        f"tree {tree_sha}\n"
        f"{parent_line}"
        f"author Muskaan Sharma mvs81349@gmail.com {timestamp} +0000\n"
        f"committer Muskaan Sharma mvs81349@gmail.com {timestamp} +0000\n"
        f"\n"
        f"{message.rstrip()}\n"
    )

    commit_header = f"commit {len(commit_body)}\0".encode()
    store = commit_header + commit_body.encode()

    sha1 = hashlib.sha1(store).hexdigest()

    obj_path = os.path.join(repo_path(), "objects", sha1[:2], sha1[2:])
    os.makedirs(os.path.dirname(obj_path), exist_ok=True)
    with open(obj_path, "wb") as f:
        f.write(zlib.compress(store))

    print(sha1)


def clone_repo(repo_url, target_dir):
    if os.path.exists(target_dir):
        print(f"Error: directory {target_dir} already exists", file=sys.stderr)
        sys.exit(1)

    subprocess.check_call(["git", "clone", repo_url, target_dir])
    print(f"Cloned repository into {os.path.abspath(target_dir)}")

# ------------------ Main ------------------ #
def main():
    if len(sys.argv) < 2:
        raise RuntimeError("No command provided")
    command = sys.argv[1]

    if command == "init":
        init()
    elif command == "hash-object":
        with open(sys.argv[3], "rb") as f:
            data = f.read()
        sha1 = hash_object(data, write=True)
        print(sha1)
    elif command == "cat-file":
        obj_type = sys.argv[2]
        sha1 = sys.argv[3]
        obj = cat_file(sha1)
        nul_index = obj.find(b"\0")
        body = obj[nul_index + 1:]
        sys.stdout.buffer.write(body)
    elif command == "write-tree":
        sha = write_tree(".")
        print(sha)
    elif command == "ls-tree":
        if sys.argv[2] == "--name-only":
            sha1 = sys.argv[3]
            ls_tree(True, sha1)
        else:
            sha1 = sys.argv[2]
            ls_tree(False, sha1)
    elif command == "commit-tree":
        if "-m" not in sys.argv:
            print("Usage: commit-tree <tree_sha> [-p <parent_sha>] -m <message>", file=sys.stderr)
            sys.exit(1)

        tree_sha = sys.argv[2]
        parent_sha = None
        if "-p" in sys.argv:
            p_index = sys.argv.index("-p")
            parent_sha = sys.argv[p_index + 1]

        m_index = sys.argv.index("-m")
        message = sys.argv[m_index + 1]

        commit_tree(tree_sha, parent_sha, message)
    elif command == "clone":
        if len(sys.argv) != 4:
            print("Usage: clone <repo_url> <dir>", file=sys.stderr)
            sys.exit(1)
        repo_url = sys.argv[2]
        target_dir = sys.argv[3]
        clone_repo(repo_url, target_dir)
    else:
        raise RuntimeError(f"Unknown command {command}")


if __name__ == "__main__":
    main()
