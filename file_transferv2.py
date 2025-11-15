import os
import shutil
import msvcrt
import sys
import time
from tqdm import tqdm

BUFFER_SIZE = 16 * 1024 * 1024  # 16MB chunk size


def wait_or_exit(prompt):
    """Prompt user and allow ESC to exit."""
    print(prompt, end="", flush=True)
    buffer = ""

    while True:
        key = msvcrt.getwch()

        if key == '\x1b':  # ESC
            print("\nExiting...")
            sys.exit(0)

        if key == '\r':  # ENTER
            print("")
            return buffer.strip()

        if key == '\x08' and buffer:  # BACKSPACE
            buffer = buffer[:-1]
            print("\b \b", end="", flush=True)
            continue

        if key.isprintable():
            buffer += key
            print(key, end="", flush=True)


def readable_size(size):
    """Convert bytes to human-readable."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} PB"


def copy_file_with_progress(src, dst, stats):
    """Copy a file with a progress bar and timing."""
    if os.path.exists(dst):
        print(f"[SKIP] File exists: {dst}")
        return

    file_size = os.path.getsize(src)
    start_time = time.time()

    # Progress bar
    with open(src, "rb") as fsrc, open(dst, "wb") as fdst, tqdm(
        total=file_size,
        unit="B",
        unit_scale=True,
        unit_divisor=1024,
        desc=f"Copying {os.path.basename(src)}",
        miniters=1,
    ) as bar:

        while True:
            chunk = fsrc.read(BUFFER_SIZE)
            if not chunk:
                break
            fdst.write(chunk)
            bar.update(len(chunk))

    # Copy metadata
    shutil.copystat(src, dst)

    elapsed = time.time() - start_time
    speed_mb = (file_size / (1024 * 1024)) / elapsed

    # File-level stats
    print(f"[OK] Copied {readable_size(file_size)} in {elapsed:.2f}s ({speed_mb:.2f} MB/s)")

    # Update overall stats
    stats["files"] += 1
    stats["bytes"] += file_size
    stats["time"] += elapsed


def copy_folder_with_progress(src, dst):
    """Recursive folder copy with per-file progress bars."""
    stats = {"files": 0, "bytes": 0, "time": 0.0}

    for root, dirs, files in os.walk(src):
        relative = os.path.relpath(root, src)
        target_dir = os.path.join(dst, relative)
        os.makedirs(target_dir, exist_ok=True)

        for file in files:
            s_file = os.path.join(root, file)
            d_file = os.path.join(target_dir, file)
            copy_file_with_progress(s_file, d_file, stats)

    return stats

def clean_path(path):
    """Remove wrapping quotes from Windows paths."""
    path = path.strip()

    # Remove surrounding quotes if they exist
    if (path.startswith('"') and path.endswith('"')) or \
       (path.startswith("'") and path.endswith("'")):
        path = path[1:-1]

    return path

def resolve_destination_path(source, destination):
    """
    Determines whether the destination is:
    - a folder
    - a full file path
    - a rename request
    """

    destination = clean_path(destination)

    # If destination ends with slash → treat as directory
    if destination.endswith(("\\", "/")):
        return os.path.join(destination, os.path.basename(source))

    # If destination is an existing folder
    if os.path.isdir(destination):
        return os.path.join(destination, os.path.basename(source))

    # If destination has NO directory part → this is a rename request
    dirname = os.path.dirname(destination)

    if dirname == "":
        # Rename inside same folder as source
        return os.path.join(os.path.dirname(source), destination)

    # Otherwise: treat destination as a full file path (rename allowed)
    return destination



# --- INTERACTIVE LOOP ---
print("=== SAFE COPY TOOL v2 (with progress bars) ===")
print("Press ESC at any prompt to exit.\n")

while True:

    source = wait_or_exit("Enter SOURCE file or folder path: ")
    source = clean_path(source)
    source = os.path.abspath(source)

    if not os.path.exists(source):
        print("ERROR: Source does not exist.\n")
        continue

    destination = wait_or_exit("Enter DESTINATION path: ")
    destination = clean_path(destination)
    destination = os.path.abspath(destination)

    print("\nSource:      ", source)
    print("Destination: ", destination)

    confirm = wait_or_exit("Proceed with copying? (yes/no): ").lower()
    if confirm not in ("yes", "y"):
        print("Copy cancelled.\n")
        continue

    print("\nStarting copy...\n")
    global_start = time.time()

    # Perform the copy
    if os.path.isfile(source):
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        stats = {"files": 0, "bytes": 0, "time": 0}
        copy_file_with_progress(source, destination, stats)
    else:
        # Determine final destination (may include rename)
        destination = resolve_destination_path(source, destination)

        # Ensure the folder exists
        dest_folder = os.path.dirname(destination)
        os.makedirs(dest_folder, exist_ok=True)

        # Copy the file
        copy_file_with_progress(source, destination, stats)


    total_time = time.time() - global_start
    avg_speed = (stats["bytes"] / (1024 * 1024)) / total_time if total_time > 0 else 0

    # --- SUMMARY ---
    print("\n=== COPY SUMMARY ===")
    print(f"Files copied:   {stats['files']}")
    print(f"Total size:     {readable_size(stats['bytes'])}")
    print(f"Total time:     {total_time:.2f} seconds")
    print(f"Average speed:  {avg_speed:.2f} MB/s\n")

    repeat = wait_or_exit("Copy another? (yes/no): ").lower()
    if repeat not in ("yes", "y"):
        print("Exiting...")
        sys.exit(0)

    print("")  # extra spacing
