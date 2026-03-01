import os
import shutil

STORAGE_PATH = "storage"

def save_file(user_folder, uploaded_file):
    os.makedirs(user_folder, exist_ok=True)

    file_path = os.path.join(user_folder, uploaded_file.name)

    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    return file_path


def delete_file(path):
    if os.path.exists(path):
        os.remove(path)


def calculate_folder_size(folder):
    total = 0
    for root, dirs, files in os.walk(folder):
        for file in files:
            total += os.path.getsize(os.path.join(root, file))
    return total