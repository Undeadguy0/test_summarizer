"""
Rate-limit по IP: скользящее окно в памяти процесса.

Ограничение намеренно простое: этого хватает, чтобы закрыть публичный
деплой от «залить демо и выжечь лимит токенов». В serverless несколько
инстансов ведут независимые счётчики — это известное ограничение,
описанное в README.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from starlette.requests import Request

_buckets: dict[str, list[float]] = {}
_last_sweep = 0.0

# Потолок числа отслеживаемых IP: защита от роста памяти при спуфинге.
_MAX_BUCKETS = 5_000


@dataclass
class RateLimitResult:
    allowed: bool
    remaining: int
    retry_after_seconds: int


def _now_ms() -> float:
    return time.monotonic() * 1000


def _sweep(now: float, window_ms: float) -> None:
    global _last_sweep
    # Чистим не чаще раза в минуту.
    if now - _last_sweep < 60_000:
        return
    _last_sweep = now
    for key in list(_buckets):
        fresh = [t for t in _buckets[key] if now - t < window_ms]
        if fresh:
            _buckets[key] = fresh
        else:
            del _buckets[key]


def check_rate_limit(key: str, limit: int, window_ms: float) -> RateLimitResult:
    now = _now_ms()
    _sweep(now, window_ms)

    bucket = _buckets.get(key)
    if bucket is None:
        if len(_buckets) >= _MAX_BUCKETS:
            oldest = next(iter(_buckets), None)
            if oldest is not None:
                del _buckets[oldest]
        bucket = []

    fresh = [t for t in bucket if now - t < window_ms]

    if len(fresh) >= limit:
        retry_after_ms = max(0.0, fresh[0] + window_ms - now)
        _buckets[key] = fresh
        return RateLimitResult(False, 0, max(1, int(-(-retry_after_ms // 1000))))

    fresh.append(now)
    _buckets[key] = fresh
    return RateLimitResult(True, limit - len(fresh), 0)


def client_ip(request: Request) -> str:
    """
    Клиентский IP для rate-limit.

    На Vercel реальный адрес клиента лежит в x-real-ip, а в x-forwarded-for
    он стоит первым (Vercel перезаписывает этот заголовок и не пропускает
    подделанное клиентом значение). Если x-real-ip нет, берём первый адрес
    из x-forwarded-for, иначе адрес соединения.
    """
    real_ip = (request.headers.get("x-real-ip") or "").strip()
    if real_ip:
        return real_ip

    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
        if hops:
            return hops[0]

    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def reset_rate_limit() -> None:
    """Только для тестов: сбросить состояние."""
    global _last_sweep
    _buckets.clear()
    _last_sweep = 0.0
