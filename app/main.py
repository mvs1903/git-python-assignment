# import sys
# import os
# import zlib
# import hashlib


# def main():
#     # Debug logs
#     print("Logs from your program will appear here!", file=sys.stderr)

#     command = sys.argv[1]

#     if command == "init":
#         os.mkdir(".git")
#         os.mkdir(".git/objects")
#         os.mkdir(".git/refs")
#         with open(".git/HEAD", "w") as f:
#             f.write("ref: refs/heads/main\n")
#         print("Initialized git directory")

#     elif command == "cat-file" and len(sys.argv) >= 4 and sys.argv[2] == "-p":
#         object_hash = sys.argv[3]

#         if len(object_hash) != 40:
#             print("Error: Invalid object hash", file=sys.stderr)
#             sys.exit(1)

#         obj_dir = os.path.join(".git", "objects", object_hash[:2])
#         obj_file = os.path.join(obj_dir, object_hash[2:])

#         if not os.path.exists(obj_file):
#             print(f"Error: Object {object_hash} not found", file=sys.stderr)
#             sys.exit(1)

#         try:
#             with open(obj_file, "rb") as f:
#                 compressed_data = f.read()
#             data = zlib.decompress(compressed_data)
#         except Exception as e:
#             print(f"Error: Failed to read object {object_hash} ({e})", file=sys.stderr)
#             sys.exit(1)

#         try:
#             null_index = data.index(b"\x00")
#             content = data[null_index + 1:]
#             sys.stdout.write(content.decode(errors="replace"))
#         except Exception as e:
#             print(f"Error: Corrupt blob object ({e})", file=sys.stderr)
#             sys.exit(1)

#     elif command == "hash-object" and len(sys.argv) >= 4 and sys.argv[2] == "-w":
#         filename = sys.argv[3]

#         if not os.path.exists(filename):
#             print(f"Error: File {filename} not found", file=sys.stderr)
#             sys.exit(1)

#         try:
#             with open(filename, "rb") as f:
#                 content = f.read()
#         except Exception as e:
#             print(f"Error: Could not read file {filename} ({e})", file=sys.stderr)
#             sys.exit(1)

#         # Build blob data: "blob <size>\0<content>"
#         header = f"blob {len(content)}\0".encode()
#         store_data = header + content

#         # Compute SHA-1
#         sha1 = hashlib.sha1(store_data).hexdigest()

#         # Write compressed object into .git/objects/
#         obj_dir = os.path.join(".git", "objects", sha1[:2])
#         obj_file = os.path.join(obj_dir, sha1[2:])

#         if not os.path.exists(obj_dir):
#             os.makedirs(obj_dir)

#         if not os.path.exists(obj_file):
#             compressed = zlib.compress(store_data)
#             with open(obj_file, "wb") as f:
#                 f.write(compressed)

#         # Print the SHA-1 hash
#         sys.stdout.write(sha1)
    
#     else:
#         raise RuntimeError(f"Unknown command #{command}")


# if __name__ == "__main__":
#     main()






import os
import sys
import zlib
import hashlib
from pathlib import Path

GIT_DIR = ".git"


def repo_path(*path):
    """Return path under .git directory."""
    return os.path.join(GIT_DIR, *path)


def object_write(data, obj_type, write=True):
    """Write a Git object and return its SHA1."""
    header = f"{obj_type} {len(data)}\0".encode()
    full_data = header + data
    sha1 = hashlib.sha1(full_data).hexdigest()
    if write:
        obj_path = repo_path("objects", sha1[:2], sha1[2:])
        if not os.path.exists(os.path.dirname(obj_path)):
            os.makedirs(os.path.dirname(obj_path), exist_ok=True)
        with open(obj_path, "wb") as f:
            f.write(zlib.compress(full_data))
    return sha1


def object_read(sha1):
    """Read a Git object and return (type, data)."""
    obj_path = repo_path("objects", sha1[:2], sha1[2:])
    with open(obj_path, "rb") as f:
        compressed = f.read()
    full_data = zlib.decompress(compressed)
    nul = full_data.index(b"\0")
    header = full_data[:nul]
    obj_type, size = header.decode().split(" ")
    size = int(size)
    data = full_data[nul + 1 :]
    assert size == len(data), "Malformed object"
    return obj_type, data


def cmd_hash_object(file_path):
    """Implement git hash-object -w <file>"""
    with open(file_path, "rb") as f:
        data = f.read()
    sha1 = object_write(data, "blob", write=True)
    print(sha1)


def cmd_cat_file(sha1):
    """Implement git cat-file -p <sha1>"""
    obj_type, data = object_read(sha1)
    if obj_type == "blob":
        sys.stdout.buffer.write(data)
    elif obj_type == "tree":
        i = 0
        while i < len(data):
            mode_end = data.find(b" ", i)
            mode = data[i:mode_end].decode()
            name_end = data.find(b"\0", mode_end)
            name = data[mode_end + 1 : name_end].decode()
            sha = data[name_end + 1 : name_end + 21]
            sha_hex = sha.hex()
            print(f"{mode} {sha_hex}\t{name}")
            i = name_end + 21
    else:
        print(f"Unknown type {obj_type}")


def cmd_ls_tree(sha1):
    """Implement git ls-tree <sha1>"""
    obj_type, data = object_read(sha1)
    if obj_type != "tree":
        raise RuntimeError(f"Object {sha1} is not a tree")
    i = 0
    while i < len(data):
        mode_end = data.find(b" ", i)
        mode = data[i:mode_end].decode()
        name_end = data.find(b"\0", mode_end)
        name = data[mode_end + 1 : name_end].decode()
        sha = data[name_end + 1 : name_end + 21]
        sha_hex = sha.hex()
        obj_type, _ = object_read(sha_hex)
        print(f"{mode} {obj_type} {sha_hex}\t{name}")
        i = name_end + 21


def write_tree(dir_path="."):
    """Recursively write tree objects for the given directory."""
    entries = []
    for entry in sorted(os.listdir(dir_path)):
        if entry == GIT_DIR:
            continue
        full_path = os.path.join(dir_path, entry)
        if os.path.isfile(full_path):
            # Blob
            with open(full_path, "rb") as f:
                data = f.read()
            sha1 = object_write(data, "blob", write=True)
            mode = "100644"  # regular file
            entry_data = f"{mode} {entry}".encode() + b"\0" + bytes.fromhex(sha1)
            entries.append(entry_data)
        elif os.path.isdir(full_path):
            # Subdirectory -> tree
            sha1 = write_tree(full_path)
            mode = "40000"  # tree
            entry_data = f"{mode} {entry}".encode() + b"\0" + bytes.fromhex(sha1)
            entries.append(entry_data)

    tree_data = b"".join(entries)
    return object_write(tree_data, "tree", write=True)


def cmd_write_tree():
    """Implement git write-tree"""
    sha1 = write_tree(".")
    print(sha1)


def main():
    if len(sys.argv) < 2:
        raise RuntimeError("No command provided")

    command = sys.argv[1]

    if command == "hash-object":
        cmd_hash_object(sys.argv[3])
    elif command == "cat-file":
        cmd_cat_file(sys.argv[3])
    elif command == "ls-tree":
        cmd_ls_tree(sys.argv[2])
    elif command == "write-tree":
        cmd_write_tree()
    else:
        raise RuntimeError(f"Unknown command #{command}")


if __name__ == "__main__":
    main()
