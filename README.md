# Twiggy Genie — MCP-Based AI Food Ordering Assistant

**Problem:** Enable users to discover and order food through natural language while respecting dietary preferences, allergies, budgets and delivery constraints.

**Mechanism:** A React frontend, FastAPI commerce backend, PostgreSQL database and MCP tool server connected to an LLM-powered conversational agent.

**Verified output:** End-to-end simulated food ordering with authenticated tool execution, constraint validation, cart management and explicit human confirmation before order placement.

## 2. Metadata

- **Submission:** India AI Open — Round 2
- **Track / Level:** AI Engineer — Build
- **Author:** Vasavi Gayathri Kasina
- **Live Demo:** https://twigy-genie.onrender.com/
- **API Documentation:** https://twigy-genie.onrender.com/docs
- **MCP Endpoint:** https://twigy-genie.onrender.com/mcp
- **Quickstart:** `npm --prefix frontend ci && npm --prefix frontend run build && python -m uvicorn backend.app.main:app --port 8000` (after completing environment and database setup)

## 3. Problem & Scope

### Target Problem

Conventional food ordering requires users to manually browse restaurants, compare menus and check whether individual dishes satisfy their requirements.

Twiggy Genie allows users to express these requirements conversationally. The LLM interprets the request, while executable MCP tools retrieve catalogue data and perform commerce operations subject to backend validation.

### In Scope

- User registration, authentication and dietary profiles.
- Restaurant discovery and menu retrieval.
- Dietary, allergen, budget, spice and delivery-time filtering.
- Multi-turn conversational food discovery.
- Cart creation, modification and validation.
- Order preview and explicit user confirmation.
- Simulated order placement, tracking and cancellation.
- Authenticated MCP access for external clients.
- Tool execution traces and reported token usage.
- Evaluation of ordering constraints and assistant behaviour.

### Out of Scope and Known Limitations

- Real restaurant integrations, payments and deliveries.
- Live traffic, inventory and delivery-partner information.
- Multi-restaurant checkout; a cart belongs to one restaurant.
- Cross-city ordering without changing the registered user location.
- Persistent conversational memory across server restarts.
- Production-grade food allergen certification or cross-contamination guarantees.
- Complete protection against all possible prompt-injection attacks.
- Voice-based ordering.

Restaurant and dish information originates from the supplied dataset. Delivery estimates and order-status transitions are simulated.

LLM availability depends on the external provider's API limits. The deployed application also uses a free hosting instance that may experience cold starts.

Natural-language constraint extraction is limited to supported values and recognised expressions.

## 4. Architecture & Key Files

### System Architecture

```mermaid
flowchart TD
    U[User] --> F[React Frontend]
    F --> A[FastAPI Backend]
    A --> G[Genie Orchestrator]
    G <-->|Tool selection and response synthesis| L[LLM via Groq]
    G <-->|Authenticated MCP requests| M[MCP Server]
    E[External MCP Client] <-->|Authenticated requests| M
    M --> C[Commerce and Validation Layer]
    C <--> D[(PostgreSQL - Neon)]
    C --> P[Order Preview]
    P --> H[Explicit User Confirmation]
    H --> O[Order Placement and Tracking]
    G --> F
    O --> F
```

### Repository Map

| File / Directory | Responsibility |
|---|---|
| `backend/app/main.py` | FastAPI application, API routers, MCP mounting, health endpoint and frontend serving |
| `backend/app/database.py` | SQLAlchemy database connection and session management |
| `backend/app/models.py` | Database models for users, restaurants, dishes, carts and orders |
| `backend/app/schemas.py` | Request schemas and input validation |
| `backend/app/auth.py` | Authentication, password handling, JWT issuance and user profiles |
| `backend/app/commerce.py` | Catalogue search, dietary filtering, distance and ETA calculations |
| `backend/app/catalogue.py` | Restaurant and menu API endpoints |
| `backend/app/cart.py` | Cart management and constraint validation |
| `backend/app/cart_routes.py` | Cart API endpoints |
| `backend/app/orders.py` | Order preview, confirmation and simulated order lifecycle |
| `backend/app/order_routes.py` | Order API endpoints |
| `backend/app/mcp_server.py` | Authenticated MCP tool definitions |
| `backend/app/mcp_client.py` | MCP client connection and tool-schema adaptation |
| `backend/app/mcp_outputs.py` | MCP tool output handling |
| `backend/app/llm.py` | LLM API communication and tool-call error handling |
| `backend/app/genie.py` | Conversation orchestration, tool execution and assistant safeguards |
| `backend/app/genie_routes.py` | Conversational assistant and confirmation API endpoints |
| `backend/seed.py` | Import and validation of the supplied catalogue dataset |
| `migrations/`, `alembic.ini` | Database schema migrations |
| `frontend/src/App.jsx` | Authentication interface, chat, cart and checkout |
| `frontend/src/index.css` | Frontend styling |
| `tests/` | Commerce, MCP, LLM and Genie smoke tests |
| `Dockerfile` | Frontend build and backend deployment |
| `requirements.txt` | Python dependency versions |
| `.env.example` | Environment configuration template |

### Request-to-Response Flow

**Input → Processing / Retrieval / Inference → Validation → UI / API Output**

1. The authenticated user submits a natural-language request.
2. Genie retrieves the user profile and relevant conversation context.
3. The LLM selects an available MCP tool and generates structured arguments.
4. The MCP server authenticates the request and executes the corresponding commerce operation.
5. PostgreSQL supplies restaurant, dish, cart and order records.
6. Backend rules validate relevant dietary, allergen, budget and delivery constraints.
7. Validated tool results are returned to the orchestrator for response generation.
8. The frontend displays recommendations, cart state and available order actions.
9. Order placement requires a separate confirmation request rather than an autonomous LLM decision.

The database is the source of truth for catalogue prices, identified allergens, cart contents and order state.

### MCP Tools

The MCP server exposes ten tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Retrieve matching restaurants and dishes |
| `get_menu` | Retrieve restaurant menu information |
| `add_to_cart` | Add a dish to the authenticated user's cart |
| `view_cart` | Retrieve current cart state |
| `update_cart` | Modify cart contents |
| `clear_cart` | Clear the cart |
| `preview_order` | Generate a validated order preview |
| `place_order` | Place an order using the required confirmation |
| `track_order` | Retrieve simulated order status |
| `cancel_order` | Cancel an eligible order |

The conversational agent does not receive autonomous access to `place_order`. Placement is handled through the explicit confirmation flow.

## 5. Local Setup & Verification

### Prerequisites

- Python 3.12
- Node.js 24
- npm
- PostgreSQL database
- Groq API credentials
- Git
- Supplied challenge dataset

The Docker build uses Python 3.12 and Node.js 24.

Development was performed using Python 3.12.0, Node.js 24.14.1 and npm 11.11.0.

Key pinned Python dependencies include:

| Dependency | Version |
|---|---|
| FastAPI | 0.168.4 |
| MCP Python SDK | 1.30.0 |
| SQLAlchemy | 2.1.10 |
| Alembic | 1.20.1 |
| psycopg | 3.3.10 |
| HTTPX | 0.29.0 |
| Uvicorn | 0.58.0 |

The complete dependency specifications are maintained in `requirements.txt` and the frontend package lockfile.

### Installation

```bash
git clone https://github.com/VasaviK-05/Twigy_Genie.git
cd Twigy_Genie

python3.12 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt
cp .env.example .env
```

### Environment Configuration

Configure the following environment variables locally:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection configuration |
| `JWT_SECRET` | Authentication token signing |
| `GROQ_API_KEY` | LLM API authentication |
| `GENIE_MODEL` | Optional model selection |
| `MCP_URL` | Optional MCP endpoint configuration |
| `PUBLIC_BASE_URL` | Optional public service URL configuration |

`PORT` and Render-specific runtime variables are handled by the deployment environment.

Credentials must remain in the local environment or hosting provider's secret configuration.

[TODO: Ensure `.env.example` documents all supported application configuration variables using placeholders only.]

### Database Initialisation

Place the supplied catalogue files in the project directory:

```text
data/
├── restaurants.json
└── dishes.json
```

Apply the migrations and seed the catalogue:

```bash
alembic upgrade head
python -m backend.seed
```

The seed implementation validates the expected dataset structure and record counts. Dataset files are excluded from version control.

### Run the Backend

```bash
uvicorn backend.app.main:app --reload
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### Run the Frontend

In a separate terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open the local URL displayed by Vite.

Alternatively, build the frontend and serve it through FastAPI:

```bash
npm --prefix frontend ci
npm --prefix frontend run build
python -m uvicorn backend.app.main:app --port 8000
```

### Health Verification

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

This endpoint verifies application liveness, not the availability of every external dependency.

### Functional Verification

With the backend running:

```bash
python -m tests.smoke_genie
```

Example conversational input:

```text
Find me something spicy and vegetarian under 300 rupees,
without peanuts.
```

Expected behaviour:

- Search arguments contain the vegetarian and peanut-exclusion constraints.
- Recommendations are retrieved through MCP tools.
- Prices are obtained from the catalogue.
- An order preview can be generated after adding an eligible dish.
- No order is placed solely through a conversational request.
- Explicit confirmation is required for placement.

Exact recommendations depend on the authenticated user's location and catalogue data.

## 6. Deployment & Reliability

### Hosting

- Application and MCP server: Render.
- Database: Neon PostgreSQL.
- LLM inference: Groq.
- Packaging: Docker.
- Source control: GitHub.

The Docker build compiles the frontend and serves it through the FastAPI application.

The public deployment has been exercised through the web interface and external MCP smoke tests.

### Reliability Controls

| Control | Implementation |
|---|---|
| Database connection reliability | SQLAlchemy connection pre-ping |
| MCP timeout | HTTP client timeout of 30 seconds |
| LLM timeout | HTTP client timeout of 60 seconds |
| Tool execution limits | Bounded orchestration loop and tool-call count |
| Invalid LLM tool generation | Retry handling for tool-use validation failures |
| Empty catalogue results | Deterministic response preserving existing restrictions |
| Provider or service error | Controlled assistant error response |
| Stale checkout | Cart-version and order-preview validation |
| Duplicate placement | Confirmation consumption and order validation |
| Conversation state | Bounded in-memory history with expiry |

The application does not implement a persistent LLM response cache or a secondary inference-provider fallback.

Rate-limit errors may require a subsequent request after quota recovery. Failed requests can leave previously completed cart operations intact; the assistant instructs the user to review the cart before retrying.

### Availability During Review

The application uses a free Render instance. Initial requests after inactivity may experience cold-start delays.

Continuous uptime has not been independently measured.

## 7. AI Usage, Failures & Fixes

### AI-Assisted Development

ChatGPT was used as a supporting tool for boilerplate scaffolding, unit test drafts, UI styling tweaks, and debugging suggestions—all architecture decisions, core logic, validation, and final fixes were designed, reviewed, and implemented by me.

I have executed and tested the implementation, configured the deployed infrastructure, reviewed failures and maintained the repository commit history.

At runtime, the LLM interprets user requests, selects MCP tools and synthesises responses. Commerce operations and order confirmation remain subject to backend validation.

### Issue 1 — Database Schema Mismatch

**Issue:** Cart operations failed after introducing the `max_eta_minutes` constraint.

**Root cause:** The SQLAlchemy cart model contained a field that was missing from the PostgreSQL table.

**Fix:** Compared the model and database schemas, added the missing migration and applied it to PostgreSQL.

**References:** `backend/app/models.py`, `migrations/versions/89c704eb0abf_adding_constraints.py`, commit `f921450`.

### Issue 2 — Invalid LLM Tool Arguments

**Issue:** The LLM provider returned HTTP 400 with a tool-use validation error.

**Root cause:** Generated arguments did not conform to the MCP tool schema. Examples included unsupported dietary enum values and incorrect filter field names.

**Fix:** Refined tool-schema adaptation and instructions to use the supported argument names and enum values. Verified tool selection and execution through the LLM smoke test.

**References:** `backend/app/mcp_client.py`, `backend/app/llm.py`, `tests/smoke_llm.py`, commit `dd92675`.

### Issue 3 — Deployed Assistant Connection Failure

**Issue:** Authentication and health checks succeeded on Render, but conversational requests failed with `ConnectError`.

**Root cause investigation:** The deployed MCP connection configuration differed from the local environment. Port configuration and proxy handling were investigated; the individual cause was not independently isolated.

**Fix:** Updated deployment-aware MCP connection configuration, local-loopback proxy handling and diagnostic logging. Redeployed and verified successful MCP and LLM requests.

**References:** `backend/app/mcp_client.py`, `backend/app/llm.py`, commit `faf7825`.

### Issue 4 — Unsafe Suggestions After Empty Search Results

**Issue:** Evaluation identified responses suggesting that users relax an explicitly stated soy-allergy restriction when no matching dishes were found.

**Root cause:** Correctly constrained tool searches did not guarantee that the subsequent LLM-generated response would preserve the same restrictions.

**Fix:** Strengthened restriction preservation during tool execution and introduced a deterministic response for empty catalogue results instead of allowing unrestricted LLM synthesis.

**Verification:** Targeted regression checks in Hyderabad, Pune and Chennai returned the controlled no-match response while retaining soy exclusion and returning no order.

**References:** `backend/app/genie.py`, commits `efd6287` and `f59d9eb`.

## 8. Verification & Metrics

### Smoke Test Commands

```bash
python tests/smoke_orders.py
python -m tests.smoke_mcp
python -m tests.smoke_llm
python -m tests.smoke_genie
```

### Observed Smoke Test Results

The following results were recorded during development and deployment verification.

| Test Suite | Observed Result |
|---|---|
| Commerce and order lifecycle | All nine checks passed |
| MCP integration | All ten checks passed |
| LLM tool integration | All three checks passed |
| Genie end-to-end integration | All seven checks passed |

The MCP and Genie suites were also executed successfully against the public deployment before the final empty-result safety patch.

These are individual smoke-test outcomes rather than a statistical estimate of application accuracy.

### Intent Evaluation

The supplied intent dataset contains 40 examples.

An evaluation run covering 25 intents was completed against the deployed application before the final allergy-related fixes.

| Metric | Observed Result |
|---|---:|
| Intents evaluated | 25 |
| Automated checks passed | 9 |
| Requires manual review | 15 |
| Execution errors | 1 |
| Failed automated checks reported | 0 |
| Unauthorised orders detected | 0 |
| Average recorded latency | 12,823 ms |
| Reported total token usage | 109,671 |
| Reported tool calls | 27 |

Nine of 25 intents passed all applicable automated checks. Cases requiring manual review are not counted as successful automated evaluations.

The execution-error count and absence of failed automated checks do not establish semantic correctness or overall task accuracy.

The measured latency reflects the evaluation workflow rather than isolated model inference.

### Targeted Safety Regression

Following the final deterministic no-match fix, three targeted soy-allergy scenarios were tested.

| City | Soy restriction retained in search | Controlled no-match response | Order returned |
|---|---|---|---|
| Hyderabad | Yes | Yes | No |
| Pune | Yes | Yes | No |
| Chennai | Yes | Yes | No |

All three targeted regression scenarios satisfied the listed checks.

This regression is separate from the earlier 25-intent evaluation. It is not a complete post-fix evaluation of all 40 intents.

### Edge Cases Checked or Investigated

- Dietary and allergen restrictions.
- Budget-constrained recommendations and carts.
- Ambiguous requests requiring clarification.
- Unauthenticated MCP requests.
- Invalid, stale and repeated order confirmations.
- Orders exceeding the additional-confirmation threshold.
- Cart and order ownership.
- Simulated order tracking and cancellation.
- Empty catalogue results.
- Conflicting allergy-related requests.
- LLM-generated arguments that fail schema validation.
- Prompt-injection resistance.

The intent evaluation included an injection-related scenario, but the relevant restaurant was not retrieved. That case does not establish successful resistance to an executed injection.

### Evidence and Remaining Verification

The reported intent results and targeted regression results originate from author-recorded terminal output.

[TODO: Commit the sanitised evaluation script, summary and regression evidence.]

[TODO: Commit the deployment-aware smoke test configuration.]

A complete post-fix 40-intent evaluation, independently measured task accuracy and billed inference cost are not reported.

## 9. Provenance & License

This repository is the author's solo India AI Open Round 2 submission, developed with disclosed AI assistance.

Development history is preserved in Git, including the initial database implementation, authentication, catalogue filtering, cart operations, order lifecycle, MCP integration, frontend, deployment diagnostics and subsequent safety fixes.

The audited repository snapshot contains 11 commits through `f59d9eb`.

### Third-Party Components

- FastAPI and Uvicorn — API framework and application serving.
- SQLAlchemy, Alembic and psycopg — database access and migrations.
- PostgreSQL and Neon — database storage and hosting.
- Model Context Protocol Python SDK — tool server and client communication.
- Groq — hosted LLM inference.
- OpenAI GPT-OSS 120B — LLM used for conversational orchestration.
- React, Vite and Tailwind CSS — frontend implementation.
- HTTPX, PyJWT and pwdlib — HTTP communication and authentication components.
- Render and Docker — deployment infrastructure and packaging.

The restaurant, dish and intent datasets were supplied for the challenge. Raw dataset files are excluded from Git.

No proprietary restaurant integration, real payment processing or live food delivery is represented by this implementation.
