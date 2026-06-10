# TrendGuard GraphSAGE Model

This document explains the GraphSAGE model used to classify a trend as organic or artificially amplified.

## Model Goal

The model learns from a graph where:

- users are nodes,
- tweets are nodes,
- hashtags are nodes,
- and edges represent posting, following, and hashtag usage.

The task can be treated as:

- node classification for local entities, or
- graph classification for a whole trend subgraph.

The implementation supports both by pooling node embeddings only when a `batch` vector is provided.

## Mathematical Explanation

GraphSAGE learns node embeddings by repeatedly aggregating information from local neighborhoods.

For layer `k`, the update rule can be written as:

```text
h_v^(k) = σ( W^(k) · [ h_v^(k-1) || AGG({h_u^(k-1) : u ∈ N(v)}) ] )
```

Where:

- `h_v^(k)` is the embedding of node `v` at layer `k`
- `N(v)` is the set of neighbors of node `v`
- `AGG` is a neighborhood aggregation function
- `||` means concatenation
- `W^(k)` is the learnable weight matrix
- `σ` is a non-linear activation function

In TrendGuard:

- multiple GraphSAGE layers expand the receptive field,
- BatchNorm stabilizes hidden activations,
- Dropout reduces overfitting,
- and a linear classifier produces the final logits.

## Why Multi-Layer GraphSAGE

Trend amplification is usually not visible from a single node alone. It becomes visible when we look at:

- who posted,
- what was posted,
- which hashtags were reused,
- and how the local neighborhood behaves across multiple hops.

Stacking GraphSAGE layers lets the model collect that multi-hop evidence.

## Why BatchNorm

Batch normalization makes training smoother by normalizing hidden activations.

Benefits:

- faster convergence,
- reduced sensitivity to initialization,
- better training stability on noisy graph features.

## Why Dropout

Dropout prevents the network from memorizing one specific graph pattern too strongly.

This is important because:

- trend data can be sparse,
- bot behavior can be noisy,
- and overfitting is easy when the graph is highly correlated.

## Why Early Stopping

Early stopping prevents unnecessary training once validation loss stops improving.

That matters because:

- it reduces overfitting,
- it saves compute,
- and it produces a checkpoint at the best validation point instead of the last epoch.

## Why TensorBoard

TensorBoard is used to track:

- training loss,
- validation loss,
- accuracy,
- and model metadata.

This gives researchers a clean way to compare experiments.

## Why Checkpointing

Checkpointing saves the best model state and optimizer state so training can be resumed later.

That is important for:

- long experiments,
- interrupted runs,
- and reproducible ACM-style experimentation.

## Architecture Diagram

```mermaid
flowchart TD
    A[Input Node Features] --> B[GraphSAGE Layer 1]
    B --> C[BatchNorm]
    C --> D[ReLU]
    D --> E[Dropout]
    E --> F[GraphSAGE Layer 2]
    F --> G[BatchNorm]
    G --> H[ReLU]
    H --> I[Dropout]
    I --> J[GraphSAGE Layer N]
    J --> K{Batch provided?}
    K -->|Yes| L[Global Pooling]
    K -->|No| M[Node Embeddings]
    L --> N[Linear Classifier]
    M --> N
    N --> O[Logits]
```

## Training Control Diagram

```mermaid
flowchart TD
    A[Train Loader] --> B[Forward Pass]
    B --> C[Loss Computation]
    C --> D[Backward Pass]
    D --> E[Optimizer Step]
    E --> F[Validation Pass]
    F --> G[Early Stopping Check]
    G -->|Improved| H[Save Best Checkpoint]
    G -->|No Improvement| I[Increase Bad Epoch Counter]
    H --> J[TensorBoard Logging]
    I --> J
    J --> K{Stop?}
    K -->|Yes| L[End Training]
    K -->|No| A
```

## Practical Notes

- The implementation is import-safe even when PyTorch is not installed.
- Once `torch` and `torch-geometric` are available, the same code becomes a real training module.
- The trainer is designed to work with `torch_geometric.data.DataLoader` or `torch_geometric.loader.DataLoader`.

