"""Model implementations for TrendGuard."""

from .graphsage import GraphSAGEConfig, GraphSAGEModel, HAS_TORCH, HAS_TORCH_GEOMETRIC

__all__ = [
    "GraphSAGEConfig",
    "GraphSAGEModel",
    "HAS_TORCH",
    "HAS_TORCH_GEOMETRIC",
]

