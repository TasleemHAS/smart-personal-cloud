import shutil
import os
from datetime import datetime

BACKUP_PATH = "backups"

def backup_file(original_path, username):
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    user_backup_folder = os.path.join(BACKUP_PATH, username)
    os.makedirs(user_backup_folder, exist_ok=True)

    filename = os.path.basename(original_path)
    backup_name = f"{timestamp}_{filename}"

    backup_path = os.path.join(user_backup_folder, backup_name)

    shutil.copy2(original_path, backup_path)

    return backup_path