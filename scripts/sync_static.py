import os
import shutil

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROOT_STATIC = os.path.join(BASE_DIR, "static")
BACKEND_STATIC = os.path.join(BASE_DIR, "backend", "static")

def sync_folders(src, dst):
    if not os.path.exists(src):
        return
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        target_dir = os.path.join(dst, rel)
        os.makedirs(target_dir, exist_ok=True)
        for f in files:
            src_file = os.path.join(root, f)
            dst_file = os.path.join(target_dir, f)
            if not os.path.exists(dst_file):
                shutil.copy2(src_file, dst_file)
                print(f"Copied {src_file} -> {dst_file}")

print("Syncing static directories...")
sync_folders(ROOT_STATIC, BACKEND_STATIC)
sync_folders(BACKEND_STATIC, ROOT_STATIC)
print("Static directories synced successfully!")
