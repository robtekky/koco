import unittest
from unittest.mock import patch

from calibre_plugins.koreader_collections.device import (
    backup_collection_file,
    build_device_book_index,
    collection_book_path,
    get_koreader_device,
    read_text_file,
    write_text_file,
)


class FakeDevice:
    PREFIX = "/mnt/us"

    def __init__(self):
        self.files = {}
        self.writes = []
        self.device_books = []

    def get_file(self, path, output):
        if path not in self.files:
            raise FileNotFoundError(path)

        output.write(
            self.files[path].encode("utf-8"),
        )

    def _put_file(
        self,
        stream,
        path,
        metadata,
        start,
        end,
    ):
        content = stream.getvalue().decode("utf-8")

        self.writes.append(
            {
                "path": path,
                "text": content,
                "metadata": metadata,
                "start": start,
                "end": end,
            }
        )

        self.files[path] = content

    def books(self):
        return self.device_books


class CorruptingFakeDevice(FakeDevice):
    def _put_file(
        self,
        stream,
        path,
        metadata,
        start,
        end,
    ):
        super()._put_file(
            stream,
            path,
            metadata,
            start,
            end,
        )

        self.files[path] = "CORRUPTED"


class FakeBook:
    def __init__(self, uuid, lpath):
        self.uuid = uuid
        self.lpath = lpath


class FakeNonKOReaderDevice:
    pass


class FakeSDBook:
    def __init__(self, prefix, path):
        self.prefix = prefix
        self.path = path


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


class TestReadTextFile(unittest.TestCase):
    def test_reads_utf8_text(self):
        device = FakeDevice()

        device.files["test.lua"] = "Colección → áéíóú"

        result = read_text_file(
            device,
            "test.lua",
        )

        self.assertEqual(
            result,
            "Colección → áéíóú",
        )

    def test_missing_file_propagates_error(self):
        device = FakeDevice()

        with self.assertRaises(FileNotFoundError):
            read_text_file(
                device,
                "missing.lua",
            )


class TestWriteTextFile(unittest.TestCase):
    @patch(
        "calibre_plugins.koreader_collections.device._create_sdbook",
        side_effect=lambda device, path: FakeSDBook(
            device.PREFIX,
            path,
        ),
    )
    def test_writes_utf8_text(
        self,
        create_sdbook,
    ):
        device = FakeDevice()

        write_text_file(
            device,
            "test.lua",
            "Colección → áéíóú",
        )

        self.assertEqual(
            len(device.writes),
            1,
        )

        write = device.writes[0]

        self.assertEqual(
            write["path"],
            "test.lua",
        )

        self.assertEqual(
            write["text"],
            "Colección → áéíóú",
        )

        self.assertEqual(
            write["metadata"].prefix,
            "/mnt/us",
        )

        self.assertEqual(
            write["metadata"].path,
            "test.lua",
        )

        self.assertEqual(
            write["start"],
            0,
        )

        self.assertEqual(
            write["end"],
            1,
        )

    @patch(
        "calibre_plugins.koreader_collections.device._create_sdbook",
        side_effect=lambda device, path: FakeSDBook(
            device.PREFIX,
            path,
        ),
    )
    def test_raises_when_remote_content_differs(
        self,
        create_sdbook,
    ):
        device = CorruptingFakeDevice()

        with self.assertRaisesRegex(
            RuntimeError,
            "Device file verification failed",
        ):
            write_text_file(
                device,
                "test.lua",
                "expected content",
            )

        create_sdbook.assert_called_once_with(
            device,
            "test.lua",
        )

    @patch(
        "calibre_plugins.koreader_collections.device.read_text_file",
        return_value="Colección → áéíóú",
    )
    @patch(
        "calibre_plugins.koreader_collections.device._create_sdbook",
        side_effect=lambda device, path: FakeSDBook(
            device.PREFIX,
            path,
        ),
    )
    def test_verifies_written_content(
        self,
        create_sdbook,
        read_text_file_mock,
    ):
        device = FakeDevice()

        write_text_file(
            device,
            "test.lua",
            "Colección → áéíóú",
        )

        create_sdbook.assert_called_once_with(
            device,
            "test.lua",
        )

        read_text_file_mock.assert_called_once_with(
            device,
            "test.lua",
        )


class TestBuildDeviceBookIndex(unittest.TestCase):
    def test_indexes_books_by_uuid(self):
        device = FakeDevice()

        device.device_books = [
            FakeBook(
                "uuid-1",
                "/mnt/us/koreader/books/book-one.epub",
            ),
            FakeBook(
                "uuid-2",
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
                    "lpath": "/mnt/us/koreader/books/book-one.epub",
                    "book": device.device_books[0],
                },
                "uuid-2": {
                    "lpath": "/mnt/us/koreader/books/book-two.epub",
                    "book": device.device_books[1],
                },
            },
        )

    def test_ignores_books_without_uuid(self):
        device = FakeDevice()

        device.device_books = [
            FakeBook(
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

    def test_ignores_books_without_lpath(self):
        device = FakeDevice()

        device.device_books = [
            FakeBook(
                "uuid-1",
                None,
            ),
        ]

        result = build_device_book_index(
            device,
        )

        self.assertEqual(
            result,
            {},
        )


class TestCollectionBookPath(unittest.TestCase):
    def test_converts_device_lpath_to_collection_path(self):
        result = collection_book_path(
            "Esquirla del amanecer - Brandon Sanderson (116).epub",
        )

        self.assertEqual(
            result,
            (
                "/mnt/us/koreader/books/"
                "Esquirla del amanecer - Brandon Sanderson (116).epub"
            ),
        )

    def test_preserves_only_filename(self):
        result = collection_book_path(
            "/some/other/path/book.epub",
        )

        self.assertEqual(
            result,
            "/mnt/us/koreader/books/book.epub",
        )


class TestBackupCollectionFile(unittest.TestCase):
    @patch(
        "calibre_plugins.koreader_collections.device._create_sdbook",
        side_effect=lambda device, path: FakeSDBook(
            device.PREFIX,
            path,
        ),
    )
    def test_creates_first_backup(
        self,
        create_sdbook,
    ):
        device = FakeDevice()

        device.files["../../koreader/settings/collection.lua"] = "ORIGINAL"

        backup_collection_file(
            device,
        )

        self.assertEqual(
            device.files["../../koreader/settings/collection.lua.calibre-plugin.1"],
            "ORIGINAL",
        )

        create_sdbook.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.device._create_sdbook",
        side_effect=lambda device, path: FakeSDBook(
            device.PREFIX,
            path,
        ),
    )
    def test_rotates_existing_backups(
        self,
        create_sdbook,
    ):
        device = FakeDevice()

        device.files["../../koreader/settings/collection.lua"] = "CURRENT"

        device.files["../../koreader/settings/collection.lua.calibre-plugin.1"] = (
            "BACKUP-1"
        )

        device.files["../../koreader/settings/collection.lua.calibre-plugin.2"] = (
            "BACKUP-2"
        )

        backup_collection_file(
            device,
        )

        self.assertEqual(
            device.files["../../koreader/settings/collection.lua.calibre-plugin.1"],
            "CURRENT",
        )

        self.assertEqual(
            device.files["../../koreader/settings/collection.lua.calibre-plugin.2"],
            "BACKUP-1",
        )

        self.assertEqual(
            device.files["../../koreader/settings/collection.lua.calibre-plugin.3"],
            "BACKUP-2",
        )

    @patch(
        "calibre_plugins.koreader_collections.device._create_sdbook",
        side_effect=lambda device, path: FakeSDBook(
            device.PREFIX,
            path,
        ),
    )
    def test_keeps_at_most_five_backups(
        self,
        create_sdbook,
    ):
        device = FakeDevice()

        device.files["../../koreader/settings/collection.lua"] = "CURRENT"

        for index in range(1, 6):
            device.files[
                f"../../koreader/settings/collection.lua.calibre-plugin.{index}"
            ] = f"BACKUP-{index}"

        backup_collection_file(
            device,
        )

        self.assertEqual(
            device.files["../../koreader/settings/collection.lua.calibre-plugin.1"],
            "CURRENT",
        )

        self.assertEqual(
            device.files["../../koreader/settings/collection.lua.calibre-plugin.2"],
            "BACKUP-1",
        )

        self.assertEqual(
            device.files["../../koreader/settings/collection.lua.calibre-plugin.3"],
            "BACKUP-2",
        )

        self.assertEqual(
            device.files["../../koreader/settings/collection.lua.calibre-plugin.4"],
            "BACKUP-3",
        )

        self.assertEqual(
            device.files["../../koreader/settings/collection.lua.calibre-plugin.5"],
            "BACKUP-4",
        )


if __name__ == "__main__":
    unittest.main()
