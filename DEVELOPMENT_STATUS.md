# Development status

## Completed
- Diet and allergen rules (twiggy/safety.py)
- Confirmation IDs: user-bound, cart-bound, expiring, single-use (twiggy/confirmation.py)
- Commerce API: search, menu, cart, preview, order, tracking, cancellation (written, needs a run)
- Cancel rule: only while PLACED or ACCEPTED
- MCP server with 8 tools at /mcp (written, needs a run)
- Dataset loading, opening hours, ETA and safe dish search (twiggy/catalog.py)

## Pending
- Run and verify models, import and auth (written, not yet run)
- Agent, frontend, evaluation, deployment

## Known limits
- ETA assumes 20 km/h, road factor 1.3 and the city centre as the user location
- Concurrent requests not yet tested against PostgreSQL

## Tests
Run: python -m unittest -v

## Deployment
Not started
