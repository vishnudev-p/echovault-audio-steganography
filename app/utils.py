import re
import uuid
import os

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_RE.match(email or ""))


def password_strength(password: str) -> dict:
    """Return a simple strength score (0-4) and the rules that still need fixing.

    Used both server-side (to reject weak passwords) and mirrored in
    static/js/main.js for the live strength meter on the sign-up page.
    """
    password = password or ""
    rules = {
        "length": len(password) >= 8,
        "upper": bool(re.search(r"[A-Z]", password)),
        "lower": bool(re.search(r"[a-z]", password)),
        "digit": bool(re.search(r"\d", password)),
    }
    score = sum(rules.values())
    return {"score": score, "rules": rules, "is_strong_enough": rules["length"] and score >= 3}


def allowed_audio_file(filename: str, allowed_extensions: set) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in allowed_extensions


def unique_filename(original_filename: str) -> str:
    ext = original_filename.rsplit(".", 1)[1].lower() if "." in original_filename else "wav"
    return f"{uuid.uuid4().hex}.{ext}"


def human_file_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def user_upload_dir(base_upload_folder: str, user_id: int) -> str:
    path = os.path.join(base_upload_folder, str(user_id))
    os.makedirs(path, exist_ok=True)
    return path
