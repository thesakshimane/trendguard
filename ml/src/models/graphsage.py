"""GraphSAGE model for TrendGuard.

This module is designed to be import-safe in lightweight environments. If
PyTorch and PyTorch Geometric are installed, it exposes a fully functional
multi-layer GraphSAGE classifier with BatchNorm, Dropout, and optional graph
pooling. If the dependencies are missing, the configuration helpers and
architecture utilities still work, while model instantiation raises a clear
runtime error.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

HAS_TORCH = False
HAS_TORCH_GEOMETRIC = False

try:  # pragma: no cover - availability depends on the runtime image
    import torch
    from torch import nn
    from torch.nn import functional as F

    HAS_TORCH = True
except Exception:  # pragma: no cover - import guard
    torch = None  # type: ignore[assignment]
    nn = None  # type: ignore[assignment]
    F = None  # type: ignore[assignment]

try:  # pragma: no cover - availability depends on the runtime image
    from torch_geometric.nn import SAGEConv, global_add_pool, global_max_pool, global_mean_pool

    HAS_TORCH_GEOMETRIC = True
except Exception:  # pragma: no cover - import guard
    SAGEConv = None  # type: ignore[assignment]
    global_add_pool = None  # type: ignore[assignment]
    global_max_pool = None  # type: ignore[assignment]
    global_mean_pool = None  # type: ignore[assignment]


PoolingStrategy = Literal["mean", "sum", "max"]


@dataclass(frozen=True, slots=True)
class GraphSAGEConfig:
    """Configuration for the GraphSAGE encoder and classifier head."""

    input_dim: int
    hidden_dims: tuple[int, ...] = (128, 64)
    output_dim: int = 2
    dropout: float = 0.3
    use_batch_norm: bool = True
    pooling: PoolingStrategy = "mean"
    activation: str = "relu"
    bias: bool = True
    normalize_embeddings: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        """Validate configuration values before model construction."""

        if self.input_dim <= 0:
            raise ValueError("input_dim must be greater than zero")
        if not self.hidden_dims:
            raise ValueError("hidden_dims must contain at least one layer")
        if any(dim <= 0 for dim in self.hidden_dims):
            raise ValueError("hidden_dims must contain positive integers")
        if self.output_dim <= 0:
            raise ValueError("output_dim must be greater than zero")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout must be in the range [0, 1)")
        if self.pooling not in {"mean", "sum", "max"}:
            raise ValueError("pooling must be one of: mean, sum, max")
        if self.activation.lower() != "relu":
            raise ValueError("Only ReLU activation is currently implemented")

    def layer_dimensions(self) -> tuple[int, ...]:
        """Return the full layer dimension chain used by the encoder."""

        return (self.input_dim, *self.hidden_dims, self.output_dim)

    def architecture_summary(self) -> str:
        """Render a compact textual summary of the model architecture."""

        dims = " -> ".join(str(dim) for dim in self.layer_dimensions())
        return (
            f"GraphSAGE({dims}), pooling={self.pooling}, "
            f"batch_norm={self.use_batch_norm}, dropout={self.dropout}"
        )


if HAS_TORCH and HAS_TORCH_GEOMETRIC:

    class GraphSAGEModel(nn.Module):
        """Multi-layer GraphSAGE network with optional graph-level pooling."""

        def __init__(self, config: GraphSAGEConfig) -> None:
            super().__init__()
            config.validate()
            self.config = config
            self.activation = nn.ReLU()
            self.dropout = nn.Dropout(config.dropout)
            self.convs = nn.ModuleList()
            self.norms = nn.ModuleList()

            layer_dims = config.layer_dimensions()
            encoder_dims = layer_dims[:-1]
            hidden_dims = layer_dims[1:-1]
            for in_dim, out_dim in zip(encoder_dims, hidden_dims, strict=True):
                self.convs.append(SAGEConv(in_dim, out_dim, bias=config.bias))
                if config.use_batch_norm:
                    self.norms.append(nn.BatchNorm1d(out_dim))

            self.classifier = nn.Linear(layer_dims[-2], config.output_dim, bias=config.bias)

        def encode(
            self,
            x: Any,
            edge_index: Any,
            edge_weight: Any | None = None,
        ) -> Any:
            """Return node embeddings after the GraphSAGE encoder stack."""

            del edge_weight  # GraphSAGEConv uses edge_index; the argument is kept for API compatibility.
            for layer_index, conv in enumerate(self.convs):
                x = conv(x, edge_index)
                if self.config.use_batch_norm:
                    x = self.norms[layer_index](x)
                x = self.activation(x)
                x = self.dropout(x)
            if self.config.normalize_embeddings:
                x = F.normalize(x, p=2.0, dim=-1)
            return x

        def _pool(self, embeddings: Any, batch: Any) -> Any:
            """Pool node embeddings into graph embeddings."""

            if self.config.pooling == "mean":
                return global_mean_pool(embeddings, batch)
            if self.config.pooling == "sum":
                return global_add_pool(embeddings, batch)
            if self.config.pooling == "max":
                return global_max_pool(embeddings, batch)
            raise ValueError(f"Unsupported pooling strategy: {self.config.pooling}")

        def forward(self, x: Any, edge_index: Any, batch: Any | None = None, edge_weight: Any | None = None) -> Any:
            """Compute logits for node-level or graph-level classification."""

            embeddings = self.encode(x, edge_index, edge_weight=edge_weight)
            if batch is not None:
                embeddings = self._pool(embeddings, batch)
            return self.classifier(embeddings)

        def architecture_summary(self) -> str:
            return self.config.architecture_summary()

else:

    class GraphSAGEModel:  # type: ignore[no-redef]
        """Placeholder used when PyTorch or PyG is unavailable."""

        def __init__(self, *_: Any, **__: Any) -> None:
            raise RuntimeError(
                "PyTorch and PyTorch Geometric are required to instantiate GraphSAGEModel. "
                "Install torch and torch-geometric, then import this module again."
            )

