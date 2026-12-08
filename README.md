# llm-gateway

# LLM Gateway

A gateway that sits between applications and LLM providers. Every request passes through authentication, rate limiting, caching, PII masking, and provider routing with failover. Every call is logged with tokens, cost, and latency.

## Features

- **Routing and failover**: model aliases (`fast`, `mock`) map to provider models. Retries use exponential backoff with jitter, and a circuit breaker per provider falls back to the next one.
- **Quota-aware fallback**: a daily-quota 429 skips retries and moves to the next provider immediately.
- **Auth**: per-tenant API keys, stored as hashes. A short in-memory cache plus a stale-key fallback keeps recently validated keys working during a database outage.
- **Rate limiting**: token bucket per tenant in Redis (atomic Lua script). It fails open if Redis is down.
- **Response cache**: per-tenant exact-match cache in Redis, with savings tracked.
- **PII guardrails**: emails, phone numbers, cards, PAN, and API keys are masked (or blocked) before anything is cached or sent to a provider.
- **Usage tracking**: tokens, cost, latency, and errors per request, written in batches. `GET /usage` returns totals per tenant.
- **Eval gate**: a CLI and GitHub Action that fail a pull request when prompt quality drops below a saved baseline.
- **LLM judge**: a model grades answers against references. Its agreement with hand-labeled examples is measured.

## Architecture

```
client -> auth -> rate limit (Redis) -> PII masking -> cache (Redis)
       -> router -> provider (Gemini / mock) -> response
                       |
                       +-> batched log writer -> Postgres
```

TODO: replace with a real diagram image.

## Run it locally

Requirements: Python 3.11+, [uv](https://docs.astral.sh/uv/), Docker.

```bash
docker compose up -d          # Postgres (host port 5433) and Redis
uv sync
cp .env.example .env          # TODO: add an .env.example without real keys
uv run python -m app.create_key MyTenant    # prints a gateway key (shown once)
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Send a request (use the `mock` alias to avoid spending real quota):

```bash
curl -X POST http://127.0.0.1:8000/v1/chat \
  -H "Authorization: Bearer gw_YOUR_KEY" \
  -H "content-type: application/json" \
  -d '{"model":"mock","messages":[{"role":"user","content":"hello"}]}'
```

Run the tests: `uv run pytest -v`

## Results

All numbers were measured on one Windows machine with Locust, the mock provider, and Docker for Postgres and Redis. Treat them as relative, not as production capacity.

**Throughput (50 users, 30 s)**

| Setup | req/s | Median | p99 | Failures |
|---|---|---|---|---|
| Per-request log insert | 77 to 96 | 410 to 500 ms | 930 to 1,600 ms | 0% |
| Batched log writer | 356 | 84 ms | 230 ms | 0% |

Two changes landed together (batching and removing an unfinished semantic-cache lookup), so the gain can't be attributed to either one alone.

**Outage tests (20 users)**

| Test | Requests | Failures | Notes |
|---|---|---|---|
| Postgres down 61 s, before fixes | 12,873 | 32 | slowest request 49.6 s |
| Postgres down 61 s, after fixes | 18,007 | 0 | slowest request 3.1 s |
| Redis down 41 s, no breaker | 10,917 | 0 | about 122 req/s |
| Redis down 41 s, with breaker | 17,078 | 0 | about 190 req/s |

**LLM judge**: 85% agreement with my labels on 20 examples, with 0 false passes. The sample is small, so treat this as provisional.

Raw files are in `results/keep/`. Scripts: `locustfile.py`, `scripts/chaos.py`.

## Known limitations

See [DECISIONS.md](DECISIONS.md). The main ones:
- Log rows queued during a database outage are lost.
- A revoked key can keep working for up to 5 minutes while the database is down.
- Rate limiting is not enforced while Redis is down.
- The schema is created with `create_all`, with no migrations yet.
- Not deployed yet.


## Authentication Cache Performance

| Run               | Requests | Median | p95      | p99      | Failures |
|-------------------|----------|--------|----------|----------|----------|
| Before auth cache | 4,488    | 550 ms | 950 ms   | 2,500 ms | 0%       |
| With auth cache   | 4,741    | 460 ms | 1,400 ms | 2,200 ms | 0%       |

### Observations
- Median latency improved by 16.36%.
- p99 latency improved by 12%.
- p95 latency increased by 47.37%.
- No request failures observed.




# Results

| File | Run | Command |
|---|---|---|
| keep/redis_chaos_stats.csv | Redis outage with circuit breaker, 20 users, 41 s outage | `python scripts/chaos.py redis 20 60 90` |