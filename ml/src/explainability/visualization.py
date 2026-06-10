"""Visualization helpers for TrendGuard GNNExplainer outputs."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

from .gnnexplainer import FeatureImportance, GNNExplanation, InfluenceEdge, InfluenceNode, VisualizationArtifacts


def _safe_mermaid_id(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_]+", "_", value.strip())
    slug = re.sub(r"_+", "_", slug).strip("_")
    return slug or "node"


def _escape_mermaid_label(value: str) -> str:
    return value.replace('"', "'").replace("\n", " ")


@dataclass(frozen=True, slots=True)
class ExplanationVisualizer:
    """Build text-based visualizations and persist them to disk."""

    logger: logging.Logger | None = None

    def build_mermaid_diagram(
        self,
        *,
        predicted_label: str,
        influential_nodes: Sequence[InfluenceNode],
        influential_edges: Sequence[InfluenceEdge],
    ) -> str:
        """Create a Mermaid flowchart that highlights influential evidence."""

        lines: list[str] = []
        lines.append("flowchart LR")
        lines.append(f"    S[\"Prediction: { _escape_mermaid_label(predicted_label) }\"]")

        for node in influential_nodes[:10]:
            node_id = _safe_mermaid_id(node.node_id)
            label = _escape_mermaid_label(node.label or node.node_id)
            lines.append(f"    {node_id}[\"{label}\\nscore={node.score:.3f}\"]")
            lines.append(f"    S --> {node_id}")

        for edge in influential_edges[:10]:
            source_id = _safe_mermaid_id(edge.source_id)
            target_id = _safe_mermaid_id(edge.target_id)
            lines.append(f"    {source_id} -->|{_escape_mermaid_label(edge.edge_type)}\\n{edge.score:.3f}| {target_id}")

        lines.append("    classDef important fill:#f59e0b,stroke:#7c2d12,color:#111827;")
        for node in influential_nodes[:10]:
            lines.append(f"    class {_safe_mermaid_id(node.node_id)} important;")
        return "\n".join(lines)

    def build_node_table(self, nodes: Sequence[InfluenceNode]) -> list[dict[str, Any]]:
        return [
            {
                "node_id": node.node_id,
                "node_type": node.node_type,
                "label": node.label,
                "score": node.score,
                "attributes": node.attributes,
            }
            for node in nodes
        ]

    def build_edge_table(self, edges: Sequence[InfluenceEdge]) -> list[dict[str, Any]]:
        return [
            {
                "source_id": edge.source_id,
                "target_id": edge.target_id,
                "edge_type": edge.edge_type,
                "score": edge.score,
                "attributes": edge.attributes,
            }
            for edge in edges
        ]

    def build_feature_table(self, features: Sequence[FeatureImportance]) -> list[dict[str, Any]]:
        return [
            {
                "feature_name": feature.feature_name,
                "score": feature.score,
                "description": feature.description,
            }
            for feature in features
        ]

    def build_markdown_report(self, explanation: GNNExplanation) -> str:
        """Build a human-readable markdown report."""

        lines: list[str] = []
        lines.append("# TrendGuard GNNExplainer Report")
        lines.append("")
        lines.append(f"## Prediction")
        lines.append(f"- Label: `{explanation.predicted_label}`")
        if explanation.predicted_class is not None:
            lines.append(f"- Class: `{explanation.predicted_class}`")
        if explanation.predicted_probability is not None:
            lines.append(f"- Probability: `{explanation.predicted_probability:.4f}`")
        lines.append("")
        lines.append("## Academic Summary")
        lines.append(explanation.academic_summary)
        lines.append("")
        lines.append("## Influential Nodes")
        lines.append("| Node | Type | Score | Label |")
        lines.append("| --- | --- | ---: | --- |")
        for node in explanation.influential_nodes:
            lines.append(f"| `{node.node_id}` | `{node.node_type}` | `{node.score:.4f}` | {node.label or '-'} |")
        lines.append("")
        lines.append("## Influential Edges")
        lines.append("| Source | Target | Type | Score |")
        lines.append("| --- | --- | --- | ---: |")
        for edge in explanation.influential_edges:
            lines.append(f"| `{edge.source_id}` | `{edge.target_id}` | `{edge.edge_type}` | `{edge.score:.4f}` |")
        lines.append("")
        lines.append("## Influential Features")
        lines.append("| Feature | Score |")
        lines.append("| --- | ---: |")
        for feature in explanation.influential_features:
            lines.append(f"| {feature.feature_name} | `{feature.score:.4f}` |")
        lines.append("")
        lines.append("## Mermaid Diagram")
        lines.append("```mermaid")
        lines.append(explanation.visualization["mermaid"])
        lines.append("```")
        return "\n".join(lines)

    def save_artifacts(
        self,
        explanation: GNNExplanation,
        *,
        output_dir: str | Path,
    ) -> VisualizationArtifacts:
        """Persist JSON, Markdown, and Mermaid artifacts."""

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        markdown_path = output_path / "gnnexplainer_report.md"
        mermaid_path = output_path / "gnnexplainer_report.mmd"
        json_path = output_path / "gnnexplainer_report.json"

        markdown_path.write_text(self.build_markdown_report(explanation), encoding="utf-8")
        mermaid_path.write_text(explanation.visualization["mermaid"], encoding="utf-8")
        json_path.write_text(json.dumps(asdict(explanation), indent=2, ensure_ascii=False), encoding="utf-8")

        if self.logger is not None:
            self.logger.info("Saved explainability artifacts to %s", output_path)

        return VisualizationArtifacts(
            output_dir=str(output_path),
            markdown_report=str(markdown_path),
            mermaid_diagram=str(mermaid_path),
            json_report=str(json_path),
        )

