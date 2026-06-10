"""Schemas used by the TrendGuard graph construction layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

NodeType = Literal["user", "tweet", "hashtag"]
EdgeType = Literal["user_posts_tweet", "user_follows_user", "tweet_contains_hashtag"]


@dataclass(frozen=True, slots=True)
class GraphNode:
    """A node in the TrendGuard social trend graph."""

    id: str
    node_type: NodeType
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class GraphEdge:
    """A directed edge in the TrendGuard social trend graph."""

    source_id: str
    target_id: str
    edge_type: EdgeType
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class FollowRelation:
    """Optional follow relationship input for graph construction."""

    follower_user_id: str
    followee_user_id: str
    follower_source: str = "bot"
    followee_source: str = "bot"
    weight: float = 1.0


@dataclass(frozen=True, slots=True)
class GraphSchema:
    """The canonical graph schema used by TrendGuard."""

    name: str
    node_types: tuple[NodeType, ...]
    edge_types: tuple[EdgeType, ...]
    node_attributes: dict[NodeType, tuple[str, ...]]
    edge_attributes: dict[EdgeType, tuple[str, ...]]
    description: str = ""


@dataclass(frozen=True, slots=True)
class GraphSummary:
    """High-level counts for a constructed graph."""

    node_count: int
    edge_count: int
    node_type_counts: dict[str, int]
    edge_type_counts: dict[str, int]
    source_record_count: int


@dataclass(frozen=True, slots=True)
class GraphConstructionConfig:
    """Configuration for turning ingested rows into a graph."""

    deepfake_namespace: str = "deepfake"
    bot_namespace: str = "bot"
    hashtag_min_length: int = 2
    normalize_hashtags: bool = True
    include_hashtags_from_tweet_text: bool = True
    deduplicate_edges: bool = True
    allow_external_follow_relations: bool = True


@dataclass(frozen=True, slots=True)
class GraphConstructionResult:
    """Complete output of a graph construction run."""

    schema: GraphSchema
    summary: GraphSummary
    graph: Any
    graph_payload: dict[str, Any]
