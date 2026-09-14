import unittest
from unittest.mock import patch

from calibre_plugins.koreader_collections.device import (
    build_device_book_index,
    get_koreader_device,
)


class FakeDevice:
    def __init__(self):
        self.device_books = []

    def books(self):
        return self.device_books


class FakeBook:
    def __init__(self, uuid, lpath, path):
        self.uuid = uuid
        self.lpath = lpath
        self.path = path


class FakeNonKOReaderDevice:
    pass


class TestGetKOReaderDevice(unittest.TestCase):
    @patch(
        "calibre_plugins.koreader_collections.device._get_smart_device_app",
        return_value=FakeDevice,
    )
    def test_accepts_smart_device_app(
        self,
        get_smart_device_app,
    ):
        _ = get_smart_device_app

        device = FakeDevice()

        result = get_koreader_device(device)

        self.assertIs(
            result,
            device,
        )

    @patch(
        "calibre_plugins.koreader_collections.device._get_smart_device_app",
        return_value=FakeDevice,
    )
    def test_rejects_other_device(
        self,
        get_smart_device_app,
    ):
        _ = get_smart_device_app

        device = FakeNonKOReaderDevice()

        result = get_koreader_device(device)

        self.assertIsNone(result)

    def test_rejects_none(self):
        result = get_koreader_device(None)

        self.assertIsNone(result)


class TestBuildDeviceBookIndex(unittest.TestCase):
    def test_indexes_books_by_uuid(self):
        device = FakeDevice()

        device.device_books = [
            FakeBook(
                "uuid-1",
                "book-one.epub",
                "/mnt/us/koreader/books/book-one.epub",
            ),
            FakeBook(
                "uuid-2",
                "book-two.epub",
                "/mnt/us/koreader/books/book-two.epub",
            ),
        ]

        result = build_device_book_index(
            device,
        )

        self.assertEqual(
            result,
            {
                "uuid-1": {
                    "lpath": "book-one.epub",
                    "path": "/mnt/us/koreader/books/book-one.epub",
                    "book": device.device_books[0],
                },
                "uuid-2": {
                    "lpath": "book-two.epub",
                    "path": "/mnt/us/koreader/books/book-two.epub",
                    "book": device.device_books[1],
                },
            },
        )

    def test_ignores_books_without_uuid(self):
        device = FakeDevice()

        device.device_books = [
            FakeBook(
                None,
                "book-one.epub",
                "/mnt/us/koreader/books/book-one.epub",
            ),
        ]

        result = build_device_book_index(
            device,
        )

        self.assertEqual(
            result,
            {},
        )

    def test_ignores_books_without_lpath(self):
        device = FakeDevice()

        device.device_books = [
            FakeBook(
                "uuid-1",
                None,
                "/mnt/us/koreader/books/book-one.epub",
            ),
        ]

        result = build_device_book_index(
            device,
        )

        self.assertEqual(
            result,
            {},
        )


if __name__ == "__main__":
    unittest.main()
