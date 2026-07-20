# BidOps AI — Architecture Overview

## Purpose

BidOps turns procurement documents into a clear bid decision. The
architecture keeps document processing, AI reasoning, and final
recommendation policy separate so the result stays explainable and
maintainable — that separation is the one idea carried forward, unchanged,
from Codex's original scaffold all the way through to this system.

## Where this started

Codex's original build was a straight line:

```text
PDF upload → parse → requirements → compliance → risks → summary
                                                       │
                                                       ▼
                                        deterministic BID / CONDITIONAL_BID / NO_BID
```

One agent, one pass, SQLite, three tables (`Tender`, `Document`, `Analysis`).
It worked, end to end, and proved the central bet: **AI produces the
evidence, a separate deterministic policy produces the decision.** That
scaffold is preserved as-is in the original repository this was extended
from.

## Where it is now

The same bet, extended into a system that can actually hold a real
company's evidence over time, not just one tender in isolation:

```
┌───────────────────────────────────────────────────────────────┐
│ React + TypeScript + Vite frontend                            │
│ Auth · Dashboard · Documents · Capabilities · Tender Workspace│
│ · Decision Engine result · Reports                            │
└───────────────────────────┬───────────────────────────────────┘
                            │ REST /api/v1 (bearer JWT)
┌───────────────────────────▼────────────────────────────────────┐
│ FastAPI                                                        │
│ API routes · company-scoped auth · role checks · error handling│
└───────┬──────────────────────────────────┬─────────────────────┘
        │                                  │
┌───────▼─────────────────┐      ┌─────────▼────────────────────────┐
│ PostgreSQL              │      │ Mission Orchestrator             │
│ + Alembic migrations    │      │ created→running→awaiting_approval│
│ Company/User/Document   │      │ →completed→archived              │
│ Capability entities     │      └───────┬──────────────────────────┘
│ Tender/Requirement      │              │
│ Mission/ComplianceMatrix│    ┌─────────▼─────────────────────┐
│ Recommendation/AuditLog │    │ Three Agents                  │
└─────────────────────────┘    │ 1. Capability Builder         │
                               │ 2. Tender Analyzer            │
                               │ 3. Decision Intelligence      │
                               └─────────┬─────────────────────┘
                                         │
                               ┌─────────▼──────────────────────┐
                               │ OpenAI GPT-5.6 (llm_client.py) │
                               │ provider-agnostic exceptions,  │
                               │ bounded retry/backoff          │
                               └────────────────────────────────┘
```

What changed, one bet at a time:

**One agent → three agents + an orchestrator.** Codex's linear pipeline
became a Capability Builder Agent (extracts company evidence), a Tender
Analyzer (extracts tender requirements), and a Decision Intelligence Agent
(matches the two), each independently testable and independently
permissioned, coordinated by a Mission Orchestrator that decides what needs
to (re)run from authoritative status — never by checking whether output
rows already exist.

**Tender-only → a real Capability Graph.** The original scaffold analyzed
a tender in isolation. This system first builds a structured, typed graph
of the company's own evidence — certifications, employees, projects — each
with a freshness state (`current` / `stale` / `expired`) computed fresh on
every request. A tender is only ever evaluated against that graph, so the
same capability data can be checked against any number of tenders, and an
expired certificate immediately downgrades every future match, not just the
one being viewed when it expired.

**Three tables → an audit-complete schema.** `Tender` / `Document` /
`Analysis` became Company, User (role-scoped), Document, five capability
entity types, Tender, Requirement, Mission, ComplianceMatrix,
Recommendation, and AuditLog. The AI's original Recommendation is never
edited, even when a human later overrides it in `AuditLog` — the decision
trail has to survive a real override, not just a happy path.

**One-shot decision → weighted, capped confidence.** The same
decision-first philosophy — `go` / `conditional_go` / `review` / `no_go`,
Codex's `BID`/`CONDITIONAL_BID`/`NO_BID` under a different name — but now
built from four separate confidence signals (document, entity, matching,
recommendation), combined so the overall score is bounded by the weakest
one rather than averaged away. A recommendation with several
`review_required` rows should read as less certain than one with none, and
now it measurably does.

## The Five-Stage Decision Engine (what actually runs on a tender)

1. **Document Intake & Parsing** — native PDF text extraction (`pypdf`),
   OCR fallback (`pdf2image` + `pytesseract`) for scanned documents.
2. **Capability Builder Agent** — extracts typed capability records with
   confidence from measurable signals, never an LLM self-report. A record
   missing a required field is rejected, not persisted incomplete.
3. **Tender Analysis Agent** — chunk-and-merge extraction of every tender
   requirement, each with page-level provenance and a mandatory/optional
   flag.
4. **Decision Intelligence Agent** — matches every requirement against the
   capability graph. Deliberately distinguishes "a team member has this
   skill" from "the delivered solution has this property" — the former
   alone is `conditional`, never `met`.
5. **Recommendation Synthesis** — weighted, capped confidence propagation
   and a deterministic executive summary. The only LLM call in this stage
   is the per-requirement match itself; the Go/No-Go logic and confidence
   math are plain, auditable code.

## Provider Layer

`app/agents/llm_client.py` defines one `LLMClient` interface with a single
`complete(system_prompt, user_prompt)` method. `OpenAIClient` is the only
real implementation, with bounded exponential-backoff retries and a
provider-agnostic exception surface (`llm_exceptions.py`). `MockLLMClient`
exists purely for offline testing. Earlier prototyping used Qwen and
Gemini/Vertex — see `99_DECISIONS_LOG.md` for that history; none of that
code remains here.

## Why the extension, not a rewrite

Nothing about Codex's original decision — evidence and policy, kept
separate — needed to change. What needed to grow was everything around it:
a company's capability evidence doesn't live in one tender's PDF, it has to
persist, age, and get reused across many tenders; a real decision needs an
audit trail that survives a human overriding it; and a single confidence
number can't be explained or trusted the way four weighted, bounded ones
can. See `99_DECISIONS_LOG.md` entries D-101 through D-113 (and the
`B-xxx` bug entries) for the full reasoning trail behind each of those
calls, including the real bugs found via live testing rather than assumed
correct.
