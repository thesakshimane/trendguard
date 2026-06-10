"""Early stopping logic for TrendGuard training runs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class EarlyStopping:
    """Track validation metrics and stop training when progress stalls."""

    patience: int = 10
    min_delta: float = 0.0
    mode: str = "min"
    best_metric: float | None = None
    best_epoch: int | None = None
    bad_epochs: int = 0
    should_stop: bool = False

    def validate(self) -> None:
        """Validate configuration before use."""

        if self.patience < 1:
            raise ValueError("patience must be at least 1")
        if self.min_delta < 0.0:
            raise ValueError("min_delta must be non-negative")
        if self.mode not in {"min", "max"}:
            raise ValueError("mode must be 'min' or 'max'")

    def update(self, metric: float, epoch: int) -> bool:
        """Update the monitor with a new metric value.

        Returns True if the metric improved.
        """

        self.validate()
        improved = self._is_improvement(metric)
        if improved:
            self.best_metric = metric
            self.best_epoch = epoch
            self.bad_epochs = 0
            self.should_stop = False
            return True

        self.bad_epochs += 1
        if self.bad_epochs >= self.patience:
            self.should_stop = True
        return False

    def _is_improvement(self, metric: float) -> bool:
        if self.best_metric is None:
            return True
        if self.mode == "min":
            return metric < (self.best_metric - self.min_delta)
        return metric > (self.best_metric + self.min_delta)

