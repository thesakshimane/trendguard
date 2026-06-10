"""TrendGuard graph construction.

This module converts the ingested CSV rows into a tripartite social graph:

- Users
- Tweets
- Hashtags

Edges:

- User posts tweet
- User follows user
- Tweet contains hashtag

The implementation is framework-light so it can run in the current workspace
without requiring optional graph packages to be installed. If NetworkX is
available in the environment, the graph can also be exported as a NetworkX
``DiGraph`` for downstream inspection and experimentation.
"""

from __future__ import annotations

import hashlib
import logging
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Iterable

from data.schemas import IngestedDataset, IngestionBundle

from .exceptions import GraphConstructionError
from .schemas import (
    FollowRelation,
    GraphConstructionConfig,
    GraphConstructionResult,
    GraphEdge,
    GraphNode,
    GraphSchema,
    GraphSummary,
)

_HASHTAG_SPLIT_PATTERN = re.compile(r"[\s,;|]+")
_TWEET_HASHTAG_PATTERN = re.compile(r"#([A-Za-z0-9_]+)")


def _merge_attribute_values(existing: dict[str, Any], new_values: dict[str, Any]) -> dict[str, Any]:
    """Merge two attribute dictionaries without losing provenance."""

    merged = dict(existing)
    for key, value in new_values.items():
        if value in (None, "", (), [], {}):
            continue
        if key not in merged or merged[key] in (None, "", (), [], {}):
            merged[key] = value
            continue
        if merged[key] == value:
            continue
        current = merged[key]
        if not isinstance(current, list):
            current = [current]
        if value not in current:
            current.append(value)
        merged[key] = current
    return merged


@dataclass
class TrendGraph:
    """In-memory directed graph with node and edge indices."""

    nodes: dict[str, GraphNode]
    edges: list[GraphEdge]
    _edge_index: dict[tuple[str, str, str], int]

    def __init__(self) -> None:
        self.nodes = {}
        self.edges = []
        self._edge_index = {}

    def add_node(self, node: GraphNode) -> None:
        """Insert or merge a node by ID."""

        existing = self.nodes.get(node.id)
        if existing is None:
            self.nodes[node.id] = node
            return

        if existing.node_type != node.node_type:
            raise GraphConstructionError(
                f"Node ID {node.id!r} was reused for different node types: "
                f"{existing.node_type!r} and {node.node_type!r}"
            )

        merged_attributes = _merge_attribute_values(existing.attributes, node.attributes)
        self.nodes[node.id] = GraphNode(id=node.id, node_type=node.node_type, attributes=merged_attributes)

    def add_edge(self, edge: GraphEdge, *, deduplicate: bool = True) -> None:
        """Insert or merge an edge by source, target, and edge type."""

        if edge.source_id not in self.nodes:
            raise GraphConstructionError(f"Edge source node does not exist: {edge.source_id!r}")
        if edge.target_id not in self.nodes:
            raise GraphConstructionError(f"Edge target node does not exist: {edge.target_id!r}")

        key = (edge.source_id, edge.target_id, edge.edge_type)
        if deduplicate and key in self._edge_index:
            index = self._edge_index[key]
            current = self.edges[index]
            merged_attributes = _merge_attribute_values(current.attributes, edge.attributes)
            existing_count = int(merged_attributes.get("count", 1))
            incoming_count = int(edge.attributes.get("count", 1))
            merged_attributes["count"] = existing_count + incoming_count
            self.edges[index] = GraphEdge(
                source_id=current.source_id,
                target_id=current.target_id,
                edge_type=current.edge_type,
                attributes=merged_attributes,
            )
            return

        self._edge_index[key] = len(self.edges)
        attributes = dict(edge.attributes)
        attributes.setdefault("count", 1)
        self.edges.append(GraphEdge(edge.source_id, edge.target_id, edge.edge_type, attributes))

    def summary(self, *, source_record_count: int) -> GraphSummary:
        """Compute a compact summary of the graph."""

        node_type_counts = Counter(node.node_type for node in self.nodes.values())
        edge_type_counts = Counter(edge.edge_type for edge in self.edges)
        return GraphSummary(
            node_count=len(self.nodes),
            edge_count=len(self.edges),
            node_type_counts=dict(node_type_counts),
            edge_type_counts=dict(edge_type_counts),
            source_record_count=source_record_count,
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the graph into plain Python structures."""

        return {
            "nodes": [
                {"id": node.id, "node_type": node.node_type, "attributes": node.attributes}
                for node in self.nodes.values()
            ],
            "edges": [
                {
                    "source_id": edge.source_id,
                    "target_id": edge.target_id,
                    "edge_type": edge.edge_type,
                    "attributes": edge.attributes,
                }
                for edge in self.edges
            ],
        }

    def to_networkx(self) -> Any:
        """Convert the graph to a NetworkX directed graph if the package exists."""

        try:
            import networkx as nx  # type: ignore
        except ModuleNotFoundError as exc:  # pragma: no cover - depends on optional dependency
            raise GraphConstructionError(
                "NetworkX is not installed. Install networkx to export the graph as a NetworkX DiGraph."
            ) from exc

        graph = nx.DiGraph()
        for node in self.nodes.values():
            graph.add_node(node.id, node_type=node.node_type, **node.attributes)
        for edge in self.edges:
            graph.add_edge(edge.source_id, edge.target_id, edge_type=edge.edge_type, **edge.attributes)
        return graph


class TrendGuardGraphBuilder:
    """Build a tripartite graph from the ingested TrendGuard datasets."""

    def __init__(
        self,
        config: GraphConstructionConfig | None = None,
        *,
        logger: logging.Logger | None = None,
    ) -> None:
        self.config = config or GraphConstructionConfig()
        self.logger = logger or logging.getLogger(__name__)
        self.schema = self._build_schema()
        self._source_record_count = 0

    def build(
        self,
        bundle: IngestionBundle,
        *,
        follow_relations: Iterable[FollowRelation] | None = None,
    ) -> GraphConstructionResult:
        """Build a graph from the ingestion bundle and optional follow edges."""

        self.logger.info("Starting graph construction from %s datasets", len(bundle.datasets))
        graph = TrendGraph()
        self._source_record_count = 0

        for dataset in bundle.datasets:
            self._source_record_count += len(dataset.rows)
            self._add_dataset(graph, dataset)

        if follow_relations is not None:
            if not self.config.allow_external_follow_relations:
                raise GraphConstructionError("External follow relations were provided but are disabled in the config.")
            self._add_follow_relations(graph, follow_relations)

        summary = graph.summary(source_record_count=self._source_record_count)
        self.logger.info(
            "Graph construction complete: %s nodes, %s edges, %s source rows",
            summary.node_count,
            summary.edge_count,
            summary.source_record_count,
        )
        return GraphConstructionResult(schema=self.schema, summary=summary, graph=graph, graph_payload=graph.to_dict())

    def _build_schema(self) -> GraphSchema:
        """Define the canonical graph schema used by TrendGuard."""

        return GraphSchema(
            name="TrendGuard Tripartite Social Graph",
            node_types=("user", "tweet", "hashtag"),
            edge_types=("user_posts_tweet", "user_follows_user", "tweet_contains_hashtag"),
            node_attributes={
                "user": (
                    "source_family",
                    "source_dataset",
                    "source_user_id",
                    "screen_name",
                    "username",
                    "account_type",
                    "verified",
                    "follower_count",
                    "location",
                    "class_type",
                    "bot_label",
                ),
                "tweet": (
                    "source_family",
                    "source_dataset",
                    "source_tweet_id",
                    "status_id",
                    "text",
                    "created_at",
                    "row_index",
                ),
                "hashtag": ("label", "normalized_label", "occurrence_count"),
            },
            edge_attributes={
                "user_posts_tweet": ("source_family", "source_dataset", "row_index", "count"),
                "user_follows_user": ("source_family", "follower_source", "followee_source", "weight", "count"),
                "tweet_contains_hashtag": ("source_family", "source_dataset", "row_index", "count"),
            },
            description=(
                "Users author tweets, tweets contain hashtags, and optional follow relations capture social diffusion."
            ),
        )

    def _add_dataset(self, graph: TrendGraph, dataset: IngestedDataset) -> None:
        """Add all nodes and edges derived from one ingested dataset."""

        namespace = self._namespace_for_dataset(dataset)
        self.logger.debug("Constructing graph slice for dataset=%s namespace=%s", dataset.spec.name, namespace)

        if dataset.spec.name.startswith("twitter_deep_fake_text"):
            self._add_deepfake_dataset(graph, dataset, namespace)
            return
        if dataset.spec.name == "twitter_bot_detection":
            self._add_bot_dataset(graph, dataset, namespace)
            return

        self._add_generic_dataset(graph, dataset, namespace)

    def _add_deepfake_dataset(self, graph: TrendGraph, dataset: IngestedDataset, namespace: str) -> None:
        """Add deep-fake text dataset rows to the graph."""

        for row_index, row in enumerate(dataset.rows, start=1):
            user_id_raw = str(row.get("user_id", "")).strip()
            status_id_raw = str(row.get("status_id", "")).strip()
            if not user_id_raw or not status_id_raw:
                self.logger.debug("Skipping deepfake row %s because it is missing identifiers", row_index)
                continue

            user_node_id = self._user_node_id(namespace, user_id_raw)
            tweet_node_id = self._tweet_node_id(namespace, status_id_raw)

            graph.add_node(
                GraphNode(
                    id=user_node_id,
                    node_type="user",
                    attributes={
                        "source_family": namespace,
                        "source_dataset": dataset.spec.name,
                        "source_user_id": user_id_raw,
                        "screen_name": row.get("screen_name", ""),
                        "account_type": row.get("account.type", ""),
                        "class_type": row.get("class_type", ""),
                    },
                )
            )
            graph.add_node(
                GraphNode(
                    id=tweet_node_id,
                    node_type="tweet",
                    attributes={
                        "source_family": namespace,
                        "source_dataset": dataset.spec.name,
                        "source_tweet_id": status_id_raw,
                        "status_id": status_id_raw,
                        "row_index": row_index,
                        "text": "",
                        "created_at": "",
                    },
                )
            )
            graph.add_edge(
                GraphEdge(
                    source_id=user_node_id,
                    target_id=tweet_node_id,
                    edge_type="user_posts_tweet",
                    attributes={
                        "source_family": namespace,
                        "source_dataset": dataset.spec.name,
                        "row_index": row_index,
                    },
                ),
                deduplicate=self.config.deduplicate_edges,
            )

    def _add_bot_dataset(self, graph: TrendGraph, dataset: IngestedDataset, namespace: str) -> None:
        """Add bot-detection dataset rows to the graph."""

        for row_index, row in enumerate(dataset.rows, start=1):
            user_id_raw = str(row.get("User ID", "")).strip()
            username = str(row.get("Username", "")).strip()
            tweet_text = str(row.get("Tweet", "")).strip()
            created_at = str(row.get("Created At", "")).strip()
            if not user_id_raw:
                self.logger.debug("Skipping bot row %s because User ID is missing", row_index)
                continue

            user_node_id = self._user_node_id(namespace, user_id_raw)
            tweet_node_id = self._tweet_node_id(
                namespace,
                self._stable_text_identifier(user_id_raw, created_at, tweet_text, fallback=str(row_index)),
            )

            graph.add_node(
                GraphNode(
                    id=user_node_id,
                    node_type="user",
                    attributes={
                        "source_family": namespace,
                        "source_dataset": dataset.spec.name,
                        "source_user_id": user_id_raw,
                        "username": username,
                        "verified": row.get("Verified", ""),
                        "follower_count": row.get("Follower Count", ""),
                        "location": row.get("Location", ""),
                        "bot_label": row.get("Bot Label", ""),
                    },
                )
            )
            graph.add_node(
                GraphNode(
                    id=tweet_node_id,
                    node_type="tweet",
                    attributes={
                        "source_family": namespace,
                        "source_dataset": dataset.spec.name,
                        "source_tweet_id": tweet_node_id.rsplit(":", 1)[-1],
                        "text": tweet_text,
                        "created_at": created_at,
                        "row_index": row_index,
                    },
                )
            )
            graph.add_edge(
                GraphEdge(
                    source_id=user_node_id,
                    target_id=tweet_node_id,
                    edge_type="user_posts_tweet",
                    attributes={
                        "source_family": namespace,
                        "source_dataset": dataset.spec.name,
                        "row_index": row_index,
                    },
                ),
                deduplicate=self.config.deduplicate_edges,
            )

            hashtags = self._extract_hashtags(row.get("Hashtags", ""), tweet_text)
            for hashtag in hashtags:
                hashtag_node_id = self._hashtag_node_id(hashtag)
                existing_node = graph.nodes.get(hashtag_node_id)
                if existing_node is None:
                    graph.add_node(
                        GraphNode(
                            id=hashtag_node_id,
                            node_type="hashtag",
                            attributes={
                                "label": hashtag,
                                "normalized_label": hashtag,
                                "occurrence_count": 1,
                            },
                        )
                    )
                else:
                    occurrence_count = int(existing_node.attributes.get("occurrence_count", 0))
                    graph.nodes[hashtag_node_id] = GraphNode(
                        id=hashtag_node_id,
                        node_type="hashtag",
                        attributes={**existing_node.attributes, "occurrence_count": occurrence_count + 1},
                    )
                graph.add_edge(
                    GraphEdge(
                        source_id=tweet_node_id,
                        target_id=hashtag_node_id,
                        edge_type="tweet_contains_hashtag",
                        attributes={
                            "source_family": namespace,
                            "source_dataset": dataset.spec.name,
                            "row_index": row_index,
                        },
                    ),
                    deduplicate=self.config.deduplicate_edges,
                )

    def _add_generic_dataset(self, graph: TrendGraph, dataset: IngestedDataset, namespace: str) -> None:
        """Fallback path for datasets that are not explicitly enumerated."""

        self.logger.warning("Using generic graph construction for dataset=%s", dataset.spec.name)
        for row_index, row in enumerate(dataset.rows, start=1):
            user_identifier = row.get("user_id") or row.get("User ID") or row.get("Username") or f"row-{row_index}"
            user_node_id = self._user_node_id(namespace, str(user_identifier))
            tweet_node_id = self._tweet_node_id(namespace, self._stable_text_identifier(str(row), fallback=str(row_index)))

            graph.add_node(
                GraphNode(
                    id=user_node_id,
                    node_type="user",
                    attributes={
                        "source_family": namespace,
                        "source_dataset": dataset.spec.name,
                        "source_user_id": str(user_identifier),
                    },
                )
            )
            graph.add_node(
                GraphNode(
                    id=tweet_node_id,
                    node_type="tweet",
                    attributes={
                        "source_family": namespace,
                        "source_dataset": dataset.spec.name,
                        "source_tweet_id": tweet_node_id.rsplit(":", 1)[-1],
                        "row_index": row_index,
                    },
                )
            )
            graph.add_edge(
                GraphEdge(
                    source_id=user_node_id,
                    target_id=tweet_node_id,
                    edge_type="user_posts_tweet",
                    attributes={
                        "source_family": namespace,
                        "source_dataset": dataset.spec.name,
                        "row_index": row_index,
                    },
                ),
                deduplicate=self.config.deduplicate_edges,
            )

    def _add_follow_relations(self, graph: TrendGraph, relations: Iterable[FollowRelation]) -> None:
        """Add optional user-to-user follow edges."""

        for index, relation in enumerate(relations, start=1):
            follower_node_id = self._user_node_id(relation.follower_source, relation.follower_user_id)
            followee_node_id = self._user_node_id(relation.followee_source, relation.followee_user_id)

            graph.add_node(
                GraphNode(
                    id=follower_node_id,
                    node_type="user",
                    attributes={
                        "source_family": relation.follower_source,
                        "source_dataset": "external_follow_graph",
                        "source_user_id": relation.follower_user_id,
                    },
                )
            )
            graph.add_node(
                GraphNode(
                    id=followee_node_id,
                    node_type="user",
                    attributes={
                        "source_family": relation.followee_source,
                        "source_dataset": "external_follow_graph",
                        "source_user_id": relation.followee_user_id,
                    },
                )
            )
            graph.add_edge(
                GraphEdge(
                    source_id=follower_node_id,
                    target_id=followee_node_id,
                    edge_type="user_follows_user",
                    attributes={
                        "source_family": "external_follow_graph",
                        "follower_source": relation.follower_source,
                        "followee_source": relation.followee_source,
                        "weight": relation.weight,
                        "row_index": index,
                    },
                ),
                deduplicate=self.config.deduplicate_edges,
            )

    def _namespace_for_dataset(self, dataset: IngestedDataset) -> str:
        """Map a dataset spec to a stable graph namespace."""

        if dataset.spec.name.startswith("twitter_deep_fake_text"):
            return self.config.deepfake_namespace
        if dataset.spec.name == "twitter_bot_detection":
            return self.config.bot_namespace
        return dataset.spec.name.replace("twitter_", "").replace("-", "_")

    def _user_node_id(self, namespace: str, user_id: str) -> str:
        return f"user:{namespace}:{self._slugify(user_id)}"

    def _tweet_node_id(self, namespace: str, tweet_id: str) -> str:
        return f"tweet:{namespace}:{self._slugify(tweet_id)}"

    def _hashtag_node_id(self, hashtag: str) -> str:
        return f"hashtag:{self._slugify(hashtag)}"

    def _slugify(self, value: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value.strip().lower())
        return cleaned.strip("_") or "unknown"

    def _stable_text_identifier(self, *parts: str, fallback: str = "unknown") -> str:
        """Generate a deterministic identifier when the source does not provide one."""

        payload = "|".join(part.strip() for part in parts if part.strip())
        if not payload:
            return fallback
        digest = hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]
        return digest

    def _extract_hashtags(self, hashtag_field: str, tweet_text: str) -> list[str]:
        """Extract normalized hashtags from structured and free-text sources."""

        candidates: list[str] = []

        if hashtag_field:
            candidates.extend(token for token in _HASHTAG_SPLIT_PATTERN.split(hashtag_field) if token)

        if self.config.include_hashtags_from_tweet_text and tweet_text:
            candidates.extend(_TWEET_HASHTAG_PATTERN.findall(tweet_text))

        normalized: list[str] = []
        seen: set[str] = set()
        for candidate in candidates:
            label = candidate.strip().lstrip("#").strip()
            if self.config.normalize_hashtags:
                label = label.lower()
                label = re.sub(r"[^a-z0-9_]+", "", label)
            else:
                label = re.sub(r"[\s,;|]+", "", label)
            if len(label) < self.config.hashtag_min_length:
                continue
            if label in seen:
                continue
            seen.add(label)
            normalized.append(label)
        return normalized
