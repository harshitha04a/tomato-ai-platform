# Tomato AI Platform Architecture

## System overview

```mermaid
flowchart LR
    Clients[Product clients] -->|Bearer team key| API[FastAPI gateway and control plane]
    UI[React and Vite admin UI] -->|HTTPS| API
    Agent[Refund-resolution agent] -->|OpenAI chat completions| API
    Agent --> Orders[(Mock orders)]

    API --> Auth[Authentication, guardrails, budgets and routing]
    Auth -->|Rate limits and reservations| Redis[(Redis)]
    Auth -->|Semantic lookup| Cache[Embedding cache]
    Cache -->|pgvector| Postgres[(PostgreSQL)]
    Auth -->|Chat completions, SSE and tools| Providers[Groq and Gemini]
    Providers --> Auth
    Auth -->|Best-effort trace enqueue| Redis
    Redis --> TraceWorker[Trace worker]
    TraceWorker -->|Persist spans| Postgres

    UI -->|Create and poll evaluation jobs| API
    API -->|Evaluation queue| Redis
    Redis --> EvalWorker[Evaluation worker]
    EvalWorker -->|Prompt/model calls| Providers
    EvalWorker -->|Runs and results| Postgres
```

## Components and request flow

### Gateway and control plane

The FastAPI service hosts the OpenAI-compatible `POST /v1/chat/completions`
route and the team, key, routing, prompt, evaluation, trace, admin, and agent
APIs. A gateway request is authenticated against a team API-key hash, checked
against the team's blocked-topic policy, and PII-redacted before provider
inference. The gateway applies per-key request limits and team token/INR budget
reservations, then selects providers according to the team's routing policy.

Non-streaming requests may use the semantic cache when they have no tools.
Streaming requests are returned as SSE. Provider calls use retries, exponential
backoff, and a circuit breaker; failed candidates can fall through to the next
candidate. An explicit `provider/model` selection intentionally targets that
provider only; `auto` and policy names allow candidate routing and fallback.
Provider-reported usage is used for accounting when available.

The refund agent is an API route in the backend, not a separate LLM client. It
uses the mock-orders repository for its allow-listed tools and sends every
inference request through `/v1/chat/completions`. Its tools are `get_order`,
`calculate_refund`, and `issue_refund`; issuing a simulated refund requires
explicit customer confirmation.

### Async traces and evaluations

After a gateway request, the API best-effort enqueues trace metadata in Redis.
The enqueue is awaited, but failure is logged and does not turn a successful
model response into an error. Database persistence is handled by the trace
worker. Traces record provider/model, token counts, cost, latency, cache/fallback
status, and team/key identifiers; prompts and completions are not stored in
trace metadata.

Evaluation endpoints persist a job and its run records, enqueue the job in
Redis, and return a job ID. The evaluation worker calls the selected providers
for each dataset example and saves accuracy, latency, cost, and sample results.
Runs compare explicit models so an evaluation does not silently substitute a
different provider. Calls are processed sequentially per run, so a slow or
rate-limited provider can keep a run in `running` while retries are in progress.

In Docker Compose, trace and evaluation workers are separate containers. In
the current Render blueprint, both workers are enabled as background tasks in
the API service process; they are not separately scaled Render services. The
React/Vite frontend is deployed on Vercel, the API on Render, PostgreSQL with
pgvector on Neon, and Redis on Upstash. Groq and Gemini are the configured
hosted providers.

## Data model

PostgreSQL is the source of truth for platform records:

- `teams` owns routing strategy, budget limits, blocked topics, and A/B policy.
- `api_keys` stores a key prefix and hash, team ownership, RPM limit, and
  lifecycle state; raw keys are returned only when created.
- `usage_records` stores provider-reported token usage, model, cost, latency,
  team, key, and request identifiers.
- `prompt_templates` and `prompt_versions` store team-owned prompt variables,
  text, model configuration, versions, and promotion state.
- `evaluation_datasets`, `evaluation_jobs`, and `evaluation_runs` store
  examples, queued work, status, comparison metrics, and per-example results.
- `semantic_cache` stores team/model-scoped query embeddings and cached
  responses with expiry timestamps.
- `traces` stores request roots and provider spans, including latency,
  gateway overhead, usage, cost, cache hits, fallback state, and errors.

Redis holds rate-limit counters and budget reservations, evaluation and trace
queues, and semantic-cache hit/miss counters. PostgreSQL's pgvector extension
stores 384-dimensional embeddings generated with
`sentence-transformers/all-MiniLM-L6-v2`.

## Reliability, cache safety, and trade-offs

- **Routing and circuit breaker:** provider candidates are ordered by the
  team's `cheapest`, `fastest`, or `best-quality` policy. The default breaker
  opens after three recorded failures and permits a half-open probe after
  30 seconds; provider calls default to two retries with exponential backoff.
  Breaker state is in-process, so it is not shared across multiple API
  instances.
- **Provider availability:** retries and fallback mitigate transient errors,
  but cannot remove external provider quotas or outages. Selecting a specific
  provider disables cross-provider fallback. Current hosted provider requests
  have a 60-second timeout per attempt, so repeated timeouts can make a
  multi-example evaluation take several minutes.
- **Cache isolation:** cache lookups require matching team and model, an
  unexpired entry, and cosine similarity at or above the configured threshold
  (default `0.92`). Entries expire after the configured TTL (default one hour),
  and requests with tools are not cached. Similarity caching is approximate;
  callers should avoid caching prompts whose answers depend on changing
  external state.
- **Privacy:** PII is redacted before provider calls and tool-call arguments
  are sanitized. Trace persistence stores operational metadata, not request
  prompts or completion text.
- **Hot path and scaling:** PostgreSQL writes for traces are off the request
  path, but the API awaits a best-effort Redis enqueue. Embedding inference runs
  on CPU in the API process. The free-tier deployment uses a single API
  instance and co-located background tasks; at higher traffic, move workers to
  dedicated services, share breaker state, and scale Redis/PostgreSQL and
  embedding capacity.
- **Evaluation quality and load testing:** prompt accuracy currently uses
  token-overlap F1, not a semantic judge. The repository includes a 50-stream
  load-test script, but the gateway-overhead p95 target has not been measured
  for the live deployment; no under-50-ms result is claimed.

## Operational contracts

- Gateway: `POST /v1/chat/completions`, OpenAI-compatible JSON/SSE and tools;
  team key in `Authorization: Bearer <key>`.
- Chaos testing: `X-Tomato-Chaos: fail-provider=<name>` simulates a failed
  candidate for the request.
- Evaluation hooks: `POST /api/eval/team` and `GET /api/eval/providers` are
  enabled on the deployment with `EVAL_HOOKS_ENABLED=true`.
- Health: `/health` checks PostgreSQL and Redis readiness.
