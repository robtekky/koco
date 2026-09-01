from io import BytesIO
from pathlib import PurePosixPath

from .models import DeviceBook

# Paths used by SMART_DEVICE_APP to access files on the device.
KOREADER_PATH = "../../koreader/"
KOREADER_SETTINGS_PATH = f"{KOREADER_PATH}settings/"
COLLECTION_PATH = f"{KOREADER_SETTINGS_PATH}collection.lua"
MANAGED_COLLECTIONS_PATH = f"{KOREADER_SETTINGS_PATH}calibre-collections.json"

# Path representation used inside KOReader's collection.lua.
#
# This is NOT the Linux mount point of the Kindle. It is the logical path
# stored by KOReader for books on the device.
KOREADER_COLLECTION_BOOKS_PREFIX = "/mnt/us/koreader/books"

# Backup policy to be applied to collection.lua file
COLLECTION_BACKUP_PREFIX = "collection.lua.calibre-plugin."
MAX_COLLECTION_BACKUPS = 5


def _get_smart_device_app():
    from calibre.devices.smart_device_app.driver import SMART_DEVICE_APP

    return SMART_DEVICE_APP


def _create_sdbook(device, path):
    from calibre.devices.smart_device_app.driver import SDBook

    return SDBook(
        device.PREFIX,
        path,
    )


def get_koreader_device(device):
    """
    Return the connected device only when it is a KOReader
    SMART_DEVICE_APP device.
    """

    if device is None:
        return None

    smart_device_app = _get_smart_device_app()

    if not isinstance(device, smart_device_app):
        return None

    return device


def read_text_file(
    device,
    path: str,
) -> str:
    """
    Read a UTF-8 text file from the connected device.
    """

    output = BytesIO()

    device.get_file(
        path,
        output,
    )

    output.seek(0)

    return output.read().decode("utf-8")


def _write_text_file(
    device,
    path: str,
    text: str,
) -> None:
    encoded = text.encode("utf-8")
    stream = BytesIO(encoded)

    metadata = _create_sdbook(
        device,
        path,
    )

    device._put_file(
        stream,
        path,
        metadata,
        0,
        1,
    )


def _backup_path(index: int) -> str:
    return f"{KOREADER_SETTINGS_PATH}{COLLECTION_BACKUP_PREFIX}{index}"


def backup_collection_file(
    device,
) -> None:
    """
    Rotate the five historical backups of collection.lua and create a new
    .1 backup containing the current collection.lua.

    The newest backup is always .1 and the oldest retained backup is .5.
    """

    for index in range(
        MAX_COLLECTION_BACKUPS,
        1,
        -1,
    ):
        source_path = _backup_path(
            index - 1,
        )
        target_path = _backup_path(
            index,
        )

        try:
            existing_text = read_text_file(
                device,
                source_path,
            )
        except Exception:  # noqa: BLE001, S112
            continue

        write_text_file(
            device,
            target_path,
            existing_text,
        )

    collection_text = read_text_file(
        device,
        COLLECTION_PATH,
    )

    write_text_file(
        device,
        _backup_path(1),
        collection_text,
    )


def restore_collection_backup(
    device,
) -> None:
    """
    Restore collection.lua from the newest verified backup.
    """

    backup_path = _backup_path(1)

    backup_text = read_text_file(
        device,
        backup_path,
    )

    write_text_file(
        device,
        COLLECTION_PATH,
        backup_text,
    )


def write_text_file(
    device,
    path: str,
    text: str,
) -> None:
    _write_text_file(
        device,
        path,
        text,
    )

    written_text = read_text_file(
        device,
        path,
    )

    if written_text != text:
        raise RuntimeError(
            f"Device file verification failed for {path}: "
            "remote content differs from uploaded content"
        )


def build_device_book_index(
    device,
) -> dict[str, DeviceBook]:
    """
    Build an index of device books by UUID.
    """

    device_books = device.books()

    result = {}

    for book in device_books:
        uuid = getattr(book, "uuid", None)
        lpath = getattr(book, "lpath", None)

        if not uuid or not lpath:
            continue

        result[str(uuid)] = {
            "lpath": str(lpath),
            "book": book,
        }

    return result


def collection_book_path(
    lpath: str,
) -> str:
    """
    Convert the device book lpath returned by SMART_DEVICE_APP into the
    logical path stored in KOReader's collection.lua.
    """

    filename = PurePosixPath(str(lpath)).name

    return str(PurePosixPath(KOREADER_COLLECTION_BOOKS_PREFIX) / filename)
