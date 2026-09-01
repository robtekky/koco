import json
import unittest
from unittest.mock import patch

from calibre_plugins.koreader_collections.managed_collections import (
    get_managed_collections,
    read_managed_collections_file,
    write_managed_collections_file,
)


class FakeDevice:
    def __init__(self, content=None):
        self.content = content
        self.writes = []

    def get_file(self, path, output):
        _ = path

        if self.content is None:
            raise FileNotFoundError

        output.write(
            self.content.encode("utf-8"),
        )

    def _put_file(
        self,
        stream,
        path,
        metadata,
        start,
        end,
    ):
        self.writes.append(
            {
                "path": path,
                "content": stream.getvalue().decode("utf-8"),
                "metadata": metadata,
                "start": start,
                "end": end,
            }
        )


class FakeSDBook:
    def __init__(self, prefix, path):
        self.prefix = prefix
        self.path = path


class TestReadManagedCollections(unittest.TestCase):
    def test_missing_file_returns_none(self):
        device = FakeDevice()

        result = read_managed_collections_file(
            device,
            "test.json",
        )

        self.assertIsNone(result)

    def test_reads_collections_and_initialization(self):
        content = json.dumps(
            {
                "calibre_initialized": True,
                "collections": [
                    "Science",
                    "Books",
                ],
            }
        )

        device = FakeDevice(content)

        result = read_managed_collections_file(
            device,
            "test.json",
        )

        self.assertEqual(
            result,
            {
                "collections": {
                    "Science",
                    "Books",
                },
                "calibre_initialized": True,
            },
        )

    def test_empty_collections(self):
        content = json.dumps(
            {
                "calibre_initialized": False,
                "collections": [],
            }
        )

        device = FakeDevice(content)

        result = read_managed_collections_file(
            device,
            "test.json",
        )

        self.assertEqual(
            result,
            {
                "collections": set(),
                "calibre_initialized": False,
            },
        )

    def test_missing_initialized_flag_defaults_to_false(self):
        content = json.dumps(
            {
                "collections": [
                    "Books",
                ],
            }
        )

        device = FakeDevice(content)

        result = read_managed_collections_file(
            device,
            "test.json",
        )

        self.assertEqual(
            result,
            {
                "collections": {"Books"},
                "calibre_initialized": False,
            },
        )

    def test_collection_names_are_stripped_and_empty_names_removed(self):
        content = json.dumps(
            {
                "calibre_initialized": True,
                "collections": [
                    " Science ",
                    "",
                    "Books",
                    "   ",
                ],
            }
        )

        device = FakeDevice(content)

        result = read_managed_collections_file(
            device,
            "test.json",
        )

        self.assertEqual(
            result,
            {
                "collections": {
                    "Science",
                    "Books",
                },
                "calibre_initialized": True,
            },
        )


class TestWriteManagedCollections(unittest.TestCase):
    @patch("calibre_plugins.koreader_collections.managed_collections.write_text_file")
    def test_writes_sorted_collections_and_initialization(
        self,
        write_text_file,
    ):
        device = FakeDevice()

        write_managed_collections_file(
            device,
            "/mnt/us/koreader/settings/calibre-collections.json",
            {
                "Zeta",
                "alpha",
                "Books",
            },
            True,
        )

        write_text_file.assert_called_once()

        call = write_text_file.call_args

        self.assertIs(
            call.args[0],
            device,
        )

        self.assertEqual(
            call.args[1],
            "/mnt/us/koreader/settings/calibre-collections.json",
        )

        self.assertEqual(
            json.loads(call.args[2]),
            {
                "calibre_initialized": True,
                "collections": [
                    "alpha",
                    "Books",
                    "Zeta",
                ],
            },
        )

    @patch("calibre_plugins.koreader_collections.managed_collections.write_text_file")
    def test_writes_uninitialized_state(
        self,
        write_text_file,
    ):
        device = FakeDevice()

        write_managed_collections_file(
            device,
            "test.json",
            set(),
            False,
        )

        write_text_file.assert_called_once_with(
            device,
            "test.json",
            '{\n    "calibre_initialized": false,\n    "collections": []\n}\n',
        )


class TestGetManagedCollections(unittest.TestCase):
    @patch(
        "calibre_plugins.koreader_collections.managed_collections.write_managed_collections_file"
    )
    def test_existing_data_is_filtered(
        self,
        write_managed_collections,
    ):
        content = json.dumps(
            {
                "calibre_initialized": True,
                "collections": [
                    "Books",
                    "Terror",
                ],
            }
        )

        device = FakeDevice(content)

        result = get_managed_collections(
            device,
            "test.json",
            {"Ignored"},
            {"Terror"},
        )

        self.assertEqual(
            result,
            {
                "collections": {"Books"},
                "calibre_initialized": True,
            },
        )

        write_managed_collections.assert_not_called()

    @patch(
        "calibre_plugins.koreader_collections.managed_collections.write_managed_collections_file"
    )
    def test_missing_file_initializes_from_initial_collections(
        self,
        write_managed_collections,
    ):
        device = FakeDevice()

        result = get_managed_collections(
            device,
            "test.json",
            {
                "Books",
                "Science",
                "Terror",
            },
            {
                "Terror",
            },
        )

        self.assertEqual(
            result,
            {
                "collections": {
                    "Books",
                    "Science",
                },
                "calibre_initialized": False,
            },
        )

        write_managed_collections.assert_called_once_with(
            device,
            "test.json",
            {
                "Books",
                "Science",
            },
            False,
        )

    @patch(
        "calibre_plugins.koreader_collections.managed_collections.write_managed_collections_file"
    )
    def test_missing_file_with_no_initial_collections(
        self,
        write_managed_collections,
    ):
        device = FakeDevice()

        result = get_managed_collections(
            device,
            "test.json",
            set(),
            set(),
        )

        self.assertEqual(
            result,
            {
                "collections": set(),
                "calibre_initialized": False,
            },
        )

        write_managed_collections.assert_called_once_with(
            device,
            "test.json",
            set(),
            False,
        )


if __name__ == "__main__":
    unittest.main()
