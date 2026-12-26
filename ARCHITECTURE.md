# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food ordering system that combines a conversational AI agent with a structured backend and Model Context Protocol (MCP) tools.

The system allows users to discover restaurants, browse dishes, manage carts, preview orders, place orders, and track or cancel orders.

Google Gemini handles natural-language interaction, while the backend performs the actual business operations and enforces food safety and order confirmation rules.

## 2. High-Level Architecture

```mermaid
flowchart TD
    U[User] --> UI[Web Interface]
    UI --> API[FastAPI Backend]
    API --> AUTH[Authentication and Profile]
    API --> AGENT[Gemini AI Agent]
    AGENT --> MCP[MCP Server]
    MCP --> TOOLS[Eight MCP Tools]
    TOOLS --> COMMERCE[Commerce Layer]
    COMMERCE --> SAFETY[Diet and Allergen Checks]
    COMMERCE --> CONFIRM[Order Confirmation]
    COMMERCE --> DB[(Database)]
    AGENT --> GEMINI[Google Gemini API]
```

## 3. Main Components

### 3.1 Frontend

Location: `static/index.html`

The frontend provides the browser-based interface for users to:
- Register and log in.
- Enter food preferences.
- Chat with Genie.
- Interact with food ordering functionality.

The frontend communicates with the FastAPI backend through HTTP requests.

### 3.2 FastAPI Backend

Location: `twiggy/api.py`

FastAPI acts as the central application layer.

Responsibilities:
- Handle user registration and authentication.
- Manage user profiles.
- Expose restaurant and menu endpoints.
- Manage carts and orders.
- Handle chat requests.
- Handle order confirmation requests.
- Serve the frontend.

### 3.3 Authentication

Location: `twiggy/auth.py`

Authentication uses password hashing and token hashing.

Protected endpoints identify users through bearer tokens.

### 3.4 Gemini AI Agent

Location: `twiggy/agent.py`

The AI agent:
- Receives natural-language user requests.
- Uses Google Gemini to understand user intent.
- Selects appropriate MCP tools.
- Processes tool results.
- Generates conversational responses.

The agent does not independently execute database operations. It requests actions through the MCP tools.

### 3.5 MCP Server

Location: `twiggy/mcp_server.py`

The MCP server exposes backend capabilities through Streamable HTTP.

Available tools:

| Tool | Responsibility |
|---|---|
| `search_restaurants` | Search restaurants and dishes |
| `get_menu` | Retrieve restaurant menu |
| `add_to_cart` | Add items to cart |
| `view_cart` | Retrieve cart contents |
| `preview_order` | Generate order preview |
| `place_order` | Place confirmed order |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

MCP allows the AI agent to interact with the backend through structured tool calls.

#### MCP authentication

The MCP server authenticates requests using Bearer tokens.

1. The client sends a Bearer token with the MCP request.
2. The server extracts the token from the authorization header.
3. The token is hashed using the application's token-hashing function.
4. The hash is matched against the stored user token hash.
5. The associated user is identified before the tool executes.

Missing or invalid tokens are rejected. MCP operations are therefore performed in the context of an authenticated user.

### 3.6 Catalog and Commerce

Locations:
- `twiggy/catalog.py`
- `twiggy/commerce.py`

The catalog layer handles:
- Dish filtering.
- Restaurant opening hours.
- Estimated delivery time.
- Dietary restrictions and allergens.

The commerce layer handles:
- Restaurant search.
- Menu retrieval.
- Cart operations.
- Order preview.
- Order placement.
- Order tracking.
- Order cancellation.

### 3.7 Food Safety

Location: `twiggy/safety.py`

Safety checks are implemented as backend logic rather than relying only on AI instructions.

The system checks:
- Dietary compatibility.
- Jain-friendly classification.
- Declared allergens.
- Missing allergen information.

Unsafe dishes are filtered out or rejected.

### 3.8 Order Confirmation

Location: `twiggy/confirmation.py`

The confirmation mechanism uses unique confirmation IDs.

Each confirmation is:
- Associated with a specific user.
- Bound to the cart contents.
- Time-limited.
- Single-use.

The system also checks high-value orders and requires additional confirmation when applicable.

For orders exceeding the configured confirmation threshold, the caller must provide `extra_confirmed=true` to proceed.

This is a boolean confirmation flag supplied by the client. It is not an independent second authentication factor or proof of the user's identity. The backend enforces the flag before allowing the order to proceed.

### 3.9 Database

Location: `twiggy/db.py`

SQLAlchemy manages database access.

The database stores information related to:
- Users and profiles.
- Restaurants and their dishes.
- Cart items linked to users and dishes.
- Orders linked to users and restaurants.
- Confirmation records linked to users.

Important database relationships:
- A user can have multiple cart items, orders and confirmation records.
- A restaurant can have multiple dishes and orders.
- Each cart item links one user to one dish.
- A unique constraint on `(user_id, dish_id)` prevents duplicate cart rows.
- Order items are stored as a JSON snapshot inside the order record, preserving dish names and prices at order time.

The application uses PostgreSQL through `DATABASE_URL`. SQLAlchemy creates missing tables using `Base.metadata.create_all`; schema migrations are not currently implemented.

## 4. Request Flow

### 4.1 Food Discovery

1. The user sends a natural-language request.
2. FastAPI forwards the request to the Gemini agent.
3. Gemini determines the appropriate search operation.
4. The agent calls the relevant MCP tool.
5. The commerce and catalog layers search available restaurants and dishes.
6. Dietary and allergen checks are applied.
7. Results are returned to the agent.
8. Genie presents suitable options to the user.

### 4.2 Adding Items to Cart

1. The user selects a dish.
2. The agent calls `add_to_cart`.
3. The commerce layer validates the requested item and quantity.
4. Safety and availability checks are applied.
5. The cart is updated.
6. The updated cart is returned.

### 4.3 Order Placement

1. The user requests an order preview.
2. The backend validates the cart.
3. A confirmation ID is generated.
4. The order preview is returned to the frontend.
5. The user confirms the order.
6. The confirmation endpoint invokes the order-placement operation.
7. The backend validates the confirmation ID and any additional confirmation requirements.
8. The order is stored in the database.

### 4.4 Order Tracking and Cancellation

1. The user requests order tracking or cancellation.
2. The agent invokes the appropriate MCP tool.
3. The commerce layer checks the order and its ownership.
4. The current order status is returned or updated.

The order lifecycle uses five simulated stages:

1. `PLACED`
2. `ACCEPTED`
3. `PREPARING`
4. `OUT_FOR_DELIVERY`
5. `DELIVERED`

The simulator advances the order stage approximately every 60 seconds based on elapsed time.

Cancellation is permitted only when the order status is `PLACED` or `ACCEPTED`. Orders in later stages cannot be cancelled through the commerce layer.

## 5. Security and Reliability

The system includes:
- Bearer-token authentication.
- Password and token hashing.
- User-specific cart and order operations.
- Backend-enforced dietary and allergen checks.
- Single-use confirmation IDs.
- Cart fingerprint validation.
- Confirmation expiry.
- Additional high-value order confirmation.
- Separation of AI-generated responses from backend business rules.

## 6. Evaluation Architecture

Location: `eval/run_eval.py`

The evaluation system uses a dataset of 40 intents.

It checks scenarios involving:
- Dietary restrictions.
- Allergen restrictions.
- Food discovery.
- Clarification requests.
- Order confirmation.
- Prompt-injection resistance.

The evaluation runner records:
- Pass/fail status.
- Detected constraint violations.
- MCP tool calls.
- Latency.
- Token usage.
- Estimated API cost.

Final evaluation results are maintained in the project README and generated evaluation report. Results can vary depending on restaurant availability, Gemini service reliability and network conditions. The evaluator also rejects fallback responses that indicate the agent could not complete a request.

## 7. Deployment

The application is deployed on Render.

- Application: https://twiggy-genie-uyp4.onrender.com
- MCP endpoint: https://twiggy-genie-uyp4.onrender.com/mcp

Environment variables are configured separately from source code.

## 8. Known Limitations

- Conversational memory is currently held in application memory and may be lost after restart.
- ETA calculations use simplified distance and speed assumptions.
- Restaurant availability depends on opening hours and dataset contents.
- Gemini service availability and rate limits can affect response reliability.
- Concurrent PostgreSQL requests have not been fully stress-tested.

## 9. Design Trade-offs

The following design decisions were made to balance implementation complexity, reliability and development time.

| Decision | Trade-off |
|---|---|
| Gemini for natural-language understanding | Provides flexible conversational interaction, but introduces external API dependency, latency and usage costs. |
| MCP for AI-to-backend interaction | Provides structured and reusable tool interfaces, but adds an additional integration layer. |
| Backend-enforced safety rules | Improves consistency and prevents reliance on AI-generated safety decisions, but requires maintaining separate validation logic. |
| PostgreSQL with SQLAlchemy | Provides relational data integrity and structured queries, but requires database configuration and connection management. |
| JSON snapshots for order items | Preserve dish names and prices at purchase time, but make individual order-item updates less flexible. |
| In-memory conversational state | Simplifies implementation, but conversation context may be lost when the application restarts. |
| Simulated order progression and ETA | Makes order tracking demonstrable without external delivery integrations, but does not represent real-time delivery operations. |

These decisions prioritize a working, testable food-ordering system while leaving room for future improvements such as persistent conversational memory, real-time delivery integration and more extensive load testing.