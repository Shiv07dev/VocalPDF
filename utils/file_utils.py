# helpers for file saving + history (kept simple)

import json
import os
import shutil

def save_file(upload_file, dst_dir: str) -> str:
    # make sure folder exists
    os.makedirs(dst_dir, exist_ok=True)

    # keep original name, add suffix if collision
    base = upload_file.filename or "upload"
    stem, ext = os.path.splitext(base)
    name = base
    i = 1
    while os.path.exists(os.path.join(dst_dir, name)):
        name = f"{stem}_{i}{ext}"
        i += 1

    out_path = os.path.join(dst_dir, name)
    with open(out_path, "wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)

    # try resetting pointer (not critical)
    try:
        upload_file.file.seek(0)
    except Exception:
        pass

    return out_path


def save_history(record: dict, history_file: str) -> None:
    # keep most recent first, cap at 200
    os.makedirs(os.path.dirname(history_file), exist_ok=True)
    data = []
    if os.path.exists(history_file):
        try:
            with open(history_file, "r", encoding="utf-8") as f:
                data = json.load(f) or []
        except Exception:
            data = []

    data.insert(0, record)
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(data[:200], f, indent=2, ensure_ascii=False)


def get_history(history_file: str):
    # return list or []
    if os.path.exists(history_file):
        try:
            with open(history_file, "r", encoding="utf-8") as f:
                return json.load(f) or []
        except Exception:
            return []
    return []


def clear_history(history_file: str) -> None:
    # overwrite with empty list
    os.makedirs(os.path.dirname(history_file), exist_ok=True)
    with open(history_file, "w", encoding="utf-8") as f:
        f.write("[]")
