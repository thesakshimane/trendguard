# TrendGuard GNNExplainer Module

This module explains why the GraphSAGE model predicted a trend as organic or artificially amplified.

## Why Explainability Matters

In TrendGuard, a prediction is not enough.

For academic use, the system must also answer:

- Which users mattered most?
- Which edges were decisive?
- Which hashtags or feature patterns drove the decision?

That makes the model suitable for research presentation, peer review, and manual audit.

## What GNNExplainer Does

GNNExplainer learns a compact explanation by identifying:

- important nodes,
- important edges,
- and important features.

It searches for a sparse subgraph and feature subset that preserves the model's prediction as much as possible.

## Mathematical View

For a trained GNN with parameters `θ`, GNNExplainer searches for masks `M_E` and `M_F` that maximize:

```text
log p_θ(y | G_S, X_S) - λ1 * ||M_E||_1 - λ2 * H(M_E) - λ3 * ||M_F||_1
```

Where:

- `G_S` is the selected explanatory subgraph,
- `X_S` are the selected features,
- `M_E` is the edge mask,
- `M_F` is the feature mask,
- `H` is entropy regularization,
- and the `λ` terms control sparsity.

Interpretation:

- the first term keeps the explanation faithful to the model,
- the regularization terms keep the explanation small and readable.

## Why This Choice Is Good for TrendGuard

This is a strong fit because suspicious amplification is often visible as a local pattern:

- a small set of accounts,
- a tightly connected edge pattern,
- repeated hashtags,
- and correlated content features.

GNNExplainer is designed to surface that local evidence directly.

## Architecture Diagram

```mermaid
flowchart TD
    A[Trained GraphSAGE Model] --> B[GNNExplainer]
    C[Graph Data] --> B
    B --> D[Node Mask]
    B --> E[Edge Mask]
    B --> F[Feature Mask]
    D --> G[Rank Influential Nodes]
    E --> H[Rank Influential Edges]
    F --> I[Rank Influential Features]
    G --> J[Visualization Builder]
    H --> J
    I --> J
    J --> K[Markdown Report]
    J --> L[Mermaid Diagram]
    J --> M[JSON Artifact]
```

## Output Structure

The module returns:

- predicted label
- predicted class
- predicted probability
- influential nodes
- influential edges
- influential features
- academic summary
- visualization payload

## Visualization Strategy

The module generates text-based visualizations that are easy to store and share:

- Mermaid subgraph diagram
- Markdown report with ranked tables
- JSON artifact for downstream systems

This is practical for academic presentations because the output can be pasted directly into documentation or slides.

## Presentation Notes

For an ACM-style presentation, the explanation should be framed as:

1. Model prediction
2. Local evidence extracted by GNNExplainer
3. Graph structure that supports the decision
4. Feature-level interpretation
5. Limitations and future work

This keeps the explanation faithful to the model while remaining understandable to a technical audience.

