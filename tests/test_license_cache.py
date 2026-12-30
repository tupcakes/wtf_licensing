import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from src.services.license_data_service import LicenseDataService


class TestLicenseCache(IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.object(LicenseDataService, "_instance", None))
        self.service = LicenseDataService()
        self.service.products = {"sku": {"name": "Café"}}
        self.service.metadata = {"total_products": 1}
        self.cache = Path(self.enterContext(TemporaryDirectory())) / "licenses.json"
        self.cache.write_bytes(b'{"products": {"old": {}}, "metadata": {}}')
        self.cache.chmod(0o640)

    async def test_export_replaces_cache_and_preserves_permissions(self):
        mode = self.cache.stat().st_mode
        await self.service.export_to_json(self.cache)

        data = json.loads(self.cache.read_text(encoding="utf-8"))
        self.assertEqual(data["products"], self.service.products)
        self.assertEqual(data["metadata"], self.service.metadata)
        self.assertEqual(self.cache.stat().st_mode, mode)
        self.assertEqual(list(self.cache.parent.iterdir()), [self.cache])

    async def test_encoding_failure_keeps_previous_cache(self):
        previous = self.cache.read_bytes()
        self.service.products["sku"]["name"] = "\ud800"
        with self.assertRaises(UnicodeEncodeError):
            await self.service.export_to_json(self.cache)

        self.assertEqual(self.cache.read_bytes(), previous)
        self.assertEqual(list(self.cache.parent.iterdir()), [self.cache])

    async def test_replace_failure_cleans_up_temporary_file(self):
        previous = self.cache.read_bytes()

        def refuse_replace(source, destination):
            self.assertEqual(Path(source).parent, self.cache.parent.resolve())
            self.assertEqual(Path(destination), self.cache.resolve())
            self.assertEqual(self.cache.read_bytes(), previous)
            raise PermissionError

        with patch("os.replace", side_effect=refuse_replace):
            with self.assertRaises(PermissionError):
                await self.service.export_to_json(self.cache)

        self.assertEqual(self.cache.read_bytes(), previous)
        self.assertEqual(list(self.cache.parent.iterdir()), [self.cache])
