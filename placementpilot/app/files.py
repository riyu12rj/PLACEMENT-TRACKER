"""
files.py - Secure handling of uploaded resume files.

Safety rules used here:
  1. Only .pdf and .docx extensions are accepted.
  2. The file's first bytes must match its type (a renamed .exe is rejected).
  3. Files are renamed to random names, so the user's filename never touches the disk.
  4. Each user's files go in their own folder, and downloads are owner-checked.
  5. The size limit comes from MAX_CONTENT_LENGTH in config.py (2 MB).
"""
import os
import uuid

from flask import current_app

# Extension -> the first bytes every real file of that type starts with
ALLOWED_SIGNATURES = {
    ".pdf": b"%PDF",
    ".docx": b"PK\x03\x04",   # DOCX files are ZIP archives
}


def _user_folder(user_id):
    """Each user gets their own folder inside the upload directory."""
    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], "resumes", str(user_id))
    os.makedirs(folder, exist_ok=True)
    return folder


def save_resume_file(file_storage, user_id):
    """
    Check and save an uploaded file. Returns the random stored filename.
    Raises ValueError with a user-friendly message if the file is rejected.
    """
    original_name = file_storage.filename or ""
    extension = os.path.splitext(original_name)[1].lower()

    if extension not in ALLOWED_SIGNATURES:
        raise ValueError("Only PDF or DOCX files can be uploaded.")

    stream = file_storage.stream
    header = stream.read(4)
    stream.seek(0)
    if not header.startswith(ALLOWED_SIGNATURES[extension]):
        raise ValueError("The file contents do not match its type. Please upload a real PDF or DOCX.")

    # Measure the size, then rewind so the save starts from the beginning
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)
    if size == 0:
        raise ValueError("The uploaded file is empty.")

    stored_name = f"{uuid.uuid4().hex}{extension}"
    file_storage.save(os.path.join(_user_folder(user_id), stored_name))
    return stored_name


def resume_folder_and_name(user_id, stored_name):
    """Return (folder, filename) for a stored file, refusing any path tricks."""
    if not stored_name or os.path.basename(stored_name) != stored_name:
        raise ValueError("Invalid file reference.")
    return _user_folder(user_id), stored_name


def delete_resume_file(user_id, stored_name):
    """Remove a stored file from disk. Silently does nothing if it is already gone."""
    if not stored_name:
        return
    folder, name = resume_folder_and_name(user_id, stored_name)
    path = os.path.join(folder, name)
    if os.path.isfile(path):
        os.remove(path)
