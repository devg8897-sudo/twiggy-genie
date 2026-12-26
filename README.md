# Twiggy Genie 🍔

**An AI-powered food ordering assistant built using Python, FastAPI, Google Gemini, SQLAlchemy and Model Context Protocol (MCP).**

Twiggy Genie allows users to discover restaurants, explore menus, manage shopping carts, preview orders, place orders and track or cancel orders through a conversational AI interface.

## Features

### AI-powered food assistant
- Conversational food discovery using Google Gemini.
- Understands food preferences and ordering requests.
- Uses MCP tools to interact with the backend.
- Supports conversational ordering and cart updates.

### Restaurant and dish discovery
- Search restaurants in the user's city.
- Search dishes by name and cuisine.
- Filter by price, delivery time, rating and spice level.
- Consider restaurant opening hours and estimated delivery time.

### Cart and order management
- Add dishes to the cart.
- Update quantities and remove items.
- View cart contents.
- Preview orders before confirmation.
- Place, track and cancel orders.

### Food safety
- Supports vegetarian, eggetarian, non-vegetarian and Jain dietary preferences.
- Checks declared food allergens.
- Rejects dishes with unknown allergen information when the user has declared allergens.
- Uses user-bound, cart-bound, expiring, single-use confirmation IDs.
- Requires additional confirmation for orders above ₹2,000 or applicable budget limits.
- Treats tool outputs as data rather than trusted instructions.

### MCP integration

The application exposes a Streamable HTTP MCP server at `/mcp`.

It provides eight tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

#### MCP tool descriptions

| Tool | Purpose |
|---|---|
| `search_restaurants` | Find restaurants using cuisine, price, rating, delivery time and dietary filters. |
| `get_menu` | Retrieve a restaurant's menu with optional filters. |
| `add_to_cart` | Add a dish, change its quantity or remove it. |
| `view_cart` | View the user's current cart. |
| `preview_order` | Review cart items, total price and confirmation requirements. |
| `place_order` | Place an order using a valid confirmation ID. |
| `track_order` | Track a specific order or the user's latest order. |
| `cancel_order` | Cancel an order if its current status permits cancellation. |

All MCP tools require a valid user Bearer token. The server validates the token and identifies the associated user before executing operations.

#### Connecting an MCP client

The deployed MCP server is available at:

```text
https://twiggy-genie-uyp4.onrender.com/mcp
```

To connect an MCP-compatible client:

1. Add a remote MCP server using the URL above.
2. Select Bearer token authentication.
3. Generate an evaluation token using the `/api/eval/token` endpoint.
4. Provide the generated token as the Bearer token.
5. Connect and allow the client to discover the eight Twiggy Genie tools.

The MCP server uses Streamable HTTP transport and validates user authentication before executing tools.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| AI model | Google Gemini |
| AI integration | Google GenAI SDK |
| Tool integration | MCP |
| ORM | SQLAlchemy |
| Database | PostgreSQL |
| Frontend | HTML, CSS, JavaScript |
| Testing | Pytest |
| Server | Uvicorn |

## AI Usage Disclosure

This section explains how AI was used in the application and as a supporting tool during development.

### AI Used in the Application

**Model:** Google Gemini 3.5 Flash-Lite

Gemini powers Twiggy Genie's food-ordering assistant by understanding user requests, preferences and dietary requirements, and selecting relevant MCP tools.

### Backend Validation and Safety

Critical operations are handled by backend logic, including:
- Dietary and allergen validation.
- Cart and order verification.
- User authentication.
- Order confirmation and MCP tool validation.

### AI-Assisted Development

ChatGPT was used as a supporting assistant for development guidance, debugging, code suggestions, testing and documentation. The project was developed, integrated, tested and deployed by me, with AI assistance used where helpful. Suggestions were reviewed and tested before implementation.

## Architecture Overview

Twiggy Genie follows a layered architecture in which the frontend communicates with the FastAPI backend, while the Gemini agent uses MCP tools to interact with backend services.

```text
User
  |
  v
Web Interface (HTML, CSS, JavaScript)
  |
  v
FastAPI Backend
  |
  v
Gemini Conversational Agent
  |
  v
MCP Tools (8 tools)
  |
  v
Backend Services
  |
  v
PostgreSQL Database
```

**Request flow:**
1. The user submits a food-related request through the web interface.
2. FastAPI handles the incoming request.
3. The Gemini agent interprets the request and determines the appropriate action.
4. MCP tools provide structured access to restaurant discovery, menus, carts and orders.
5. Backend services perform authentication, safety checks, business logic and database operations.
6. PostgreSQL stores user, restaurant, dish, cart and order data.



## Project Structure

```text
twiggy-genie/
├── data/
│   ├── restaurants.json
│   ├── dishes.json
│   └── intents.json
├── eval/
│   ├── run_eval.py
│   └── results.json
├── static/
│   └── index.html
├── tests/
├── twiggy/
│   ├── agent.py
│   ├── api.py
│   ├── auth.py
│   ├── catalog.py
│   ├── commerce.py
│   ├── confirmation.py
│   ├── db.py
│   ├── import_data.py
│   ├── mcp_server.py
│   └── safety.py
├── .env.example
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites
- Python 3.12 or compatible version.
- PostgreSQL database.
- Google Gemini API key.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/devg8897-sudo/twiggy-genie.git
cd twiggy-genie
```

### 2. Create a virtual environment

Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Use `.env.example` as a reference:

```env
DATABASE_URL=your_database_connection_string
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never commit your `.env` file or expose API keys publicly.

### 5. Create database tables and import data

```bash
python -m twiggy.import_data
```
### 6. Start the application

```bash
python -m uvicorn twiggy.api:app --reload
```

Open:

- Web application: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- MCP endpoint: http://127.0.0.1:8000/mcp

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/signup` | Register a user |
| POST | `/api/login` | Authenticate a user |
| GET | `/api/profile` | Get user profile |
| PUT | `/api/profile` | Update profile |
| GET | `/api/restaurants` | Search restaurants |
| GET | `/api/restaurants/{restaurant_id}/menu` | Get menu |
| GET | `/api/cart` | View cart |
| POST | `/api/cart/items` | Add cart item |
| PUT | `/api/cart/items/{dish_id}` | Update quantity |
| DELETE | `/api/cart/items/{dish_id}` | Remove item |
| POST | `/api/cart/preview` | Preview order |
| POST | `/api/orders` | Place order |
| GET | `/api/orders/{order_id}` | Track order |
| POST | `/api/orders/{order_id}/cancel` | Cancel order |
| POST | `/api/chat` | Chat with Genie |
| POST | `/api/chat/confirm` | Confirm an order |

### Getting an evaluation token

Create a user profile and receive an authentication token.

**PowerShell:**

```powershell
$body = @{
    diet = "veg"
    allergens = @("peanuts")
    city = "Bengaluru"
    budget = 500
} | ConvertTo-Json

$response = Invoke-RestMethod -Method Post `
    -Uri "http://127.0.0.1:8000/api/eval/token" `
    -ContentType "application/json" `
    -Body $body

$token = $response.token
```

Use the returned token in protected API requests:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/profile" `
    -Headers @{ Authorization = "Bearer $token" }
```

Keep your token private. Never commit or share it publicly.

## Running Tests

```bash
python -m pytest -q
```

The current development test suite has passed 22 tests.

## Running Evaluation

Run the first five intents:

```bash
python eval/run_eval.py --limit 5
```

Run all 40 intents:

```bash
python eval/run_eval.py
```

Run selected intents:

```bash
python eval/run_eval.py --ids 15 29
```

Add a delay between requests:

```bash
python eval/run_eval.py --pause 30
```

Results are saved in `eval/results.json`.

### Evaluation
- Includes a 40-intent evaluation dataset.
- Tests dietary restrictions, allergens, ordering, clarification and prompt-injection scenarios.
- Records tool calls, latency, token usage, estimated cost and constraint violations.

## Evaluation Results

The evaluation suite was run against all 40 test intents on December 25, 2026.

| Metric | Result |
|---|---:|
| Intents attempted | 40 |
| Intents completed | 40 |
| Passed | 39 |
| Failed | 1 |
| Success rate | 97.5% |
| Constraint violations | 0 |
| Average tool calls | 3.7 |
| Average latency | 23.25 seconds |
| Estimated cost | $0.1001 |

Intent 33 (`egg fried rice please`) failed because the agent returned its fallback response after exhausting its tool attempts. The evaluator correctly counted this as a failure.

Results reflect one evaluation run; performance may vary across runs.


## Deployment

The application is deployed on Render.

**Live application:** https://twiggy-genie-uyp4.onrender.com

**MCP endpoint:** https://twiggy-genie-uyp4.onrender.com/mcp

### Render configuration

Create a Render Web Service connected to the GitHub repository.

| Setting | Value |
|---|---|
| Runtime | Python |
| Build command | `pip install -r requirements.txt` |
| Start command | `python -m uvicorn twiggy.api:app --host 0.0.0.0 --port $PORT` |

Configure these environment variables in the Render dashboard:

- `DATABASE_URL` — PostgreSQL connection string.
- `GEMINI_API_KEY` — Google Gemini API key.
- `GEMINI_MODEL` — `gemini-3.5-flash-lite`.

After deployment, verify the application and MCP endpoint.

## Future Improvements
- Persistent conversational memory.
- Streaming AI responses.
- Improved retry and error handling.
- Concurrent request testing and database optimization.

## License

Developed as an AI engineering competition project.