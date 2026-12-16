import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))

import app as app_module
import models


class MarketTodayTests(unittest.TestCase):
    def test_us_symbol_uses_new_york_date_after_taipei_midnight(self):
        # 台灣 12/17 00:30 時，紐約仍是 12/16 11:30（EST）。
        now = datetime(2026, 12, 17, 0, 30, tzinfo=ZoneInfo("Asia/Taipei"))

        self.assertEqual(app_module._market_today("VOO", now), "2026-12-16")
        self.assertEqual(
            app_module._market_today("0050.TW", now), "2026-12-17"
        )

    def test_us_symbol_uses_new_york_date_during_daylight_saving_time(self):
        # 台灣 7/1 00:30 時，紐約仍是 6/30 12:30（EDT）。
        now = datetime(2026, 7, 1, 0, 30, tzinfo=ZoneInfo("Asia/Taipei"))

        self.assertEqual(app_module._market_today("VOO", now), "2026-06-30")
        self.assertEqual(
            app_module._market_today("0050.TW", now), "2026-07-01"
        )


class AddMoreEndpointTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = models.DB_PATH
        models.DB_PATH = Path(self.temp_dir.name) / "config.db"

        conn = sqlite3.connect(models.DB_PATH)
        conn.execute(
            """
            CREATE TABLE add_more_records (
                symbol TEXT NOT NULL,
                added_date TEXT NOT NULL,
                PRIMARY KEY (symbol, added_date)
            )
            """
        )
        conn.commit()
        conn.close()

        self.client = app_module.app.test_client()

    def tearDown(self):
        models.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_add_more_and_status_use_same_market_date(self):
        response = self.client.get("/api/add-more?symbol=VOO")
        self.assertEqual(response.status_code, 200)

        status = self.client.get("/api/add-more/status?symbol=VOO")
        self.assertEqual(status.get_json(), True)

        other_status = self.client.get(
            "/api/add-more/status?symbol=0050.TW"
        )
        self.assertEqual(other_status.get_json(), False)


if __name__ == "__main__":
    unittest.main()
