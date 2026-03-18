import io
import csv
import importlib
import sys
import unittest


def _csv_bytes(rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    for r in rows:
        w.writerow(r)
    return buf.getvalue().encode("utf-8")


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Patch MongoClient before importing app/tasks so module-level DB wiring
        fake = importlib.import_module("tests.fake_mongo")
        import pymongo

        pymongo.MongoClient = fake.FakeMongoClient

        # Import run.py fresh.
        sys.modules.pop("run", None)
        sys.modules.pop("app", None)
        sys.modules.pop("celery_worker", None)
        sys.modules.pop("celery_config", None)

        run_mod = importlib.import_module("run")
        cls.flask_app = run_mod.flask_app

        cls.fake_collection = cls.flask_app.extensions["movies_collection"]
        cls.flask_app.config.update(TESTING=True)

        cls.client = cls.flask_app.test_client()

    def test_health(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "ok")

    def test_upload_and_query_by_homepage(self):
        csv_body = _csv_bytes(
            [
                [
                    "budget",
                    "homepage",
                    "original_language",
                    "original_title",
                    "overview",
                    "release_date",
                    "revenue",
                    "runtime",
                    "status",
                    "title",
                    "vote_average",
                    "vote_count",
                    "production_company_id",
                    "genre_id",
                    "languages",
                ],
                [
                    "1000000",
                    "http://www.mgm.com/view/movie/757/Goldeneye/",
                    "en",
                    "GoldenEye",
                    "Bond returns in the 90s.",
                    "1995-11-16",
                    "352000000",
                    "130",
                    "Released",
                    "GoldenEye",
                    "7.2",
                    "6500",
                    "[1,2,3]",
                    "[28,12,53]",
                    '["en","fr"]',
                ],
            ]
        )

        res = self.client.post(
            "/api/upload-csv",
            data={"file": (io.BytesIO(csv_body), "movies.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200, res.data)
        out = res.get_json()
        self.assertEqual(out["status"], "completed")
        self.assertEqual(out["inserted"], 1)

        res2 = self.client.get("/api/movies?homepage=Goldeneye&limit=10")
        self.assertEqual(res2.status_code, 200)
        data = res2.get_json()
        self.assertEqual(data["total"], 1)
        self.assertEqual(len(data["items"]), 1)
        item = data["items"][0]

        self.assertEqual(item["title"], "GoldenEye")
        self.assertEqual(item["homepage"], "http://www.mgm.com/view/movie/757/Goldeneye/")
        self.assertEqual(item["original_language"], "en")
        self.assertEqual(item["vote_count"], 6500)
        self.assertEqual(item["rating"], 7.2)
        self.assertEqual(item["vote_average"], 7.2)
        self.assertEqual(item["genre_id"], [28, 12, 53])
        self.assertEqual(item["production_company_id"], [1, 2, 3])
        self.assertEqual(item["languages"], ["en", "fr"])

    def test_filters_ranges_and_arrays(self):
        csv_body = _csv_bytes(
            [
                [
                    "budget",
                    "homepage",
                    "original_language",
                    "original_title",
                    "overview",
                    "release_date",
                    "revenue",
                    "runtime",
                    "status",
                    "title",
                    "vote_average",
                    "vote_count",
                    "production_company_id",
                    "genre_id",
                    "languages",
                ],
                [
                    "10",
                    "https://example.com/a",
                    "en",
                    "A",
                    "aaa",
                    "2020-01-01",
                    "100",
                    "90",
                    "Released",
                    "A",
                    "6.0",
                    "10",
                    "[5]",
                    "[28]",
                    '["en"]',
                ],
                [
                    "20",
                    "https://example.com/b",
                    "fr",
                    "B",
                    "bbb",
                    "2021-01-01",
                    "200",
                    "110",
                    "Released",
                    "B",
                    "8.5",
                    "900",
                    "[7]",
                    "[12]",
                    '["fr","en"]',
                ],
            ]
        )

        res = self.client.post(
            "/api/upload-csv",
            data={"file": (io.BytesIO(csv_body), "movies.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)

        res2 = self.client.get("/api/movies?rating_min=8&limit=50")
        data2 = res2.get_json()
        self.assertEqual(data2["total"], 1)
        self.assertEqual(data2["items"][0]["title"], "B")

        res3 = self.client.get("/api/movies?languages=fr&limit=50")
        data3 = res3.get_json()
        self.assertEqual(data3["total"], 1)
        self.assertEqual(data3["items"][0]["title"], "B")

        res4 = self.client.get("/api/movies?genre_id=28&limit=50")
        data4 = res4.get_json()
        self.assertEqual(data4["total"], 1)
        self.assertEqual(data4["items"][0]["title"], "A")


if __name__ == "__main__":
    unittest.main()

