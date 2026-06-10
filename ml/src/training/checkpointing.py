"""Checkpoint management for TrendGuard model training."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any


def _serialize_config(config: Any) -> dict[str, Any]:
    """Convert dataclasses or plain objects into JSON-friendly metadata."""

    if is_dataclass(config):
        return asdict(config)
    if isinstance(config, dict):
        return dict(config)
    if hasattr(config, "__dict__"):
        return {key: value for key, value in vars(config).items() if not key.startswith("_")}
    return {"value": str(config)}


@dataclass(slots=True)
class CheckpointManager:
    """Persist best-model checkpoints and metadata to disk."""

    checkpoint_dir: Path
    checkpoint_name: str = "graphsage_best.pt"
    metadata_name: str = "graphsage_best.json"

    def __post_init__(self) -> None:
        self.checkpoint_dir = Path(self.checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

    @property
    def checkpoint_path(self) -> Path:
        return self.checkpoint_dir / self.checkpoint_name

    @property
    def metadata_path(self) -> Path:
        return self.checkpoint_dir / self.metadata_name

    def build_metadata(
        self,
        *,
        epoch: int,
        metric_name: str,
        metric_value: float,
        model_config: Any,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build a structured metadata payload for the checkpoint."""

        payload = {
            "epoch": epoch,
            "metric_name": metric_name,
            "metric_value": metric_value,
            "model_config": _serialize_config(model_config),
        }
        if extra:
            payload["extra"] = dict(extra)
        return payload

    def save_metadata(self, metadata: dict[str, Any]) -> Path:
        """Persist checkpoint metadata as JSON."""

        self.metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
        return self.metadata_path

    def save_model_state(self, *, model: Any, optimizer: Any | None, metadata: dict[str, Any]) -> Path:
        """Persist model and optimizer state using torch.save."""

        try:
            import torch
        except Exception as exc:  # pragma: no cover - depends on runtime image
            raise RuntimeError("PyTorch is required to save checkpoints.") from exc

        payload = {
            "model_state_dict": model.state_dict(),
            "metadata": metadata,
        }
        if optimizer is not None:
            payload["optimizer_state_dict"] = optimizer.state_dict()

        torch.save(payload, self.checkpoint_path)
        self.save_metadata(metadata)
        return self.checkpoint_path

