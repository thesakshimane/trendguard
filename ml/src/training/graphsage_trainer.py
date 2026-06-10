"""Training loop for the TrendGuard GraphSAGE model.

This module provides:

- multi-layer GraphSAGE training
- early stopping
- TensorBoard logging
- best-checkpoint saving

The implementation uses lazy imports for PyTorch and PyTorch Geometric so the
code base remains importable in lightweight environments.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

from models.graphsage import GraphSAGEConfig, GraphSAGEModel

from .checkpointing import CheckpointManager
from .early_stopping import EarlyStopping
from .tensorboard import TensorBoardLogger


@dataclass(frozen=True, slots=True)
class TrainingConfig:
    """Training hyperparameters and artifact locations."""

    epochs: int = 50
    learning_rate: float = 1e-3
    weight_decay: float = 5e-4
    patience: int = 10
    min_delta: float = 0.0
    grad_clip_norm: float = 1.0
    checkpoint_dir: Path = field(default_factory=lambda: Path("ml/artifacts/checkpoints"))
    log_dir: Path = field(default_factory=lambda: Path("ml/artifacts/tensorboard"))
    run_name: str = "graphsage"
    device: str | None = None
    log_every_n_steps: int = 50

    def validate(self) -> None:
        if self.epochs < 1:
            raise ValueError("epochs must be at least 1")
        if self.learning_rate <= 0:
            raise ValueError("learning_rate must be positive")
        if self.weight_decay < 0:
            raise ValueError("weight_decay must be non-negative")
        if self.patience < 1:
            raise ValueError("patience must be at least 1")
        if self.min_delta < 0:
            raise ValueError("min_delta must be non-negative")
        if self.grad_clip_norm <= 0:
            raise ValueError("grad_clip_norm must be positive")
        if self.log_every_n_steps < 1:
            raise ValueError("log_every_n_steps must be at least 1")


@dataclass(frozen=True, slots=True)
class TrainingHistory:
    """Record of training and validation metrics across epochs."""

    epochs: tuple[int, ...]
    train_loss: tuple[float, ...]
    val_loss: tuple[float, ...]
    train_accuracy: tuple[float, ...] = ()
    val_accuracy: tuple[float, ...] = ()
    best_epoch: int | None = None
    best_metric: float | None = None


class GraphSAGETrainer:
    """Train a GraphSAGE model with early stopping and checkpointing."""

    def __init__(
        self,
        config: TrainingConfig | None = None,
        *,
        logger: logging.Logger | None = None,
        early_stopping: EarlyStopping | None = None,
        checkpoint_manager: CheckpointManager | None = None,
        tensorboard_logger: TensorBoardLogger | None = None,
    ) -> None:
        self.config = config or TrainingConfig()
        self.config.validate()
        self.logger = logger or logging.getLogger(__name__)
        self.early_stopping = early_stopping or EarlyStopping(
            patience=self.config.patience,
            min_delta=self.config.min_delta,
            mode="min",
        )
        self.checkpoint_manager = checkpoint_manager or CheckpointManager(self.config.checkpoint_dir)
        self.tensorboard_logger = tensorboard_logger or TensorBoardLogger(self.config.log_dir, run_name=self.config.run_name)

    def fit(
        self,
        model: GraphSAGEModel,
        train_loader: Iterable[Any],
        val_loader: Iterable[Any],
        criterion: Any,
        *,
        optimizer: Any | None = None,
        scheduler: Any | None = None,
        model_config: GraphSAGEConfig | None = None,
    ) -> TrainingHistory:
        """Train the model and return the metric history."""

        torch = self._require_torch()
        model = self._move_to_device(model)
        optimizer = optimizer or self._build_optimizer(torch, model)

        epochs: list[int] = []
        train_losses: list[float] = []
        val_losses: list[float] = []
        train_accuracies: list[float] = []
        val_accuracies: list[float] = []

        self.tensorboard_logger.add_text("run/config", f"{asdict(self.config)}", 0)
        if model_config is not None:
            self.tensorboard_logger.add_text("model/config", model_config.architecture_summary(), 0)

        best_metric: float | None = None
        for epoch in range(1, self.config.epochs + 1):
            train_loss, train_accuracy = self._run_epoch(model, train_loader, criterion, optimizer, train=True)
            val_loss, val_accuracy = self._run_epoch(model, val_loader, criterion, optimizer=None, train=False)

            if scheduler is not None:
                scheduler.step(val_loss)

            epochs.append(epoch)
            train_losses.append(train_loss)
            val_losses.append(val_loss)
            train_accuracies.append(train_accuracy)
            val_accuracies.append(val_accuracy)

            self.tensorboard_logger.add_scalar("loss/train", train_loss, epoch)
            self.tensorboard_logger.add_scalar("loss/val", val_loss, epoch)
            self.tensorboard_logger.add_scalar("accuracy/train", train_accuracy, epoch)
            self.tensorboard_logger.add_scalar("accuracy/val", val_accuracy, epoch)

            improved = self.early_stopping.update(val_loss, epoch)
            if improved:
                best_metric = val_loss
                metadata = self.checkpoint_manager.build_metadata(
                    epoch=epoch,
                    metric_name="val_loss",
                    metric_value=val_loss,
                    model_config=model_config or self.config,
                    extra={
                        "train_loss": train_loss,
                        "val_accuracy": val_accuracy,
                        "train_accuracy": train_accuracy,
                    },
                )
                self.checkpoint_manager.save_model_state(model=model, optimizer=optimizer, metadata=metadata)
                self.logger.info("Saved improved checkpoint at epoch %s", epoch)
            else:
                self.logger.info(
                    "Epoch %s completed without improvement. bad_epochs=%s/%s",
                    epoch,
                    self.early_stopping.bad_epochs,
                    self.early_stopping.patience,
                )

            if self.early_stopping.should_stop:
                self.logger.info("Early stopping triggered at epoch %s", epoch)
                break

        self.tensorboard_logger.add_text("run/status", "training_complete", len(epochs))
        self.tensorboard_logger.close()

        return TrainingHistory(
            epochs=tuple(epochs),
            train_loss=tuple(train_losses),
            val_loss=tuple(val_losses),
            train_accuracy=tuple(train_accuracies),
            val_accuracy=tuple(val_accuracies),
            best_epoch=self.early_stopping.best_epoch,
            best_metric=best_metric,
        )

    def evaluate(self, model: GraphSAGEModel, data_loader: Iterable[Any], criterion: Any) -> dict[str, float]:
        """Evaluate a model without updating weights."""

        _, metrics = self._run_epoch(model, data_loader, criterion, optimizer=None, train=False, return_metrics=True)
        return metrics

    def predict(self, model: GraphSAGEModel, data_loader: Iterable[Any]) -> list[Any]:
        """Generate predictions for a data loader."""

        torch = self._require_torch()
        model = self._move_to_device(model)
        model.eval()
        predictions: list[Any] = []
        with torch.no_grad():
            for batch in data_loader:
                batch = self._move_batch_to_device(batch)
                logits = self._forward_batch(model, batch)
                predictions.extend(self._extract_predictions(logits))
        return predictions

    def _run_epoch(
        self,
        model: GraphSAGEModel,
        data_loader: Iterable[Any],
        criterion: Any,
        optimizer: Any | None,
        *,
        train: bool,
        return_metrics: bool = False,
    ) -> tuple[float, float] | tuple[float, dict[str, float]]:
        torch = self._require_torch()
        model = self._move_to_device(model)
        total_loss = 0.0
        total_correct = 0
        total_examples = 0

        model.train(mode=train)
        for step, batch in enumerate(data_loader, start=1):
            batch = self._move_batch_to_device(batch)
            if train:
                assert optimizer is not None
                optimizer.zero_grad(set_to_none=True)

            logits = self._forward_batch(model, batch)
            targets = self._extract_targets(batch)
            loss = criterion(logits, targets)

            if train:
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), self.config.grad_clip_norm)
                optimizer.step()

            batch_size = self._batch_size(batch, targets)
            total_loss += float(loss.item()) * batch_size
            total_correct += self._count_correct_predictions(logits, targets)
            total_examples += batch_size

            if train and step % self.config.log_every_n_steps == 0:
                self.logger.debug("Training step %s loss=%.6f", step, float(loss.item()))

        average_loss = total_loss / total_examples if total_examples else 0.0
        accuracy = total_correct / total_examples if total_examples else 0.0
        if return_metrics:
            return average_loss, {"loss": average_loss, "accuracy": accuracy}
        return average_loss, accuracy

    def _build_optimizer(self, torch: Any, model: GraphSAGEModel) -> Any:
        return torch.optim.Adam(model.parameters(), lr=self.config.learning_rate, weight_decay=self.config.weight_decay)

    def _require_torch(self) -> Any:
        try:
            import torch
        except Exception as exc:  # pragma: no cover - depends on runtime image
            raise RuntimeError("PyTorch is required for GraphSAGE training.") from exc
        return torch

    def _move_to_device(self, model: GraphSAGEModel) -> GraphSAGEModel:
        torch = self._require_torch()
        device = self._resolve_device(torch)
        return model.to(device)

    def _move_batch_to_device(self, batch: Any) -> Any:
        device = self._resolve_device(self._require_torch())
        if hasattr(batch, "to"):
            return batch.to(device)
        return batch

    def _resolve_device(self, torch: Any) -> Any:
        if self.config.device is not None:
            return torch.device(self.config.device)
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def _forward_batch(self, model: GraphSAGEModel, batch: Any) -> Any:
        if hasattr(batch, "edge_index"):
            x = getattr(batch, "x")
            edge_index = getattr(batch, "edge_index")
            batch_vector = getattr(batch, "batch", None)
            return model(x, edge_index, batch=batch_vector)
        raise AttributeError("Batch object must expose x and edge_index attributes.")

    def _extract_targets(self, batch: Any) -> Any:
        if hasattr(batch, "y"):
            return getattr(batch, "y")
        raise AttributeError("Batch object must expose y attribute.")

    def _batch_size(self, batch: Any, targets: Any) -> int:
        if hasattr(targets, "shape") and len(targets.shape) > 0:
            return int(targets.shape[0])
        if hasattr(batch, "num_graphs"):
            return int(getattr(batch, "num_graphs"))
        if hasattr(batch, "batch"):
            batch_vector = getattr(batch, "batch")
            return int(batch_vector.max().item()) + 1 if len(batch_vector) > 0 else 1
        return 1

    def _count_correct_predictions(self, logits: Any, targets: Any) -> int:
        torch = self._require_torch()
        predictions = logits.argmax(dim=-1)
        targets = targets.view(-1).long()
        return int((predictions.view(-1) == targets).sum().item())

    def _extract_predictions(self, logits: Any) -> list[Any]:
        torch = self._require_torch()
        predictions = logits.argmax(dim=-1)
        return predictions.detach().cpu().tolist()

