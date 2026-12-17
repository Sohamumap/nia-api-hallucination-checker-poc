# API hallucination checker for agent-written code

**An independent proof of concept for Nia (Nozomio), built by Soham Umap ([Narrator Systems](https://narrator.systems)).**

> I am not affiliated with Nia (Nozomio). I read your public site and launch post, worked out a problem I think you are likely to face as you grow, and built a small working answer to it. Everything here runs on made-up sample data. Nothing comes from your systems.

## What I understand you do

Nia gives coding agents better context from documentation and codebases.

## The problem I think you face

Better context reduces hallucinated APIs but doesn't remove them, and the worst ones are version-specific: a method that was removed in 2.0, a function renamed in 2.3, a keyword argument that was camelCase in a blog post and snake_case in the library. The agent's code looks right and fails at runtime. An index of the real API is exactly what you need to catch this before the code runs, and to point the agent at the right page of docs.

## What this proof of concept does

- Parses the agent's snippet with Python's ast module and resolves imports, aliases and instances.
- Checks every call and import against an API index for the version the project pins.
- Reports unknown names and keyword arguments with close suggestions, plus removed, renamed and not-yet-added APIs.
- Cites the docs page for each finding, so the agent can fetch it instead of guessing.

## How it works

```mermaid
flowchart TD
    C[Agent-written snippet] --> A[Parse with ast]
    A --> R[Resolve imports, aliases, instances]
    R --> K[Each call / import -> full symbol]
    I[(API index for pinned version)] --> Q{Symbol in index?}
    K --> Q
    Q -->|no| U[unknown_name + suggestion]
    Q -->|yes| V{Valid in this version?}
    V -->|removed / renamed / not yet added| VR[Version finding + replacement]
    V -->|yes| W{Keyword args valid?}
    W -->|no| KW[unknown_kwarg + hint]
    U --> D[Attach docs page]
    VR --> D
    KW --> D
    D --> F[Findings back to the agent]
```

## Architecture

```mermaid
flowchart LR
    DOCS[Docs + source] --> IDX[Indexer]
    IDX --> API[(API index per version)]
    AGENT[Coding agent] --> CHK[checker.check]
    LOCK[(Lockfile version)] --> CHK
    API --> CHK
    CHK --> AGENT
```

## Run it

Needs Python 3.10 or newer. No other packages are needed except `pytest` for the tests.

```bash
python3 demo.py          # runs the end-to-end demo on the sample data
python3 -m pytest -q     # runs the tests (4 passed)
```

## Demo output

```text
--- against paylib 1.8.0: 5 problem(s)
  line 4: unknown_kwarg  paylib.Client(retries=) -> use max_retries  [docs/client.md]
  line 5: unknown_kwarg  paylib.Client.charges.create(cust=) -> use customer  [docs/charges.md#create]
  line 5: unknown_kwarg  paylib.Client.charges.create(idempotencyKey=) -> use idempotency_key  [docs/charges.md#create]
  line 7: unknown_name   paylib.Client.refunds.create_partial -> use paylib.Client.refunds.create  [docs/refunds.md#create]
  line 8: not_yet_added  paylib.Client.payment_intents.confirm (since 2.0.0)  [docs/intents.md#confirm]
--- against paylib 2.3.0: 6 problem(s)
  line 2: renamed        paylib.webhooks.verify (since 2.3.0) -> use paylib.webhooks.construct_event  [docs/webhooks.md]
  line 4: unknown_kwarg  paylib.Client(retries=) -> use max_retries  [docs/client.md]
  line 5: unknown_kwarg  paylib.Client.charges.create(cust=) -> use customer  [docs/charges.md#create]
  line 5: unknown_kwarg  paylib.Client.charges.create(idempotencyKey=) -> use idempotency_key  [docs/charges.md#create]
  line 6: removed        paylib.Client.charges.capture_all (since 2.0.0) -> use paylib.Client.charges.capture  [docs/charges.md#capture]
  line 7: unknown_name   paylib.Client.refunds.create_partial -> use paylib.Client.refunds.create  [docs/refunds.md#create]
```

## What's in the repo

| File | What it does |
|---|---|
| `checker.py` | AST walk, alias and instance resolution, version and argument checks |
| `data/api_index.json` | A made-up payments library index across three versions |
| `data/agent_snippet.py` | A snippet with typical agent mistakes |
| `demo.py` | Checks the snippet against two versions |
| `tests/` | Hints, unknown names, version rules and clean code |

## What I inferred, and the limits

I inferred this from Nia's public description of giving coding agents context from docs and codebases. I don't know your index format; paylib is a made-up library, and a real version would handle more Python (chained calls, type inference, *args) and other languages.

This is a starting point, sized to show the approach in an afternoon's read, not a finished product. In a real engagement I would build it against your actual stack, data and edge cases.

## Work with me

I'm Soham Umap, founder of [Narrator Systems](https://narrator.systems). I build practical AI agents and automation, and I'd be glad to take this further with your team, whether that means hardening this idea, building something adjacent, or a written review of where your product could improve.

- Website: [narrator.systems](https://narrator.systems)
- GitHub: [@Sohamumap](https://github.com/Sohamumap)
