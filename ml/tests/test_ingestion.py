from __future__ import annotations

import tempfile
from pathlib import Path
from unittest import TestCase

from data.exceptions import SchemaValidationError
from data.ingestion import TrendGuardDataIngestor


class TrendGuardDataIngestionTests(TestCase):
    def _write_dataset_tree(self, root: Path) -> None:
        data1 = root / "data1"
        data2 = root / "data2"
        data1.mkdir(parents=True, exist_ok=True)
        data2.mkdir(parents=True, exist_ok=True)

        deep_fake_header = "user_id,status_id,screen_name,account.type,class_type\n"
        deep_fake_rows = [
            "1,11,bot#1,bot,others\n",
            "2,12,human#1,human,human\n",
            "3,13,human#2,human,human\n",
        ]
        for split in ("train", "validation", "test"):
            (data1 / f"{split}.csv").write_text(deep_fake_header + "".join(deep_fake_rows), encoding="utf-8")

        bot_detection_csv = (
            "User ID,Username,Tweet,Retweet Count,Mention Count,Follower Count,Verified,Bot Label,Location,Created At,Hashtags\n"
            "100,user1,hello world,3,1,10,True,0,Somewhere,2024-01-01 10:00:00,tag1 tag2\n"
            "101,user2,another tweet,4,0,20,False,1,Elsewhere,2024-01-02 11:00:00,\n"
        )
        (data2 / "bot_detection_data.csv").write_text(bot_detection_csv, encoding="utf-8")

    def test_load_all_datasets_and_generate_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_dataset_tree(root)

            ingestor = TrendGuardDataIngestor(base_data_dir=root)
            bundle = ingestor.load_all()

            self.assertEqual(len(bundle.datasets), 4)
            self.assertTrue(all(dataset.validation.is_valid for dataset in bundle.datasets))

            report_paths = ingestor.generate_profiling_report(bundle, output_dir=root / "reports")
            self.assertTrue(Path(report_paths.json_report).exists())
            self.assertTrue(Path(report_paths.markdown_report).exists())

    def test_validation_rejects_missing_required_columns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_dataset_tree(root)
            target = root / "data2" / "bot_detection_data.csv"
            target.write_text(
                "User ID,Username,Tweet,Retweet Count,Mention Count,Follower Count,Verified,Bot Label,Location\n"
                "100,user1,hello world,3,1,10,True,0,Somewhere\n",
                encoding="utf-8",
            )

            ingestor = TrendGuardDataIngestor(base_data_dir=root)
            with self.assertRaises(SchemaValidationError):
                ingestor.load_all(strict_validation=True)

    def test_missing_values_are_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_dataset_tree(root)
            target = root / "data1" / "train.csv"
            target.write_text(
                "user_id,status_id,screen_name,account.type,class_type\n"
                "1,11,,bot,others\n"
                "2,12,human#1,human,human\n",
                encoding="utf-8",
            )

            ingestor = TrendGuardDataIngestor(base_data_dir=root)
            dataset = ingestor.load_dataset(ingestor.dataset_specs[0], strict_validation=False)
            self.assertGreater(dataset.validation.empty_required_cells["screen_name"], 0)
            self.assertFalse(dataset.validation.is_valid)
