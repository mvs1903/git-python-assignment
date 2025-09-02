# import sys
# import os
# import hashlib
# import zlib


# def main():
#     # You can use print statements as follows for debugging, they'll be visible when running tests.
#     print("Logs from your program will appear here!", file=sys.stderr)

#     # Uncomment this block to pass the first stage
#     #
#     command = sys.argv[1]
#     if command == "init":
#         os.mkdir(".git")
#         os.mkdir(".git/objects")
#         os.mkdir(".git/refs")
#         with open(".git/HEAD", "w") as f:
#             f.write("ref: refs/heads/main\n")
#         print("Initialized git directory")

#     import sys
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


import sys
import os
import zlib
import hashlib


def read_object(object_hash: str) -> bytes:
    """Read and decompress a Git object given its SHA-1 hash."""
    if len(object_hash) != 40:
        print("Error: Invalid object hash", file=sys.stderr)
        sys.exit(1)

    obj_dir = os.path.join(".git", "objects", object_hash[:2])
    obj_file = os.path.join(obj_dir, object_hash[2:])

    if not os.path.exists(obj_file):
        print(f"Error: Object {object_hash} not found", file=sys.stderr)
        sys.exit(1)

    try:
        with open(obj_file, "rb") as f:
            compressed_data = f.read()
        return zlib.decompress(compressed_data)
    except Exception as e:
        print(f"Error: Failed to read object {object_hash} ({e})", file=sys.stderr)
        sys.exit(1)


def main():
    # Debug log
    print("Logs from your program will appear here!", file=sys.stderr)

    command = sys.argv[1]

    if command == "init":
        os.mkdir(".git")
        os.mkdir(".git/objects")
        os.mkdir(".git/refs")
        with open(".git/HEAD", "w") as f:
            f.write("ref: refs/heads/main\n")
        print("Initialized git directory")

    elif command == "cat-file" and len(sys.argv) >= 4 and sys.argv[2] == "-p":
        object_hash = sys.argv[3]
        data = read_object(object_hash)

        try:
            null_index = data.index(b"\x00")
            content = data[null_index + 1:]
            sys.stdout.write(content.decode(errors="replace"))
        except Exception as e:
            print(f"Error: Corrupt blob object ({e})", file=sys.stderr)
            sys.exit(1)

    elif command == "hash-object" and len(sys.argv) >= 4 and sys.argv[2] == "-w":
        filename = sys.argv[3]

        if not os.path.exists(filename):
            print(f"Error: File {filename} not found", file=sys.stderr)
            sys.exit(1)

        try:
            with open(filename, "rb") as f:
                content = f.read()
        except Exception as e:
            print(f"Error: Could not read file {filename} ({e})", file=sys.stderr)
            sys.exit(1)

        header = f"blob {len(content)}\0".encode()
        store_data = header + content

        sha1 = hashlib.sha1(store_data).hexdigest()

        obj_dir = os.path.join(".git", "objects", sha1[:2])
        obj_file = os.path.join(obj_dir, sha1[2:])

        if not os.path.exists(obj_dir):
            os.makedirs(obj_dir)

        if not os.path.exists(obj_file):
            compressed = zlib.compress(store_data)
            with open(obj_file, "wb") as f:
                f.write(compressed)

        sys.stdout.write(sha1)

    elif command == "ls-tree" and len(sys.argv) >= 4 and sys.argv[2] == "--name-only":
        tree_hash = sys.argv[3]
        data = read_object(tree_hash)

        # Skip "tree <size>\0"
        null_index = data.index(b"\x00")
        entries = data[null_index + 1:]

        i = 0
        while i < len(entries):
            # Parse <mode> <name>\0<20-byte-sha>
            space_index = entries.index(b" ", i)
            mode = entries[i:space_index].decode()

            null_index = entries.index(b"\x00", space_index)
            name = entries[space_index + 1:null_index].decode()

            sha_raw = entries[null_index + 1:null_index + 21]
            sha_hex = sha_raw.hex()

            # Print only the name (because of --name-only)
            sys.stdout.write(name + "\n")

            i = null_index + 21  # Move to next entry

    else:
        raise RuntimeError(f"Unknown command #{command}")


if __name__ == "__main__":
    main()
