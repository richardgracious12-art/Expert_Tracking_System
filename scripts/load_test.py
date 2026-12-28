"""Concurrent HTTP probe for local/staging APIs; not a production stress tool."""
from __future__ import annotations

import argparse
import asyncio
import os
import statistics
import time
from collections import Counter

import httpx


def percentile(values: list[float], percent: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = max(0, min(len(ordered) - 1, int((percent / 100) * len(ordered) + 0.999) - 1))
    return ordered[index]


async def run_probe(args) -> int:
    semaphore = asyncio.Semaphore(args.concurrency)
    samples: list[float] = []
    statuses: Counter[str] = Counter()
    failures = 0
    headers = {"Authorization": f"Bearer {args.bearer_token}"} if args.bearer_token else {}
    timeout = httpx.Timeout(args.timeout)
    async with httpx.AsyncClient(timeout=timeout, headers=headers) as client:
        async def one():
            nonlocal failures
            async with semaphore:
                started = time.perf_counter()
                try:
                    response = await client.request(args.method, args.url)
                    samples.append((time.perf_counter() - started) * 1000)
                    statuses[str(response.status_code)] += 1
                    if response.status_code >= 400:
                        failures += 1
                except httpx.HTTPError:
                    failures += 1
                    statuses["network_error"] += 1
        await asyncio.gather(*(one() for _ in range(args.requests)))
    if not samples:
        print(f"No HTTP responses received; failures={failures}")
        return 1
    print(f"url={args.url} method={args.method} requests={args.requests} concurrency={args.concurrency}")
    print(f"responses={len(samples)} failures={failures} status_counts={dict(statuses)}")
    print(f"mean_ms={statistics.mean(samples):.2f} median_ms={statistics.median(samples):.2f} "
          f"p90_ms={percentile(samples, 90):.2f} p95_ms={percentile(samples, 95):.2f} "
          f"p99_ms={percentile(samples, 99):.2f} max_ms={max(samples):.2f}")
    return 1 if failures else 0


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000/health")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--method", choices=("GET", "HEAD"), default="GET")
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--bearer-token", default=os.getenv("LOAD_TEST_BEARER_TOKEN", ""))
    args = parser.parse_args()
    if args.requests < 1 or args.concurrency < 1 or args.timeout <= 0:
        parser.error("requests, concurrency and timeout must be positive")
    return await run_probe(args)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
