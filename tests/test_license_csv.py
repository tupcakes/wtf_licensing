from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase

from src.services.license_data_service import LicenseDataService


HEADER = (
    "Product_Display_Name,String_Id,GUID,Service_Plan_Name,"
    "Service_Plan_Id,Service_Plans_Included_Friendly_Names\n"
)


class LicenseCSVTests(IsolatedAsyncioTestCase):
    async def parse(self, content):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "licenses.csv"
            path.write_text(content, encoding="utf-8-sig")
            return await LicenseDataService().parse_csv(path)

    async def test_quoted_newline(self):
        products = await self.parse(HEADER + 'Suite,SKU,g,Plan,p,"First\nSecond"\n')
        plan = products["g"]["included_service_plans"][0]
        self.assertEqual(plan["service_plan_friendly_name"], "First\nSecond")

    async def test_short_row(self):
        products = await self.parse(HEADER + "Suite,SKU,g,Plan,p\n")
        plan = products["g"]["included_service_plans"][0]
        self.assertEqual(plan["service_plan_friendly_name"], "")

    async def test_renamed_header_without_data(self):
        with self.assertRaisesRegex(ValueError, "Service_Plan_Name"):
            await self.parse(HEADER.replace("Service_Plan_Name", "New_Name"))
