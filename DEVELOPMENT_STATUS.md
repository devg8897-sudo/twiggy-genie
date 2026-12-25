# Development Status — Twiggy Genie

## Completed

- FastAPI backend and database integration.
- User signup, login, and profile management.
- Restaurant and dish discovery.
- Dietary restriction and allergen safety checks.
- Cart management and order preview.
- User-bound, cart-bound, expiring, single-use confirmation IDs.
- Additional confirmation for high-value orders.
- Order placement, tracking, and cancellation.
- MCP Streamable HTTP server with eight tools.
- Gemini-powered conversational food ordering agent.
- Web-based chat interface.
- Evaluation script with 40 test intents.
- README and architecture documentation.
- Application deployed on Render.

## Testing

- Pytest suite: **20 tests passed**.
- Latest full 40-intent evaluation: **95% success rate (38/40)**.
- Detected constraint violations: **0**.
- Average tool calls: 3.95.
- Average latency: 22.42 seconds.
- Estimated evaluation cost: $0.212.
- Two requests initially encountered `502 Bad Gateway` errors (intents 1 and 19); both passed on individual retry. The original cause remains undetermined.
- The automatic evaluator may mark some fallback responses as passed; reported success should be interpreted alongside manual response inspection.
- Multi-turn evaluation: **3/3 steps passed** (add item, increase quantity, remove item).

## Known Limitations

- Conversational memory is currently stored in application memory and may be lost after a server restart.
- ETA calculations use simplified distance and speed assumptions.
- Restaurant availability depends on opening hours and dataset contents.
- Gemini availability and rate limits can affect response reliability.
- Concurrent PostgreSQL requests have not been fully stress-tested.

## Remaining Improvements

- Live cart panel and quantity controls.
- Restaurant cards and richer menu presentation.
- Dedicated order tracking screen.
- Improved profile editing interface.
- Streaming AI responses.
- More robust retry and error handling.
- Final deployment verification and documentation review.

## Deployment

Platform: Render

Application: https://twiggy-genie-uyp4.onrender.com

MCP endpoint: https://twiggy-genie-uyp4.onrender.com/mcp