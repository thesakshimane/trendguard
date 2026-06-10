"""TensorBoard logging helpers for TrendGuard training."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class TensorBoardLogger:
    """Thin wrapper around TensorBoard's SummaryWriter."""

    log_dir: Path
    run_name: str = "graphsage"
    enabled: bool = True
    _writer: Any | None = None

    def __post_init__(self) -> None:
        self.log_dir = Path(self.log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def _ensure_writer(self) -> Any:
        """Create the underlying writer lazily so imports stay lightweight."""

        if not self.enabled:
            return None
        if self._writer is not None:
            return self._writer

        try:
            from torch.utils.tensorboard import SummaryWriter
        except Exception as exc:  # pragma: no cover - depends on runtime image
            raise RuntimeError(
                "TensorBoard support requires PyTorch with torch.utils.tensorboard installed."
            ) from exc

        self._writer = SummaryWriter(log_dir=str(self.log_dir / self.run_name))
        return self._writer

    def add_scalar(self, tag: str, value: float, step: int) -> None:
        writer = self._ensure_writer()
        if writer is not None:
            writer.add_scalar(tag, value, step)

    def add_text(self, tag: str, text: str, step: int = 0) -> None:
        writer = self._ensure_writer()
        if writer is not None:
            writer.add_text(tag, text, step)

    def add_hparams(self, hparams: dict[str, Any], metrics: dict[str, float]) -> None:
        writer = self._ensure_writer()
        if writer is not None:
            writer.add_hparams(hparams, metrics)

    def close(self) -> None:
        if self._writer is not None:
            self._writer.close()
            self._writer = None

