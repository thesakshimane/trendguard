# TrendGuard Architecture

TrendGuard detects whether a social media trend is:

1. Organic
2. Artificially Amplified

This document defines the project architecture, folder structure, and end-to-end pipelines for the frontend, backend, machine learning, graph processing, training, and explainability layers.

---

## 1. System Overview

TrendGuard is organized as a clean, layered system:

- `frontend/` handles the user interface and visualization.
- `backend/` exposes FastAPI endpoints and orchestrates inference requests.
- `ml/` contains the graph-based ML pipeline, training logic, evaluation, and explainability.
- `shared/` stores contracts and types used across layers.
- `data/` stores the source datasets.
- `docs/` stores architecture notes, API documentation, and diagrams.

The design goal is to keep each layer independent, testable, and easy to extend.

### Design Principles

- **Separation of concerns**: UI, API, and ML logic are isolated.
- **Clean architecture**: inner business logic does not depend on delivery frameworks.
- **Traceability**: every prediction should be explainable through graph-based evidence.
- **Reproducibility**: training, preprocessing, and inference should use the same feature contracts.
- **Research-friendly**: the structure supports academic experimentation and ablation studies.

---

## 2. Repository Structure

```text
trendguard/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       └── endpoints/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── utils/
│   └── tests/
├── configs/
├── data/
│   ├── data1/
│   └── data2/
├── docs/
│   ├── api/
│   ├── architecture/
│   └── diagrams/
├── frontend/
│   ├── app/
│   ├── components/
│   ├── features/
│   ├── hooks/
│   ├── lib/
│   ├── public/
│   └── types/
├── ml/
│   ├── artifacts/
│   ├── notebooks/
│   └── src/
│       ├── data/
│       ├── evaluation/
│       ├── explainability/
│       ├── features/
│       ├── graphs/
│       ├── inference/
│       ├── models/
│       ├── preprocessing/
│       ├── training/
│       └── utils/
├── scripts/
└── shared/
    ├── contracts/
    └── types/
```

---

## 3. Frontend Structure

The frontend uses **Next.js + TypeScript + TailwindCSS**.

### Folder Responsibilities

- `frontend/app/`
  - Application routes, layouts, and page composition.
  - Hosts the main pages for trend analysis, report views, and model explanations.
- `frontend/components/`
  - Reusable UI components such as cards, tables, charts, badges, and form controls.
- `frontend/features/`
  - Domain-level UI features grouped by use case, for example trend submission, results display, and explanation panel.
- `frontend/hooks/`
  - Shared React hooks for state, data fetching, and UI behavior.
- `frontend/lib/`
  - Client utilities, API wrappers, formatters, and helper functions.
- `frontend/types/`
  - Frontend-specific TypeScript types.
- `frontend/public/`
  - Static assets such as icons and images.

### Frontend Responsibilities

- Accept trend text, account identifiers, time windows, or trend metadata.
- Call backend APIs for predictions and explanations.
- Render probability scores, confidence signals, and evidence summaries.
- Visualize graphs, suspicious clusters, and explanation outputs.
- Keep the interface responsive and accessible.

### Why this structure

The frontend is split by feature and by reusable UI pieces so pages do not become large and hard to maintain. This is important in a research project because experiment-driven UI changes happen often.

---

## 4. Backend Structure

The backend uses **FastAPI** as the application delivery layer.

### Folder Responsibilities

- `backend/app/api/v1/endpoints/`
  - REST endpoints for prediction, trend analysis, health checks, model metadata, and explainability requests.
- `backend/app/core/`
  - Settings, dependency injection, logging setup, security, and configuration management.
- `backend/app/models/`
  - Backend-side domain objects or persistence models if needed.
- `backend/app/repositories/`
  - Data access abstractions if results or metadata are stored.
- `backend/app/schemas/`
  - Pydantic request and response contracts.
- `backend/app/services/`
  - Business logic orchestration, especially inference and explanation workflows.
- `backend/app/utils/`
  - Shared helpers, validation logic, and formatting utilities.
- `backend/tests/`
  - Automated backend tests.

### Backend Responsibilities

- Validate requests from the frontend.
- Orchestrate preprocessing, graph building, inference, and explanation.
- Return structured JSON responses.
- Expose API documentation through FastAPI/OpenAPI.
- Centralize logging and error handling.

### Why this structure

FastAPI is used only as the delivery layer. The actual business logic should live in services so the project stays testable and the ML workflow can be reused outside HTTP.

---

## 5. ML Structure

The ML stack uses **PyTorch**, **PyTorch Geometric**, **GraphSAGE**, **GNNExplainer**, and **NetworkX**.

### Folder Responsibilities

- `ml/src/data/`
  - Dataset loading, splitting, and dataset-specific adapters.
- `ml/src/preprocessing/`
  - Text cleaning, normalization, feature extraction, and missing value handling.
- `ml/src/features/`
  - Feature engineering for user behavior, text signals, temporal signals, and graph statistics.
- `ml/src/graphs/`
  - Graph construction, node/edge definitions, edge weighting, and graph validation.
- `ml/src/models/`
  - GraphSAGE model definition and model utilities.
- `ml/src/training/`
  - Training loop, optimizer setup, checkpoints, early stopping, and hyperparameter routines.
- `ml/src/inference/`
  - Prediction-time graph assembly and score generation.
- `ml/src/explainability/`
  - GNNExplainer integration, explanation post-processing, and evidence extraction.
- `ml/src/evaluation/`
  - Metrics, error analysis, calibration, and ablation support.
- `ml/src/utils/`
  - Logging, seeding, config parsing, serialization, and shared helpers.
- `ml/artifacts/`
  - Saved models, scalers, encoders, graphs, and experiment outputs.
- `ml/notebooks/`
  - Research notebooks for exploration and analysis.

### ML Responsibilities

- Convert raw social data into graph-ready representations.
- Learn patterns that distinguish organic spread from amplification behavior.
- Produce predictions with interpretable evidence.
- Support reproducible experiments and model comparison.

### Why GraphSAGE

GraphSAGE is a good fit because:

- It scales better than full-batch GCN-style approaches on larger graphs.
- It supports inductive learning, so the model can generalize to new trend subgraphs.
- It works well when node attributes matter alongside connectivity.

### Why GNNExplainer

GNNExplainer is used because:

- It identifies subgraphs and features that most influence a prediction.
- It gives a local explanation for one trend at a time.
- It is suitable for professor-level analysis because it exposes model reasoning, not only final scores.

---

## 6. Data Pipeline

The data pipeline prepares the datasets and standardizes them into analysis-ready inputs.

### Source Datasets

- `data/data1/`
  - `train.csv`
  - `validation.csv`
  - `test.csv`
- `data/data2/`
  - `bot_detection_data.csv`
  - `Readme.md`

### Pipeline Stages

1. **Raw ingestion**
   - Read source CSV files from `data/`.
2. **Schema validation**
   - Verify required columns, types, and missing-value behavior.
3. **Cleaning**
   - Remove malformed rows, normalize text, and standardize timestamps.
4. **Label mapping**
   - Map data to the binary classes: `organic` and `artificially amplified`.
5. **Feature extraction**
   - Build text, account, temporal, and network features.
6. **Dataset split handling**
   - Respect train, validation, and test partitions.
7. **Artifact generation**
   - Store processed tables, fitted encoders, and graph metadata.

### Data Pipeline Mermaid

```mermaid
flowchart TD
    A[Raw CSV Files in data/] --> B[Schema Validation]
    B --> C[Cleaning and Normalization]
    C --> D[Label Mapping]
    D --> E[Feature Extraction]
    E --> F[Train / Validation / Test Split]
    F --> G[Processed Tables]
    F --> H[Graph Metadata]
    G --> I[ml/artifacts]
    H --> I
```

### Why this pipeline

The model needs consistent, reproducible inputs. If cleaning or feature extraction changes between training and inference, prediction quality and explanation quality will drift. This pipeline keeps those steps explicit and versionable.

---

## 7. Graph Pipeline

TrendGuard uses graphs because amplification is often visible in relational patterns, not just text.

### Graph Design

#### Nodes

- User nodes
- Trend or post nodes
- Hashtag/topic nodes
- Possibly time-window or session nodes if needed for temporal grouping

#### Edges

- User-to-post interactions
- User-to-user interactions
- Retweet/reply/mention relationships
- User-to-hashtag usage
- Post-to-hashtag assignment

#### Node Features

- Account age
- Posting frequency
- Content similarity features
- Sentiment or lexical cues
- Temporal burst features
- Bot-likeness indicators from the bot dataset

#### Edge Features

- Interaction type
- Time proximity
- Frequency/count
- Reciprocity signals

### Graph Construction Decisions

- **Use heterogeneous evidence in a unified graph** so the model can learn how text and network behavior interact.
- **Represent temporal bursts explicitly** because artificial amplification often shows synchronized activity.
- **Keep feature engineering modular** so features can be added or removed in ablation studies.
- **Use local subgraphs for inference** when analyzing one trend, because the full graph may be too large and can hide local patterns.

### Graph Pipeline Mermaid

```mermaid
flowchart LR
    A[Cleaned Records] --> B[Entity Extraction]
    B --> C[Node Builder]
    B --> D[Edge Builder]
    C --> E[Node Feature Matrix]
    D --> F[Edge List / Adjacency]
    E --> G[NetworkX Graph Assembly]
    F --> G
    G --> H[PyTorch Geometric Data Object]
    H --> I[GraphSAGE Model]
```

### Why this pipeline

NetworkX is useful for graph construction and inspection, while PyTorch Geometric is better suited for model training and inference. This separation makes the pipeline easier to debug and easier to explain academically.

---

## 8. Training Pipeline

The training pipeline builds the GraphSAGE model and optimizes it on labeled data.

### Training Stages

1. **Load processed data**
   - Read preprocessed graph objects and feature tables.
2. **Initialize model**
   - Create the GraphSAGE architecture and classifier head.
3. **Set training configuration**
   - Define batch size, learning rate, epochs, and regularization.
4. **Train**
   - Optimize on the training split.
5. **Validate**
   - Measure generalization on validation data.
6. **Select checkpoint**
   - Keep the best model by validation metric.
7. **Test**
   - Evaluate final performance on the test split.
8. **Persist artifacts**
   - Save model weights, configuration, and preprocessing metadata.

### Training Pipeline Mermaid

```mermaid
flowchart TD
    A[Processed Graph Data] --> B[GraphSAGE Initialization]
    B --> C[Training Loop]
    C --> D[Validation Loop]
    D --> E{Best Metric?}
    E -->|Yes| F[Save Checkpoint]
    E -->|No| C
    F --> G[Test Evaluation]
    G --> H[Save Artifacts]
```

### Why this pipeline

Validation is separated from testing so model selection does not leak evaluation information. This is important for academic rigor and for realistic performance estimates.

---

## 9. Explainability Pipeline

Explainability is a first-class part of TrendGuard, not an optional add-on.

### Explainability Flow

1. **Receive a prediction request**
   - The backend forwards the analyzed trend and its graph context.
2. **Identify target node or subgraph**
   - Choose the trend node or trend-centered neighborhood.
3. **Run GNNExplainer**
   - Estimate which nodes, edges, and features most influence the prediction.
4. **Post-process explanation**
   - Rank influential factors and convert them into human-readable evidence.
5. **Return explanation payload**
   - Provide the frontend with evidence, scores, and supporting graph context.

### Explainability Outputs

- Important nodes
- Important edges
- Important features
- Confidence or importance scores
- Human-readable justification text

### Explainability Pipeline Mermaid

```mermaid
flowchart TD
    A[Model Prediction] --> B[Target Graph or Subgraph]
    B --> C[GNNExplainer]
    C --> D[Important Nodes]
    C --> E[Important Edges]
    C --> F[Important Features]
    D --> G[Explanation Post-processing]
    E --> G
    F --> G
    G --> H[Readable Evidence Payload]
    H --> I[Frontend Explanation Panel]
```

### Why this pipeline

The goal is not just to say a trend is amplified. The system should explain why, using graph evidence that a human reviewer can inspect. That is especially important in academic settings where interpretability matters.

---

## 10. End-to-End System Flow

```mermaid
flowchart LR
    U[User in Frontend] --> V[FastAPI Backend]
    V --> W[Preprocessing Service]
    W --> X[Graph Construction]
    X --> Y[GraphSAGE Inference]
    Y --> Z[Prediction Result]
    Y --> Q[GNNExplainer]
    Q --> R[Explanation Result]
    Z --> U
    R --> U
```

### Runtime Behavior

- The user submits a trend for analysis.
- The backend validates the request.
- The ML layer transforms raw input into a graph representation.
- The GraphSAGE model predicts the class.
- The explainability layer generates supporting evidence.
- The frontend renders both the result and the explanation.

---

## 11. Suggested API Boundaries

The architecture should expose these logical API groups:

- `POST /api/v1/analyze`
  - Submit a trend for classification.
- `POST /api/v1/explain`
  - Request explanation details for a prediction.
- `GET /api/v1/health`
  - Health check.
- `GET /api/v1/model`
  - Model metadata.
- `GET /api/v1/docs`
  - OpenAPI docs through FastAPI.

---

## 12. Shared Contracts

The `shared/` folder should hold cross-layer contracts so the frontend, backend, and ML code agree on the same structure.

### Examples of Shared Types

- Prediction request
- Prediction response
- Explanation response
- Graph summary payload
- Model metadata payload

This prevents accidental drift between frontend forms, backend schemas, and ML outputs.

---

## 13. Recommended Implementation Order

To reduce risk, the system should be implemented in this order:

1. Backend API contracts
2. Data preprocessing pipeline
3. Graph construction pipeline
4. Baseline GraphSAGE model
5. Explainability with GNNExplainer
6. Frontend prediction flow
7. Visualization and reporting
8. Evaluation and experiment tracking

This order keeps the project stable because each layer is built on top of a tested lower layer.

---

## 14. Summary

TrendGuard is designed as a layered, graph-based detection system with strong separation between UI, API, and ML responsibilities. The architecture supports:

- robust experimentation,
- explainable graph predictions,
- maintainable code organization,
- and professor-level academic analysis.

The next phase should create the concrete project files, API schemas, and package bootstraps based on this architecture.
