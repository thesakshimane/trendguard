"""GNNExplainer-based explanation utilities for TrendGuard.

This module converts model-specific explanation masks into a human-readable
report that highlights influential nodes, influential edges, and influential
features. It is designed so the pure ranking/reporting logic works even when
PyTorch or PyTorch Geometric are not installed in the current environment.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal, Sequence

HAS_TORCH = False
HAS_TORCH_GEOMETRIC = False

try:  # pragma: no cover - runtime dependency
    import torch

    HAS_TORCH = True
except Exception:  # pragma: no cover - import guard
    torch = None  # type: ignore[assignment]

try:  # pragma: no cover - runtime dependency
    from torch_geometric.explain import Explainer, GNNExplainer, ModelConfig

    HAS_TORCH_GEOMETRIC = True
except Exception:  # pragma: no cover - import guard
    Explainer = None  # type: ignore[assignment]
    GNNExplainer = None  # type: ignore[assignment]
    ModelConfig = None  # type: ignore[assignment]

TaskLevel = Literal["node", "graph"]
ExplainerMode = Literal["binary_classification", "multiclass_classification"]


@dataclass(frozen=True, slots=True)
class InfluenceNode:
    """Ranked explanation entry for a node."""

    node_id: str
    node_type: str
    score: float
    label: str = ""
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class InfluenceEdge:
    """Ranked explanation entry for an edge."""

    source_id: str
    target_id: str
    edge_type: str
    score: float
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class FeatureImportance:
    """Ranked explanation entry for a node or graph feature."""

    feature_name: str
    score: float
    description: str = ""


@dataclass(frozen=True, slots=True)
class GNNExplainerConfig:
    """Configuration for the TrendGuard GNNExplainer module."""

    task_level: TaskLevel = "graph"
    model_mode: ExplainerMode = "multiclass_classification"
    epochs: int = 100
    learning_rate: float = 0.01
    top_k_nodes: int = 12
    top_k_edges: int = 12
    top_k_features: int = 12
    node_threshold: float = 0.0
    edge_threshold: float = 0.0
    feature_threshold: float = 0.0
    artifact_dir: Path = field(default_factory=lambda: Path("ml/artifacts/explanations"))
    run_name: str = "gnnexplainer"

    def validate(self) -> None:
        if self.task_level not in {"node", "graph"}:
            raise ValueError("task_level must be 'node' or 'graph'")
        if self.model_mode not in {"binary_classification", "multiclass_classification"}:
            raise ValueError("model_mode must be a classification mode")
        if self.epochs < 1:
            raise ValueError("epochs must be at least 1")
        if self.learning_rate <= 0:
            raise ValueError("learning_rate must be positive")
        if self.top_k_nodes < 1 or self.top_k_edges < 1 or self.top_k_features < 1:
            raise ValueError("top_k settings must be at least 1")
        if self.node_threshold < 0 or self.edge_threshold < 0 or self.feature_threshold < 0:
            raise ValueError("thresholds must be non-negative")


@dataclass(frozen=True, slots=True)
class VisualizationArtifacts:
    """Filesystem paths for generated explainability visualizations."""

    output_dir: str
    markdown_report: str
    mermaid_diagram: str
    json_report: str


@dataclass(frozen=True, slots=True)
class GNNExplanation:
    """Structured explanation for a TrendGuard prediction."""

    predicted_label: str
    predicted_class: int | None
    predicted_probability: float | None
    task_level: TaskLevel
    influential_nodes: tuple[InfluenceNode, ...]
    influential_edges: tuple[InfluenceEdge, ...]
    influential_features: tuple[FeatureImportance, ...]
    summary: str
    academic_summary: str
    visualization: dict[str, Any]
    raw_explanation: dict[str, Any] = field(default_factory=dict)


def _serialize_value(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "__dict__") and not isinstance(value, (str, bytes, bytearray)):
        return {key: _serialize_value(inner) for key, inner in vars(value).items() if not key.startswith("_")}
    if isinstance(value, dict):
        return {key: _serialize_value(inner) for key, inner in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize_value(inner) for inner in value]
    return value


class GNNExplainerModule:
    """Turn GNNExplainer outputs into ranked, readable explanations."""

    def __init__(self, config: GNNExplainerConfig | None = None, *, logger: logging.Logger | None = None) -> None:
        self.config = config or GNNExplainerConfig()
        self.config.validate()
        self.logger = logger or logging.getLogger(__name__)

    def explain(
        self,
        model: Any,
        graph_data: Any,
        *,
        target_index: int | None = None,
        target_label: str | None = None,
        predicted_class: int | None = None,
        predicted_probability: float | None = None,
        feature_names: Sequence[str] | None = None,
        node_lookup: dict[int, dict[str, Any]] | None = None,
        edge_lookup: dict[int, dict[str, Any]] | None = None,
    ) -> GNNExplanation:
        """Run GNNExplainer if available and format the result."""

        raw = self._run_pyg_explainer(model, graph_data, target_index=target_index)
        return self.compose_explanation(
            raw_explanation=raw,
            target_label=target_label,
            predicted_class=predicted_class,
            predicted_probability=predicted_probability,
            feature_names=feature_names,
            node_lookup=node_lookup,
            edge_lookup=edge_lookup,
        )

    def compose_explanation(
        self,
        *,
        raw_explanation: dict[str, Any],
        target_label: str | None = None,
        predicted_class: int | None = None,
        predicted_probability: float | None = None,
        feature_names: Sequence[str] | None = None,
        node_lookup: dict[int, dict[str, Any]] | None = None,
        edge_lookup: dict[int, dict[str, Any]] | None = None,
    ) -> GNNExplanation:
        """Convert masks and raw metadata into ranked explanation objects."""

        node_scores = self._extract_node_scores(raw_explanation, node_lookup=node_lookup)
        edge_scores = self._extract_edge_scores(raw_explanation, edge_lookup=edge_lookup)
        feature_scores = self._extract_feature_scores(raw_explanation, feature_names=feature_names)

        influential_nodes = tuple(
            sorted(
                [node for node in node_scores if node.score >= self.config.node_threshold],
                key=lambda item: item.score,
                reverse=True,
            )[: self.config.top_k_nodes]
        )
        influential_edges = tuple(
            sorted(
                [edge for edge in edge_scores if edge.score >= self.config.edge_threshold],
                key=lambda item: item.score,
                reverse=True,
            )[: self.config.top_k_edges]
        )
        influential_features = tuple(
            sorted(
                [feature for feature in feature_scores if feature.score >= self.config.feature_threshold],
                key=lambda item: item.score,
                reverse=True,
            )[: self.config.top_k_features]
        )

        predicted_label = target_label or self._label_from_class(predicted_class)
        summary = self._build_summary(predicted_label, influential_nodes, influential_edges, influential_features)
        academic_summary = self._build_academic_summary(
            predicted_label=predicted_label,
            predicted_class=predicted_class,
            predicted_probability=predicted_probability,
            influential_nodes=influential_nodes,
            influential_edges=influential_edges,
            influential_features=influential_features,
        )
        visualization = self._build_visualization_payload(
            predicted_label=predicted_label,
            influential_nodes=influential_nodes,
            influential_edges=influential_edges,
            influential_features=influential_features,
        )

        return GNNExplanation(
            predicted_label=predicted_label,
            predicted_class=predicted_class,
            predicted_probability=predicted_probability,
            task_level=self.config.task_level,
            influential_nodes=influential_nodes,
            influential_edges=influential_edges,
            influential_features=influential_features,
            summary=summary,
            academic_summary=academic_summary,
            visualization=visualization,
            raw_explanation=_serialize_value(raw_explanation),
        )

    def save_explanation_artifacts(
        self,
        explanation: GNNExplanation,
        *,
        output_dir: str | Path | None = None,
    ) -> VisualizationArtifacts:
        """Persist Markdown, Mermaid, and JSON explanation artifacts."""

        from .visualization import ExplanationVisualizer

        visualizer = ExplanationVisualizer()
        report_dir = Path(output_dir) if output_dir is not None else self.config.artifact_dir
        return visualizer.save_artifacts(explanation, output_dir=report_dir)

    def _run_pyg_explainer(self, model: Any, graph_data: Any, *, target_index: int | None) -> dict[str, Any]:
        """Run PyG's GNNExplainer when the optional dependency is available."""

        if not (HAS_TORCH and HAS_TORCH_GEOMETRIC):
            raise RuntimeError(
                "PyTorch and PyTorch Geometric are required to run GNNExplainer. "
                "Use compose_explanation(...) with precomputed masks in environments "
                "where the ML stack is not installed."
            )

        if self.config.task_level == "graph":
            model_config = ModelConfig(
                mode=self.config.model_mode,
                task_level="graph",
                return_type="raw",
            )
        else:
            model_config = ModelConfig(
                mode=self.config.model_mode,
                task_level="node",
                return_type="raw",
            )

        explainer = Explainer(
            model=model,
            algorithm=GNNExplainer(epochs=self.config.epochs, lr=self.config.learning_rate),
            explanation_type="model",
            model_config=model_config,
            node_mask_type="attributes",
            edge_mask_type="object",
        )

        if self.config.task_level == "graph":
            explanation = explainer(graph_data.x, graph_data.edge_index, batch=getattr(graph_data, "batch", None))
        else:
            if target_index is None:
                raise ValueError("target_index is required for node-level explanations")
            explanation = explainer(graph_data.x, graph_data.edge_index, index=target_index)

        return self._serialize_pyg_explanation(explanation)

    def _serialize_pyg_explanation(self, explanation: Any) -> dict[str, Any]:
        """Serialize a PyG explanation object into plain Python data."""

        payload: dict[str, Any] = {}
        for key in ("node_mask", "edge_mask", "feature_mask", "node_index", "edge_index"):
            if hasattr(explanation, key):
                value = getattr(explanation, key)
                if hasattr(value, "detach"):
                    value = value.detach().cpu().tolist()
                payload[key] = _serialize_value(value)
        if hasattr(explanation, "get_explanation_dict"):
            payload["explanation_dict"] = _serialize_value(explanation.get_explanation_dict())
        return payload

    def _extract_node_scores(
        self,
        raw_explanation: dict[str, Any],
        *,
        node_lookup: dict[int, dict[str, Any]] | None,
    ) -> list[InfluenceNode]:
        values = self._coerce_scores(raw_explanation.get("node_mask"))
        if not values and node_lookup:
            values = [0.0 for _ in node_lookup]

        nodes: list[InfluenceNode] = []
        lookup = node_lookup or {}
        for index, score in enumerate(values):
            metadata = lookup.get(index, {})
            nodes.append(
                InfluenceNode(
                    node_id=str(metadata.get("id", f"node_{index}")),
                    node_type=str(metadata.get("node_type", "unknown")),
                    score=float(score),
                    label=str(metadata.get("label", metadata.get("name", ""))),
                    attributes={key: value for key, value in metadata.items() if key not in {"id", "node_type", "label", "name"}},
                )
            )
        return nodes

    def _extract_edge_scores(
        self,
        raw_explanation: dict[str, Any],
        *,
        edge_lookup: dict[int, dict[str, Any]] | None,
    ) -> list[InfluenceEdge]:
        values = self._coerce_scores(raw_explanation.get("edge_mask"))
        if not values and edge_lookup:
            values = [0.0 for _ in edge_lookup]

        edges: list[InfluenceEdge] = []
        lookup = edge_lookup or {}
        for index, score in enumerate(values):
            metadata = lookup.get(index, {})
            edges.append(
                InfluenceEdge(
                    source_id=str(metadata.get("source_id", f"src_{index}")),
                    target_id=str(metadata.get("target_id", f"dst_{index}")),
                    edge_type=str(metadata.get("edge_type", "unknown")),
                    score=float(score),
                    attributes={key: value for key, value in metadata.items() if key not in {"source_id", "target_id", "edge_type"}},
                )
            )
        return edges

    def _extract_feature_scores(
        self,
        raw_explanation: dict[str, Any],
        *,
        feature_names: Sequence[str] | None,
    ) -> list[FeatureImportance]:
        values = self._coerce_scores(raw_explanation.get("feature_mask"))
        if not values:
            return []

        features: list[FeatureImportance] = []
        for index, score in enumerate(values):
            name = feature_names[index] if feature_names and index < len(feature_names) else f"feature_{index}"
            features.append(FeatureImportance(feature_name=str(name), score=float(score)))
        return features

    def _coerce_scores(self, values: Any) -> list[float]:
        if values is None:
            return []
        if hasattr(values, "detach"):
            values = values.detach().cpu().tolist()
        if isinstance(values, (int, float)):
            return [float(values)]
        if isinstance(values, dict):
            ordered = list(values.values())
            return [float(item) for item in ordered]
        if isinstance(values, (list, tuple)):
            flattened: list[float] = []
            for item in values:
                if isinstance(item, (list, tuple)):
                    flattened.extend(float(inner) for inner in item)
                else:
                    flattened.append(float(item))
            return flattened
        return []

    def _build_summary(
        self,
        predicted_label: str,
        influential_nodes: Sequence[InfluenceNode],
        influential_edges: Sequence[InfluenceEdge],
        influential_features: Sequence[FeatureImportance],
    ) -> str:
        node_part = ", ".join(node.label or node.node_id for node in influential_nodes[:3]) or "no nodes"
        edge_part = ", ".join(edge.edge_type for edge in influential_edges[:3]) or "no edges"
        feature_part = ", ".join(feature.feature_name for feature in influential_features[:3]) or "no features"
        return (
            f"Prediction: {predicted_label}. "
            f"Top nodes: {node_part}. "
            f"Top edges: {edge_part}. "
            f"Top features: {feature_part}."
        )

    def _build_academic_summary(
        self,
        *,
        predicted_label: str,
        predicted_class: int | None,
        predicted_probability: float | None,
        influential_nodes: Sequence[InfluenceNode],
        influential_edges: Sequence[InfluenceEdge],
        influential_features: Sequence[FeatureImportance],
    ) -> str:
        node_list = self._format_ranked_items(influential_nodes, item_kind="nodes")
        edge_list = self._format_ranked_items(influential_edges, item_kind="edges")
        feature_list = self._format_ranked_items(influential_features, item_kind="features")
        probability_text = (
            f" The model assigned probability {predicted_probability:.4f}."
            if predicted_probability is not None
            else ""
        )
        class_text = f" Predicted class index: {predicted_class}." if predicted_class is not None else ""
        return (
            f"GNNExplainer isolates the local evidence that most influenced the {predicted_label} decision."
            f"{class_text}{probability_text} "
            f"Influential nodes were {node_list}. "
            f"Influential edges were {edge_list}. "
            f"Key features were {feature_list}. "
            "This supports an academic presentation by linking the final class decision to interpretable graph evidence."
        )

    def _format_ranked_items(self, items: Sequence[Any], *, item_kind: str) -> str:
        if not items:
            return f"no {item_kind}"
        rendered: list[str] = []
        for item in items[:3]:
            if hasattr(item, "label") and getattr(item, "label"):
                rendered.append(f"{getattr(item, 'label')} ({getattr(item, 'score'):.3f})")
            elif hasattr(item, "feature_name"):
                rendered.append(f"{getattr(item, 'feature_name')} ({getattr(item, 'score'):.3f})")
            else:
                rendered.append(f"{getattr(item, 'node_id', getattr(item, 'edge_type', 'item'))} ({getattr(item, 'score'):.3f})")
        return ", ".join(rendered)

    def _build_visualization_payload(
        self,
        *,
        predicted_label: str,
        influential_nodes: Sequence[InfluenceNode],
        influential_edges: Sequence[InfluenceEdge],
        influential_features: Sequence[FeatureImportance],
    ) -> dict[str, Any]:
        from .visualization import ExplanationVisualizer

        visualizer = ExplanationVisualizer()
        return {
            "predicted_label": predicted_label,
            "mermaid": visualizer.build_mermaid_diagram(
                predicted_label=predicted_label,
                influential_nodes=influential_nodes,
                influential_edges=influential_edges,
            ),
            "node_table": visualizer.build_node_table(influential_nodes),
            "edge_table": visualizer.build_edge_table(influential_edges),
            "feature_table": visualizer.build_feature_table(influential_features),
        }

    def _label_from_class(self, predicted_class: int | None) -> str:
        if predicted_class is None:
            return "unknown"
        return "organic" if predicted_class == 0 else "artificially amplified"

