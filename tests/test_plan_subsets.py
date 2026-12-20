import unittest

from src.services.license_data_service import LicenseDataService


def relationships(**plans):
    products = {
        name: {
            "guid": name,
            "string_id": name,
            "product_display_name": name,
            "included_service_plans": [
                {"service_plan_id": plan, "service_plan_name": plan} for plan in ids
            ],
            "supersedes": [],
            "superseded_by": [],
        }
        for name, ids in plans.items()
    }
    LicenseDataService().add_supersedence_relationships(products)
    return {
        name: {
            relation: [item["guid"] for item in product[relation]]
            for relation in ("supersedes", "superseded_by")
        }
        for name, product in products.items()
    }


class PlanSubsetTests(unittest.TestCase):
    def test_equal_plans_do_not_supersede_each_other(self):
        result = relationships(first=["x", "y"], second=["y", "x"])
        for links in result.values():
            self.assertEqual(links, {"supersedes": [], "superseded_by": []})

    def test_empty_plans_do_not_create_relationships(self):
        result = relationships(first=[], second=["x"], third=[])
        for links in result.values():
            self.assertEqual(links, {"supersedes": [], "superseded_by": []})

    def test_only_the_strict_superset_supersedes_in_either_order(self):
        expected = {
            "small": {"supersedes": [], "superseded_by": ["large"]},
            "large": {"supersedes": ["small"], "superseded_by": []},
        }
        self.assertEqual(relationships(small=["x"], large=["x", "y"]), expected)
        self.assertEqual(relationships(large=["x", "y"], small=["x"]), expected)
