# Twiggy Genie — System Architecture

## 1. Architecture Overview

Twiggy Genie separates natural-language interpretation from
transactional execution. The LLM selects tools and generates
responses, while the commerce backend manages data retrieval,
business rules, authentication and order execution.

```mermaid
flowchart TD
    U[User] --> F[React Frontend]
    F --> A[FastAPI Backend]
    A --> G[Genie Orchestrator]
    G <-->|Inference and Tool Selection| L[Groq LLM]
    G <-->|Authenticated Tool Calls| M[MCP Server]
    X[External MCP Client] <-->|MCP Protocol| M
    M --> B[Commerce and Validation Layer]
    B <--> D[(Neon PostgreSQL)]
    B --> P[Order Preview]
    P --> F
    F --> H[Explicit Human Confirmation]
    H --> A
    A --> G
    B --> O[Order Lifecycle]
```

## 2. Architectural Components

| Component | Implementation | Responsibility |
|---|---|---|
| Presentation layer | React, Vite | Chat, user profiles, cart and checkout |
| API layer | FastAPI | Authentication and application endpoints |
| Authentication | JWT, password hashing | User identity and protected resources |
| Orchestration | Python | Conversation state, tool selection and execution |
| Inference | Groq, GPT-OSS 120B | Request interpretation and response synthesis |
| Tool interface | MCP Python SDK | Structured, authenticated commerce operations |
| Business logic | Python, SQLAlchemy | Deterministic constraint validation |
| Persistence | Neon PostgreSQL | Users, catalogue, carts and orders |
| Schema management | Alembic | Version-controlled database migrations |
| Deployment | Docker, Render | Application packaging and hosting |

## 3. Request Execution Flow

```mermaid
sequenceDiagram
    actor User
    participant UI as React
    participant Genie as Genie Orchestrator
    participant LLM as LLM Provider
    participant MCP as MCP Server
    participant DB as PostgreSQL

    User->>UI: Natural-language request
    UI->>Genie: Authenticated chat request
    Genie->>LLM: Context and available tool schemas
    LLM-->>Genie: Tool selection and arguments
    Genie->>MCP: Authenticated tool call
    MCP->>DB: Query or validated commerce operation
    DB-->>MCP: Database results
    MCP-->>Genie: Structured tool response
    Genie->>LLM: Validated tool results
    LLM-->>Genie: Final response
    Genie-->>UI: Response and execution trace
    UI-->>User: Recommendations or cart state
```

When catalogue searches produce no matching results, a deterministic
response preserves existing restrictions instead of relying on
unrestricted LLM response generation.

## 4. Data Architecture

The PostgreSQL database stores:

- User identity and dietary profiles.
- Restaurant records.
- Dish records and associated restaurant identifiers.
- User-specific carts and cart items.
- Order previews and confirmation state.
- Orders and order items.

SQLAlchemy provides the application-to-database mapping.
Alembic maintains database schema changes.

The supplied restaurant and dish datasets are imported through
the database seed script.

## 5. MCP Tool Interface

The MCP server exposes ten tools:

- search_restaurants
- get_menu
- add_to_cart
- view_cart
- update_cart
- clear_cart
- preview_order
- place_order
- track_order
- cancel_order

The MCP interface allows commerce capabilities to be consumed
by both the internal Genie agent and authenticated external
MCP clients.

Tool arguments are validated against structured schemas.

## 6. Safety and Transaction Boundaries

The LLM is not the source of truth for prices, allergens,
cart contents or order state.

The backend enforces:

- User authentication and resource ownership.
- Dietary restrictions.
- Allergen exclusions based on catalogue metadata.
- Budget constraints.
- Applicable delivery-time constraints.
- Single-restaurant cart consistency.
- Confirmation validity and cart-version checks.
- Duplicate order protection.

The conversational agent cannot independently invoke order
placement. Users must explicitly confirm the order preview
through the application's confirmation workflow.

These controls reduce reliance on prompt instructions alone.
They do not constitute real-world food safety certification.

## 7. Order Lifecycle

```mermaid
flowchart TD
    A[Cart] --> B[Validated Order Preview]
    B --> C{User Confirmation}
    C -->|Not confirmed| A
    C -->|Confirmed| D[PLACED]
    D --> E[ACCEPTED]
    E --> F[PREPARING]
    F --> G[OUT_FOR_DELIVERY]
    G --> H[DELIVERED]
    D --> I[CANCELLED]
    E --> I
    F --> I
```

Order states and delivery estimates are simulated.
Cancellation is subject to backend eligibility checks.

## 8. Deployment Architecture

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| R[Render Docker Service]
    X[External MCP Client] -->|HTTPS| R
    R -->|Database Connection| N[(Neon PostgreSQL)]
    R -->|LLM API| G[Groq]
    S[GitHub Repository] -->|Deployment Build| R
```

The frontend is compiled during the Docker build and served
by the FastAPI application.

Database records are persisted externally in Neon PostgreSQL.
Credentials are supplied through environment variables.

The free Render service may spin down after inactivity and
automatically resumes when a new request arrives.

## 9. Reliability and Limitations

- Bounded LLM orchestration and tool execution.
- HTTP client timeouts.
- Retry handling for invalid tool generation.
- Controlled service-error responses.
- Deterministic handling of empty catalogue results.
- In-memory conversational state.
- External inference-provider rate limits.
- Free-hosting cold-start latency.
- Simulated commerce rather than real payment or delivery integration.

## 10. Verification

The implementation includes separate smoke tests for:

- Commerce and order lifecycle.
- MCP authentication and tool execution.
- LLM tool selection and response synthesis.
- End-to-end Genie workflows.

Targeted regression testing additionally verifies preservation
of soy-allergy restrictions when catalogue searches return
no matching dishes.

Refer to README.md for observed test results, evaluation
limitations and development history.
