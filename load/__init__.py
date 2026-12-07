"""The pre-launch load test (T4.14): seed headroom-shaped data, drive the screens, score PERF-01..07.

    uv run python -m load.seed --full 2 --light 48     # into DATABASE_URL, never production
    uv run python -m load.run --base-url http://localhost:8080 --duration 300

Procedure, profile and recorded results: docs/LOAD_TEST.md (ADR-0097).
"""
