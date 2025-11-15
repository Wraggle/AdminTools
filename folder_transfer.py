import os
import shutil
import msvcrt  # Windows-only; used for ESC detection
import sys

BUFFER_SIZE = 16 * 1024 * 1024  # 16MB buffer for high-speed copying


def wait_or_exit(prompt):
    """Prompt user and allow ESC to exit anywhere."""
    print(prompt, end="", flush=True)
    buffer = ""

    while True:
        key = msvcrt.getwch()

        # ESC pressed → exit program
        if key == '\x1b':
            print("\nExiting...")
            sys.exit(0)

        # Enter pressed → return collected text
        if key == '\r':
            print("")  # newline
            return buffer.strip()

        # Backspace handling
        if key == '\x08' and buffer:
            buffer = buffer[:-1]
            # Erase last character on screen
            print("\b \b", end="", flush=True)
            continue

        # Add character to input buffer
        if key.isprintable():
            buffer += key
            print(key, end="", flush=True)


def copy_file_large(src, dst):
    """Efficiently copy a large file with overwrite protection."""
    if os.path.exists(dst):
        print(f"[SKIP] File exists, not overwriting: {dst}")
        return False

    with open(src, "rb") as fsrc, open(dst, "wb") as fdst:
        shutil.copyfileobj(fsrc, fdst, BUFFER_SIZE)

    shutil.copystat(src, dst)
    print(f"[OK] Copied file: {src} -> {dst}")
    return True


def copy_folder(src, dst):
    """Recursively copy a folder safely."""
    for root, dirs, files in os.walk(src):
        relative = os.path.relpath(root, src)
        target_dir = os.path.join(dst, relative)
        os.makedirs(target_dir, exist_ok=True)

        for file in files:
            s_file = os.path.join(root, file)
            d_file = os.path.join(target_dir, file)
            copy_file_large(s_file, d_file)


print("=== SAFE COPY TOOL ===")
print("Press ESC at any time to exit.\n")

# REPEAT LOOP
while True:

    # INPUT: SOURCE
    source = wait_or_exit("Enter SOURCE file or folder path: ")
    source = os.path.abspath(source)

    if not os.path.exists(source):
        print("ERROR: Source does not exist.\n")
        continue

    # INPUT: DESTINATION
    destination = wait_or_exit("Enter DESTINATION path: ")
    destination = os.path.abspath(destination)

    print("\nSource:      ", source)
    print("Destination: ", destination)

    # Confirm
    confirm = wait_or_exit("Proceed with copying? (yes/no): ").lower()
    if confirm not in ("yes", "y"):
        print("Copy cancelled.\n")
        continue

    print("\nCopying...\n")

    # Perform copy
    if os.path.isfile(source):
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        copy_file_large(source, destination)
    else:
        os.makedirs(destination, exist_ok=True)
        copy_folder(source, destination)

    print("\nCopy complete!\n")

    # Ask to repeat
    repeat = wait_or_exit("Do you want to copy another file/folder? (yes/no): [Press Esc to Exit]").lower()
    if repeat not in ("yes", "y"):
        print("Exiting...")
        sys.exit(0)

    print("")  # space before next iteration