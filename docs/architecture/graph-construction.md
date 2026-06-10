# TrendGuard Graph Construction

This module builds the social graph used by TrendGuard's GNN pipeline.

## Graph Goal

The graph represents three kinds of entities:

- Users
- Tweets
- Hashtags

It also represents three kinds of relationships:

- `user_posts_tweet`
- `user_follows_user`
- `tweet_contains_hashtag`

This design is intentionally small and explainable. It gives the model enough structure to detect suspicious amplification without turning the graph into an unmanageable mesh.

## Why These Nodes

### User

Represents the actor behind activity.

Useful features:

- account metadata
- follower count
- verification status
- label hints from the bot dataset

### Tweet

Represents the content event.

Useful features:

- timestamp
- text
- source dataset
- status identifier

### Hashtag

Represents topical intent and coordination signals.

Useful features:

- normalized hashtag label
- occurrence count
- connectivity across tweets

## Why These Edges

### User posts tweet

This is the core authorship edge.

It ties user behavior to content production and is the primary bridge between the user layer and the tweet layer.

### User follows user

This edge captures social topology.

It is especially useful for detecting coordinated amplification because suspicious accounts often sit in tightly connected patterns.

Important note:

- The current source CSVs do not contain follow relationships.
- The module supports them as an optional auxiliary input so you can attach follow data from another crawl or graph source later.

### Tweet contains hashtag

This edge links a content event to its topical markers.

Hashtags often reveal coordinated campaigns because many amplified trends reuse the same hashtag set.

## Canonical ID Strategy

The builder uses stable IDs so the same entity is not duplicated:

- `user:<namespace>:<user_id>`
- `tweet:<namespace>:<tweet_id>`
- `hashtag:<normalized_label>`

The namespaces separate source families such as:

- `deepfake`
- `bot`

This is safer than using raw CSV row numbers because row numbers change when datasets are reordered.

The same rule also prevents the train, validation, and test splits from creating separate nodes for the same underlying user or tweet. If the same entity appears more than once, the graph merges the attributes and keeps a single canonical node.

## Graph Schema Diagram

```mermaid
flowchart LR
    U[User Node] -->|user_posts_tweet| T[Tweet Node]
    U2[User Node] -->|user_follows_user| U3[User Node]
    T -->|tweet_contains_hashtag| H[Hashtag Node]

    U --- UA[account metadata]
    T --- TA[text and timestamp]
    H --- HA[normalized label and count]
```

## Build Flow

```mermaid
flowchart TD
    A[Ingested CSV Rows] --> B[Normalize Identifiers]
    B --> C[Create User Nodes]
    B --> D[Create Tweet Nodes]
    B --> E[Extract Hashtags]
    E --> F[Create Hashtag Nodes]
    C --> G[Add user_posts_tweet Edges]
    D --> H[Add tweet_contains_hashtag Edges]
    I[Optional Follow Relations] --> J[Add user_follows_user Edges]
    G --> K[Tripartite Graph]
    H --> K
    J --> K
```

## Why This Approach

The graph is a compromise between research value and engineering clarity.

- It is simple enough to debug.
- It is expressive enough to support GraphSAGE.
- It is explainable enough for ACM-style academic discussion.

NetworkX export is supported as an optional adapter for inspection, but the core graph object does not depend on it. That keeps the module usable in restricted environments and keeps the unit tests light.
