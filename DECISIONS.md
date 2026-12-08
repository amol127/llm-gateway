Log rows during the outage are lost. Check the count: select count(*) from request_logs; against 18,007. The gap is what was dropped. If this table ever drives billing, those rows need a safer path.
A revoked key keeps working for up to 5 minutes during a database outage, and for 30 seconds normally.
New tenants can’t authenticate while the database is down (a clean 503).
Rate limiting fails open when Redis is down. Your Redis breaker was never re-tested after adding it, so run one Redis chaos test with the new code: uv run python scripts/chaos.py redis 20 60 90.



## Redis outage behavior
- Redis calls go through a circuit breaker (3 failures, 5 s cooldown) and fail open.
- Measured: 17,078 requests, 0 failures, about 190 req/s through a 41 s outage. Without the breaker, throughput fell to about 38 req/s.
- Tradeoff: while Redis is down, rate limits are not enforced and the response cache is skipped. For paid quotas you would fail closed instead.