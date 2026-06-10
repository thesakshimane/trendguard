from __future__ import annotations

import tempfile
from pathlib import Path
from unittest import TestCase

from data.ingestion import TrendGuardDataIngestor
from graphs.builder import TrendGuardGraphBuilder
from graphs.exceptions import GraphConstructionError
from graphs.schemas import FollowRelation


class TrendGuardGraphConstructionTests(TestCase):
    def _build_ingestion_bundle(self, root: Path):
        ingestor = TrendGuardDataIngestor(base_data_dir=root)
        return ingestor.load_all()

    def test_graph_contains_expected_node_and_edge_types(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data1 = root / "data1"
            data2 = root / "data2"
            data1.mkdir(parents=True, exist_ok=True)
            data2.mkdir(parents=True, exist_ok=True)

            deep_fake_csv = (
                "user_id,status_id,screen_name,account.type,class_type\n"
                "1,11,bot#1,bot,others\n"
                "2,12,human#1,human,human\n"
            )
            for split in ("train", "validation", "test"):
                (data1 / f"{split}.csv").write_text(deep_fake_csv, encoding="utf-8")

            bot_detection_csv = (
                "User ID,Username,Tweet,Retweet Count,Mention Count,Follower Count,Verified,Bot Label,Location,Created At,Hashtags\n"
                "100,user1,Hello #TrendGuard and #AI,3,1,10,True,0,Somewhere,2024-01-01 10:00:00,TrendGuard AI\n"
                "101,user2,Another post,4,0,20,False,1,Elsewhere,2024-01-02 11:00:00,\n"
            )
            (data2 / "bot_detection_data.csv").write_text(bot_detection_csv, encoding="utf-8")

            bundle = self._build_ingestion_bundle(root)
            builder = TrendGuardGraphBuilder()
            result = builder.build(
                bundle,
                follow_relations=[
                    FollowRelation(
                        follower_user_id="100",
                        followee_user_id="101",
                        follower_source="bot",
                        followee_source="bot",
                    )
                ],
            )

            self.assertIn("user", result.schema.node_types)
            self.assertIn("tweet", result.schema.node_types)
            self.assertIn("hashtag", result.schema.node_types)
            self.assertIn("user_posts_tweet", result.schema.edge_types)
            self.assertIn("user_follows_user", result.schema.edge_types)
            self.assertIn("tweet_contains_hashtag", result.schema.edge_types)

            self.assertGreaterEqual(result.summary.node_type_counts["user"], 4)
            self.assertGreaterEqual(result.summary.node_type_counts["tweet"], 4)
            self.assertGreaterEqual(result.summary.node_type_counts["hashtag"], 2)
            self.assertEqual(result.summary.edge_type_counts["user_posts_tweet"], 4)
            self.assertGreaterEqual(result.summary.edge_type_counts["tweet_contains_hashtag"], 2)
            self.assertEqual(result.summary.edge_type_counts["user_follows_user"], 1)

    def test_graph_payload_serializes_nodes_and_edges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data1 = root / "data1"
            data2 = root / "data2"
            data1.mkdir(parents=True, exist_ok=True)
            data2.mkdir(parents=True, exist_ok=True)

            (data1 / "train.csv").write_text(
                "user_id,status_id,screen_name,account.type,class_type\n"
                "1,11,bot#1,bot,others\n",
                encoding="utf-8",
            )
            (data1 / "validation.csv").write_text(
                "user_id,status_id,screen_name,account.type,class_type\n"
                "1,11,bot#1,bot,others\n",
                encoding="utf-8",
            )
            (data1 / "test.csv").write_text(
                "user_id,status_id,screen_name,account.type,class_type\n"
                "1,11,bot#1,bot,others\n",
                encoding="utf-8",
            )
            (data2 / "bot_detection_data.csv").write_text(
                "User ID,Username,Tweet,Retweet Count,Mention Count,Follower Count,Verified,Bot Label,Location,Created At,Hashtags\n"
                "100,user1,Hello #TrendGuard,3,1,10,True,0,Somewhere,2024-01-01 10:00:00,TrendGuard\n",
                encoding="utf-8",
            )

            bundle = self._build_ingestion_bundle(root)
            builder = TrendGuardGraphBuilder()
            result = builder.build(bundle)

            self.assertIn("nodes", result.graph_payload)
            self.assertIn("edges", result.graph_payload)
            self.assertTrue(result.graph_payload["nodes"])
            self.assertTrue(result.graph_payload["edges"])

    def test_networkx_export_fails_cleanly_when_dependency_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data1 = root / "data1"
            data2 = root / "data2"
            data1.mkdir(parents=True, exist_ok=True)
            data2.mkdir(parents=True, exist_ok=True)

            for split in ("train", "validation", "test"):
                (data1 / f"{split}.csv").write_text(
                    "user_id,status_id,screen_name,account.type,class_type\n"
                    "1,11,bot#1,bot,others\n",
                    encoding="utf-8",
                )
            (data2 / "bot_detection_data.csv").write_text(
                "User ID,Username,Tweet,Retweet Count,Mention Count,Follower Count,Verified,Bot Label,Location,Created At,Hashtags\n"
                "100,user1,Hello #TrendGuard,3,1,10,True,0,Somewhere,2024-01-01 10:00:00,TrendGuard\n",
                encoding="utf-8",
            )

            bundle = self._build_ingestion_bundle(root)
            builder = TrendGuardGraphBuilder()
            result = builder.build(bundle)
            with self.assertRaises(GraphConstructionError):
                result.graph.to_networkx()
