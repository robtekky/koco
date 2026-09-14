from .models import DeviceBook


def _get_smart_device_app():
    from calibre.devices.smart_device_app.driver import SMART_DEVICE_APP

    return SMART_DEVICE_APP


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
            "path": str(book.path),
            "book": book,
        }

    return result
