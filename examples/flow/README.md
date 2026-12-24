# Flow example

A **Flow** is the deterministic, event-driven outer skeleton for production
crewAI apps. It pairs Pydantic-typed state with `@start` / `@listen` /
`@router` decorators so you can express branching, retries, and HITL gates
that a single Crew can't.

`article_flow.py` shows:

- `Flow[ArticleState]` — typed state via a Pydantic `BaseModel`.
- `@start()` — the entry method; runs the existing `CrewaiTemplate` crew
  inside the flow step.
- `@router(start_method)` — branches to one of N labels based on state.
- `@listen("label")` — fires when an upstream method emits the matching label.
  Give the method a different name from its label, or crewAI rejects the flow.
- `@persist(SQLiteFlowPersistence(...))` — saves the state after each method.

**Why this matters:** the official guidance is "start with a Flow, use a Crew
within a Flow step when a specific complex task requires autonomous agents."
This file demonstrates exactly that shape.

## Run

```bash
docker compose run --rm crew python examples/flow/article_flow.py
```

## Inspect the saved state

Each run saves its state to `db/flow_states.db`, one snapshot per finished
method. The file is on the mounted project folder, so it outlives the `--rm`
container, and git ignores it. The run ends by printing its flow id in a
ready-made command. List that run's snapshots, oldest first:

```bash
docker compose run --rm crew crewai flow states <flow-id> --db db/flow_states.db
```

Then print the full state in one of them, using a record id from the list:

```bash
docker compose run --rm crew crewai flow state <flow-id> <record-id> --db db/flow_states.db
```

If a run took the wrong branch, open the `run_research` snapshot: it holds the
exact text that `gate` measured. Without `--db`, both commands look in crewAI's
default location, which this example doesn't use.

## Plot

Render the flow as an interactive HTML graph:

```bash
docker compose run --rm crew crewai flow plot
```

## Going further

- **Parallel branches**: `@listen(and_(a, b))` joins; `@listen(or_(a, b))` first-wins.
- **HITL inside flows**: `@human_feedback(message=…, emit=["approved", "rejected"])`.
- **Streaming**: `flow.kickoff_async()` returns an awaitable streaming object.
- **Checkpoints**: separate from the saved states above — see `crewai checkpoint --help`.

Docs: <https://docs.crewai.com/concepts/flows>
