from pathlib import Path
import mimetypes

from app.notion.client import notion


def upload_file(file_path):
    path = Path(file_path)

    content_type = (
        mimetypes.guess_type(path.name)[0]
        or "application/octet-stream"
    )

    upload = notion.file_uploads.create(
        mode="single_part",
        filename=path.name,
        content_type=content_type
    )

    result = notion.file_uploads.send(
        file_upload_id=upload["id"],
        file=(
            path.name,
            path.read_bytes(),
            content_type
        )
    )

    return result


def upload_first_pdf():
    files = list(Path("data/attachments").glob("*.pdf"))

    if not files:
        raise FileNotFoundError(
            "No PDF found in data/attachments"
        )

    return upload_file(files[0])
