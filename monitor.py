import os
import hashlib

def get_large_files(folder, size_limit=10000000):
    large_files = []
    for root, dirs, files in os.walk(folder):
        for file in files:
            path = os.path.join(root, file)
            if os.path.getsize(path) > size_limit:
                large_files.append(path)
    return large_files


def get_file_hash(path):
    hasher = hashlib.md5()
    with open(path, "rb") as f:
        buf = f.read()
        hasher.update(buf)
    return hasher.hexdigest()


def detect_duplicates(folder):
    hashes = {}
    duplicates = []

    for root, dirs, files in os.walk(folder):
        for file in files:
            path = os.path.join(root, file)
            file_hash = get_file_hash(path)

            if file_hash in hashes:
                duplicates.append(path)
            else:
                hashes[file_hash] = path

    return duplicates