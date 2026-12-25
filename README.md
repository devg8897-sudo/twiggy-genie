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

### Evaluation
- Includes a 40-intent evaluation dataset.
- Tests dietary restrictions, allergens, ordering, clarification and prompt-injection scenarios.
- Records tool calls, latency, token usage, estimated cost and constraint violations.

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
GEMINI_MODEL=your_available_gemini_model
```

Never commit your `.env` file or expose API keys publicly.

### 5. Start the application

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

The `/api/eval/token` endpoint is provided for evaluation.

## Running Tests

```bash
python -m pytest -q
```

The current development test suite has passed 20 tests.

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

### Evaluation status

The latest full 40-intent evaluation reported:
- **Success rate: 95% (38 successful intents out of 40).**
- **Detected constraint violations: 0.**
- Both initially failed intents passed on individual retry (2/2).
- Average tool calls: 3.95.
- Average latency: 22.42 seconds.
- Estimated API cost: $0.212.

The initial evaluation encountered two 502 Bad Gateway failures (intents 1 and 19). Both intents passed when rerun individually. The cause of the original failures has not been established.

A separate multi-turn evaluation also passed all 3 steps:
- Add one vegetarian dish under ₹300.
- Increase its quantity to two.
- Remove the dish from the cart.

Evaluation results may vary depending on restaurant availability and external AI service reliability. The two failed requests should not be interpreted as successful intents.

## Deployment

Platform: Render

Application: https://twiggy-genie-uyp4.onrender.com

MCP endpoint: https://twiggy-genie-uyp4.onrender.com/mcp

## Future Improvements
- Persistent conversational memory.
- Live cart updates and improved cart interface.
- Dedicated order tracking screen.
- Richer restaurant and menu presentation.
- Streaming AI responses.
- Improved retry and error handling.
- Concurrent request testing and database optimization.

## License

Developed as an AI engineering competition project.