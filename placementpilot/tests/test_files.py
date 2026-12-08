"""Resume upload security: type checks, content checks, random names and path safety."""
import io
import os

import pytest
from werkzeug.datastructures import FileStorage

from app.files import delete_resume_file, resume_folder_and_name, save_resume_file


def _upload(filename, content):
    return FileStorage(stream=io.BytesIO(content), filename=filename)


def test_valid_pdf_is_saved_under_a_random_name(app):
    stored = save_resume_file(_upload("My CV.pdf", b"%PDF-1.4 content"), user_id=1)
    assert stored.endswith(".pdf")
    assert "My CV" not in stored
    folder, name = resume_folder_and_name(1, stored)
    assert os.path.isfile(os.path.join(folder, name))


def test_valid_docx_is_accepted(app):
    stored = save_resume_file(_upload("cv.docx", b"PK\x03\x04rest"), user_id=1)
    assert stored.endswith(".docx")


def test_disallowed_extension_is_rejected(app):
    with pytest.raises(ValueError):
        save_resume_file(_upload("virus.exe", b"MZ\x90\x00"), user_id=1)


def test_renamed_executable_is_rejected(app):
    """A file named .pdf that does not start with the PDF signature must be refused."""
    with pytest.raises(ValueError):
        save_resume_file(_upload("fake.pdf", b"MZ\x90evil"), user_id=1)


def test_empty_file_is_rejected(app):
    with pytest.raises(ValueError):
        save_resume_file(_upload("empty.pdf", b""), user_id=1)


def test_path_traversal_is_rejected(app):
    with pytest.raises(ValueError):
        resume_folder_and_name(1, "../../etc/passwd")


def test_deleting_a_missing_file_is_silent(app):
    delete_resume_file(1, "does-not-exist.pdf")   # must not raise
