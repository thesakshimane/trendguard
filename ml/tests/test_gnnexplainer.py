from __future__ import annotations

import tempfile
from pathlib import Path
from unittest import TestCase

from explainability.gnnexplainer import (
    FeatureImportance,
    GNNExplainerConfig,
    GNNExplainerModule,
    InfluenceEdge,
    InfluenceNode,
)
from explainability.visualization import ExplanationVisualizer


class GNNExplainerUnitTests(TestCase):
    def _sample_raw_explanation(self) -> dict:
        return {
            "node_mask": [0.9, 0.2, 0.7],
            "edge_mask": [0.8, 0.1],
            "feature_mask": [0.6, 0.3, 0.95],
        }

    def test_compose_explanation_ranks_top_evidence(self) -> None:
        module = GNNExplainerModule(
            GNNExplainerConfig(top_k_nodes=2, top_k_edges=2, top_k_features=2, task_level="graph")
        )
        explanation = module.compose_explanation(
            raw_explanation=self._sample_raw_explanation(),
            target_label="artificially amplified",
            predicted_class=1,
            predicted_probability=0.92,
            feature_names=("burst_rate", "follower_count", "text_similarity"),
            node_lookup={
                0: {"id": "user:1", "node_type": "user", "label": "user 1"},
                1: {"id": "tweet:1", "node_type": "tweet", "label": "tweet 1"},
                2: {"id": "hashtag:1", "node_type": "hashtag", "label": "#trend"},
            },
            edge_lookup={
                0: {"source_id": "user:1", "target_id": "tweet:1", "edge_type": "user_posts_tweet"},
                1: {"source_id": "tweet:1", "target_id": "hashtag:1", "edge_type": "tweet_contains_hashtag"},
            },
        )

        self.assertEqual(explanation.predicted_label, "artificially amplified")
        self.assertEqual(len(explanation.influential_nodes), 2)
        self.assertEqual(explanation.influential_nodes[0].node_id, "user:1")
        self.assertEqual(explanation.influential_edges[0].edge_type, "user_posts_tweet")
        self.assertEqual(explanation.influential_features[0].feature_name, "text_similarity")
        self.assertIn("GNNExplainer isolates the local evidence", explanation.academic_summary)

    def test_visualizer_generates_mermaid_and_markdown(self) -> None:
        explanation = GNNExplainerModule(
            GNNExplainerConfig(top_k_nodes=2, top_k_edges=2, top_k_features=2)
        ).compose_explanation(
            raw_explanation=self._sample_raw_explanation(),
            target_label="organic",
            predicted_class=0,
            predicted_probability=0.61,
            feature_names=("burst_rate", "follower_count", "text_similarity"),
            node_lookup={
                0: {"id": "user:1", "node_type": "user", "label": "user 1"},
                1: {"id": "tweet:1", "node_type": "tweet", "label": "tweet 1"},
                2: {"id": "hashtag:1", "node_type": "hashtag", "label": "#trend"},
            },
            edge_lookup={
                0: {"source_id": "user:1", "target_id": "tweet:1", "edge_type": "user_posts_tweet"},
                1: {"source_id": "tweet:1", "target_id": "hashtag:1", "edge_type": "tweet_contains_hashtag"},
            },
        )

        visualizer = ExplanationVisualizer()
        mermaid = visualizer.build_mermaid_diagram(
            predicted_label=explanation.predicted_label,
            influential_nodes=explanation.influential_nodes,
            influential_edges=explanation.influential_edges,
        )
        markdown = visualizer.build_markdown_report(explanation)

        self.assertIn("flowchart LR", mermaid)
        self.assertIn("Prediction", markdown)
        self.assertIn("Influential Nodes", markdown)

    def test_save_artifacts_writes_files(self) -> None:
        module = GNNExplainerModule(GNNExplainerConfig(top_k_nodes=2, top_k_edges=2, top_k_features=2))
        explanation = module.compose_explanation(
            raw_explanation=self._sample_raw_explanation(),
            target_label="artificially amplified",
            predicted_class=1,
            predicted_probability=0.92,
            feature_names=("burst_rate", "follower_count", "text_similarity"),
            node_lookup={
                0: {"id": "user:1", "node_type": "user", "label": "user 1"},
                1: {"id": "tweet:1", "node_type": "tweet", "label": "tweet 1"},
                2: {"id": "hashtag:1", "node_type": "hashtag", "label": "#trend"},
            },
            edge_lookup={
                0: {"source_id": "user:1", "target_id": "tweet:1", "edge_type": "user_posts_tweet"},
                1: {"source_id": "tweet:1", "target_id": "hashtag:1", "edge_type": "tweet_contains_hashtag"},
            },
        )

        with tempfile.TemporaryDirectory() as tmp:
            artifacts = module.save_explanation_artifacts(explanation, output_dir=Path(tmp))
            self.assertTrue(Path(artifacts.markdown_report).exists())
            self.assertTrue(Path(artifacts.mermaid_diagram).exists())
            self.assertTrue(Path(artifacts.json_report).exists())

    def test_config_validation_rejects_invalid_top_k(self) -> None:
        config = GNNExplainerConfig(top_k_nodes=0)
        with self.assertRaises(ValueError):
            config.validate()

