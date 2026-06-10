from __future__ import annotations

import tempfile
from pathlib import Path
from unittest import TestCase

from models.graphsage import GraphSAGEConfig, GraphSAGEModel, HAS_TORCH
from training.checkpointing import CheckpointManager
from training.early_stopping import EarlyStopping
from training.graphsage_trainer import TrainingConfig


class GraphSAGEUnitTests(TestCase):
    def test_graphsage_config_layer_dimensions(self) -> None:
        config = GraphSAGEConfig(input_dim=16, hidden_dims=(32, 16), output_dim=2, dropout=0.25)
        self.assertEqual(config.layer_dimensions(), (16, 32, 16, 2))
        self.assertIn("GraphSAGE(16 -> 32 -> 16 -> 2)", config.architecture_summary())

    def test_graphsage_config_validation_rejects_invalid_dropout(self) -> None:
        config = GraphSAGEConfig(input_dim=16, hidden_dims=(32, 16), output_dim=2, dropout=1.0)
        with self.assertRaises(ValueError):
            config.validate()

    def test_early_stopping_triggers_after_patience_is_exhausted(self) -> None:
        early_stopping = EarlyStopping(patience=2, min_delta=0.01, mode="min")
        self.assertTrue(early_stopping.update(1.0, 1))
        self.assertTrue(early_stopping.update(0.9, 2))
        self.assertFalse(early_stopping.update(0.905, 3))
        self.assertTrue(early_stopping.update(0.906, 4) is False)
        self.assertTrue(early_stopping.should_stop)
        self.assertEqual(early_stopping.best_epoch, 2)
        self.assertEqual(early_stopping.best_metric, 0.9)

    def test_checkpoint_manager_builds_paths_and_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manager = CheckpointManager(Path(tmp))
            metadata = manager.build_metadata(
                epoch=3,
                metric_name="val_loss",
                metric_value=0.42,
                model_config=GraphSAGEConfig(input_dim=8, hidden_dims=(16,), output_dim=2),
                extra={"note": "unit-test"},
            )

            self.assertEqual(manager.checkpoint_path.name, "graphsage_best.pt")
            self.assertEqual(manager.metadata_path.name, "graphsage_best.json")
            self.assertEqual(metadata["epoch"], 3)
            self.assertEqual(metadata["metric_name"], "val_loss")
            self.assertEqual(metadata["extra"]["note"], "unit-test")

            metadata_path = manager.save_metadata(metadata)
            self.assertTrue(metadata_path.exists())

    def test_model_placeholder_raises_without_torch(self) -> None:
        if HAS_TORCH:
            self.skipTest("PyTorch is installed in this environment; placeholder path does not apply.")

        with self.assertRaises(RuntimeError):
            GraphSAGEModel(GraphSAGEConfig(input_dim=8, hidden_dims=(16,), output_dim=2))

    def test_training_config_validation(self) -> None:
        config = TrainingConfig(epochs=5, learning_rate=1e-3, patience=2, grad_clip_norm=1.0, log_every_n_steps=5)
        config.validate()

