import sys
import os
import hashlib
import zlib


def main():
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    # Uncomment this block to pass the first stage
    #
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

        # Validate SHA-1 hash length (40 chars expected)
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
            data = zlib.decompress(compressed_data)
        except Exception as e:
            print(f"Error: Failed to read object {object_hash} ({e})", file=sys.stderr)
            sys.exit(1)

        try:
            # Data format: "blob <size>\0<content>"
            null_index = data.index(b"\x00")
            content = data[null_index + 1:]
            # Print raw blob content, no extra newline
            sys.stdout.write(content.decode(errors="replace"))
        except Exception as e:
            print(f"Error: Corrupt blob object ({e})", file=sys.stderr)
            sys.exit(1)

    
    else:
        raise RuntimeError(f"Unknown command #{command}")


if __name__ == "__main__":
    main()
