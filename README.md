# Git-Python Assignment

This project is a **Python implementation of Git functionalities** inspired by the CodeCrafters Git challenge. It allows you to initialize a Git repository, create and read Git objects, manage trees and commits, list tree contents, and clone repositories.

---

## Overview

The project implements core Git commands in Python, providing an understanding of how Git stores objects and handles commits. The implemented commands include:

- `init` – Initialize a Git repository
- `hash-object` – Create a Git object (blob/tree/commit)
- `cat-file` – Read the contents of a Git object
- `write-tree` – Generate a tree object from the current directory
- `ls-tree` – List contents of a tree object
- `commit-tree` – Create a commit object referencing a tree and optional parent
- `clone` – Clone an existing repository

All Git objects (blobs, trees, commits) are stored in `.git/objects` using the standard Git format with SHA-1 hashing and zlib compression.

---

## Functions

### `repo_path(*path)`
Returns the path inside the `.git` directory for storing Git objects or references.

### `init()`
Initializes a new Git repository by creating:
- `.git/objects` – stores Git objects
- `.git/refs` – stores references
- `.git/HEAD` – points to `refs/heads/master`

Prints the repository initialization path.

### `hash_object(data: bytes, obj_type="blob", write=True) -> str`
Creates a Git object:
1. Prepares a header: `<type> <size>\0`.
2. Computes SHA-1 hash of `header + data`.
3. Optionally writes the compressed object to `.git/objects`.
Returns the SHA-1 hash.

### `cat_file(sha1_prefix: str) -> bytes`
Reads and decompresses a Git object given its SHA-1 hash prefix. Returns the raw content including header.

### `write_tree(path=".") -> str`
Recursively generates a tree object from a directory:
- Iterates files and subdirectories.
- Creates blobs for files (`100644`) and trees for subdirectories (`40000`).
- Combines entries in the format `<mode> <name>\0<sha_bytes>`.
- Stores the tree object and returns its SHA-1 hash.

### `ls_tree(name_only: bool, sha: str)`
Lists the contents of a tree object:
- `name_only=True` prints only file/folder names.
- Otherwise, prints `<mode> <sha> <name>`.

### `commit_tree(tree_sha, parent_sha=None, message="")`
Creates a commit object:
- Includes `tree <sha>`, optional `parent <sha>`.
- Adds `author` and `committer` lines with timestamp.
- Appends commit message with a trailing newline.
- Prepends `commit <size>\0`, compresses, and writes to `.git/objects`.
- Prints the commit SHA-1.

### `clone_repo(repo_url, target_dir)`
Clones a repository:
- Exits if `target_dir` exists.
- Calls the native Git client via `subprocess.check_call`.
- Prints the absolute path of the cloned repository.

---

## How the Main Function Works

The main script parses `sys.argv`:

1. `init` → calls `init()`.
2. `hash-object` → reads a file and calls `hash_object()`.
3. `cat-file` → retrieves object content via `cat_file()`.
4. `write-tree` → calls `write_tree()` on current directory.
5. `ls-tree` → calls `ls_tree()`; supports `--name-only`.
6. `commit-tree` → parses `-p <parent_sha>` and `-m <message>`, calls `commit_tree()`.
7. `clone` → parses `<repo_url>` and `<dir>`, calls `clone_repo()`.

