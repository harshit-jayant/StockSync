import json
import unittest
from unittest.mock import patch

import cloud_services
from cloud_services import (
    CloudStoreError,
    load_cloud_state,
    _request,
)


class FakeResponse:
    def __init__(self, value):
        self.content = json.dumps(value).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, _exc_type, _exc_value, _traceback):
        return False

    def read(self):
        return self.content


class CloudStateTests(unittest.TestCase):
    def setUp(self):
        self.state = {
            "products": [{"id": 1}],
            "materials": [],
            "orders": [],
            "expenses": [],
        }

    @patch("cloud_services.urlopen")
    def test_load_initializes_an_empty_cloud_table(self, mock_urlopen):
        mock_urlopen.side_effect = [
            FakeResponse([]),
            FakeResponse([{"data": self.state, "version": 1}]),
            FakeResponse([{"data": self.state, "version": 1}]),
        ]

        loaded_state, version = load_cloud_state(
            "https://example.supabase.co", "test-key", self.state
        )

        self.assertEqual(loaded_state, self.state)
        self.assertEqual(version, 1)
        self.assertEqual(mock_urlopen.call_count, 3)
        insert_request = mock_urlopen.call_args_list[1].args[0]
        inserted = json.loads(insert_request.data.decode("utf-8"))
        self.assertEqual(inserted["data"], self.state)
        self.assertEqual(inserted["version"], 1)

    def test_legacy_rest_inventory_writer_is_removed(self):
        self.assertFalse(hasattr(cloud_services, "save_cloud_state"))

    @patch("cloud_services.urlopen")
    def test_rest_patch_requests_are_rejected_before_network_access(self, mock_urlopen):
        with self.assertRaises(CloudStoreError):
            _request(
                "https://example.supabase.co",
                "test-key",
                "PATCH",
                "app_state?id=eq.1",
                {"data": self.state},
            )
        mock_urlopen.assert_not_called()

    @patch("cloud_services.urlopen")
    def test_rest_upsert_requests_are_rejected_before_network_access(self, mock_urlopen):
        with self.assertRaises(CloudStoreError):
            _request(
                "https://example.supabase.co",
                "test-key",
                "POST",
                "app_state?on_conflict=id",
                {"data": self.state},
                prefer="resolution=merge-duplicates,return=representation",
            )
        mock_urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
