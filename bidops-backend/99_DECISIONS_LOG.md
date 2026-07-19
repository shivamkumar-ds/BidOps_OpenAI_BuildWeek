# BidOps AI — Engineering Decisions Log

---

## D-101 — Tender chosen as hackathon build; long-term wedge left open
**What:** Built the MVP around tender/bid decision intelligence rather than vendor-qualification/compliance management.
**Why:** Tender demos better, fits the hackathon track directly, and testing vendor-qualification would require building a second product with zero design partners in that space.
**Alternatives considered:** Vendor/certification-qualification management as the founding wedge.
**Why rejected (for now, not permanently):** No way to observe real usage of a product that doesn't exist — decided to build tender, and treat the wedge question as open, resolved later by real customer evidence.

## D-102 — Capability Graph over generic document memory / RAG
**What:** Company capability represented as a structured, typed, freshness-aware graph rather than a vector store over raw documents.
**Why:** RAG-style retrieval doesn't track expiry, staleness, or provenance.
**Alternatives considered:** Standard RAG over uploaded company documents.
**Why rejected:** Would not support freshness-awareness, evidence citation, or auditability.

## D-103 — Multi-agent architecture (3 core agents + orchestrator), not one large LLM
**What:** Capability Builder, Tender Analysis, Decision Intelligence as separate agents, coordinated by a Mission Orchestrator.
**Why:** Different tool access, different trust boundaries, independent testability.
**Alternatives considered:** Single monolithic prompt; a larger 7-agent ecosystem (including Discovery, Costing, Submission).
**Why rejected:** Monolithic prompt fails on permissioning/auditability; larger ecosystem cut to three for MVP feasibility.

## D-104 — "Autopilot" kept as the product name
**What:** Considered replacing "Autopilot" with "Event-driven Enterprise Decision Intelligence."
**Why kept:** The aviation-autopilot analogy holds structurally — bounded, event-driven autonomy with defined human handoff points.
**Resolution:** "Autopilot" stays as the name; "event-driven decision intelligence" is the precise technical explainer when asked how it works.

## D-105 — Compliance Saves as the single North Star KPI
**What:** Defined as a compliance-matrix row initially Not Met or Review Required, later resolved before the mission deadline.
**Why:** Frequent, leading, and auditable in dollar terms — unlike time-saved (commoditizable) or win rate (causally diffuse).
**Alternatives considered:** Time-saved, win-rate improvement, fabricated win-probability scores.
**Why rejected:** Time-saved doesn't differentiate from a summarizer; win rate is too noisy; win-probability would be fabricated precision.

## D-106 — Capability Snapshot, confidence propagation, and high-risk verification added to schema
**What:** Added immutable per-mission Capability Snapshots, a multi-stage confidence model, and mandatory verification fields on Compliance Matrix rows.
**Why:** Closed a gap between what the architecture promised (reproducibility, human verification) and what the original schema could enforce or audit.
**Alternatives considered:** Single flat confidence score; aggregate mission-level approval alone.
**Why rejected:** A single number can't be explained or audited; aggregate approval risks rubber-stamping without re-verifying the row that matters.

## D-108 — Python 3.12 adopted instead of 3.11
**What:** Development environment already provides Python 3.12.3.
**Why:** Avoided unnecessary environment complexity while maintaining reproducibility — installing a separate 3.11 to match a number picked before seeing the environment would have added complexity for no benefit.
**Date:** M0, Step 1.

## B-001 — Alembic autogenerate does not emit deferred ALTER TABLE for use_alter=True
**What:** Foreign keys marked `use_alter=True` (to break circular references) are correctly excluded from the inline `CREATE TABLE` by the DDL compiler, but Alembic's autogenerate does not automatically add the corresponding `ALTER TABLE ADD CONSTRAINT` afterward.
**Resolution:** Manually add `op.create_foreign_key()` calls after all referenced tables exist in the migration, and always verify circular/deferred constraints against the actual database schema (`\d table_name`), not just against "migration ran without error."
**Category:** Tooling lesson, not a BidOps architecture or application bug.
## B-002 — HTTPBearer returns 403 for a missing Authorization header, not 401
**What:** FastAPI's HTTPBearer(auto_error=True) raises its own 403 "Not authenticated" when no Authorization header is present at all — only a present-but-invalid token reached this app's own 401 logic.
**Resolution:** Set auto_error=False and handle the missing-credentials case explicitly in get_current_user(), so both missing and invalid tokens return 401 uniformly (401 = "authenticate"; 403 = "authenticated, but not permitted" — reserved for require_administrator()).
**Category:** Framework default behavior, caught via explicit end-to-end testing of the "no token" case, not assumed correct.

## D-109 — Kept plain model responses over the documented {success, data} envelope
**What:** 06_API_Design.md documents a global {"success": true/false, "data"/"error": {...}} response envelope. Implementation (M0 and M1) returns plain Pydantic model JSON and FastAPI's native {"detail": ...} error shape instead.
**Why:** HTTP status codes already convey success/failure; an additional envelope layer is redundant nesting for every client to unwrap. Simplicity (Rule 4) favors the plain response when both conventions solve the same problem.
**Scope Boundary note:** Response envelope format is an implementation convention, not one of the four categories requiring founder/ChatGPT/Claude consensus (agent boundaries, DB entities, approval gating, MVP scope) — decided directly, flagged here for visibility rather than silently applied.
**Reversible:** Cheap to add later (e.g., a response middleware) if a concrete reason arises (a frontend client library expecting that exact shape).
## D-110 — Added Document.uploaded_by (M2)
**What:** 05_Database_Design.md's Document table had no field linking an upload to the user who performed it, but M2's DoD requires documents linked to both Company and User.
**Resolution:** Added `uploaded_by` (UUID, NOT NULL, FK -> users.id). Confirmed via autogenerate diff that no other schema drift existed; documents table was empty at migration time, so no backfill was needed.
**Approved:** Explicitly confirmed before implementing, per the Constitution's Scope Boundary (database entity changes require consensus).

## Known, accepted limitation — file type validation
File type checking (M2) validates file extension + client-declared Content-Type only, not actual file content (magic-byte sniffing). A file with a spoofed extension and Content-Type header could bypass this check. Deferred rather than fixed now — adding real content-type detection (e.g. python-magic) is a new dependency and a real scope decision, not a bugfix, and wasn't part of M2's DoD.
## D-111 — LLMClient abstraction: Qwen unreachable from this sandbox, mock used for verification (M3)
**What:** Network egress to Qwen Cloud/DashScope is blocked at the sandbox level (confirmed empirically: x-deny-reason: host_not_allowed, not a missing-credentials issue). No real Qwen extraction has been executed or verified in this sandbox.
**Resolution:** LLMClient Protocol with two implementations — QwenClient (real, built correctly against DashScope's OpenAI-compatible API, unverified by execution here) and MockLLMClient (pattern-matches real parsed document text, used only when LLM_PROVIDER=mock). .env.example documents LLM_PROVIDER=qwen as the intended real setting.
**Action required on your machine:** set LLM_PROVIDER=qwen and a real QWEN_API_KEY in your local .env, then re-run the same capability-build tests documented in this delivery to get first real verification of the actual Qwen call.

## B-003 — OCR text reconstruction discarded line breaks (M3)
**What:** _extract_image and the PDF OCR fallback built text by joining pytesseract.image_to_data's word list with spaces, discarding all line structure. Field-matching (which bounds a value to its own line) then matched across what should have been separate lines, producing corrupted extracted values.
**Resolution:** Use pytesseract.image_to_string() for the actual text (preserves line breaks); image_to_data() is now used only for its per-word confidence scores, not for reconstructing text.
**Caught via:** real OCR testing against a rendered image, not a unit test mock.

## D-112 — Confidence scoring derived from concrete signals, not LLM self-report (M3)
**What:** confidence_score needed a source. Asking the LLM to rate its own confidence 0-1 was considered and rejected.
**Resolution:** OCR word-level confidence (real, from Tesseract) when OCR was used; a fixed 0.95 baseline for native text extraction; both scaled by extraction completeness (fraction of expected fields actually populated).
**Why:** Consistent with every prior review's position that self-reported LLM confidence is unreliable and shouldn't be trusted as a business signal.

## Guard added during self-review — empty extractions
Project has no single named-required field (every column nullable), so a content-free document could otherwise produce a fully empty, meaningless row. Added a check requiring at least one populated field across any entity type, not just the named-required ones for Certification/Employee.
## D-113 — Freshness computed at read time only, never persisted (M4)
**What:** verification_status (stored) vs. a live freshness view were two different options for M4's "identify expired/stale records" requirement.
**Resolution:** is_expired/is_stale/freshness_status are computed fresh on every GET request and returned alongside the stored verification_status, which is never mutated by this milestone.
**Why:** Certificate-expiry-triggered revalidation is explicitly M9's job (event-driven, with cascading re-evaluation of active missions). Mutating verification_status here would do part of M9's work now, out of order, without the cascade logic that's supposed to accompany it.
**Staleness threshold:** 180 days, configurable via CAPABILITY_STALENESS_DAYS — no document specifies a number; verified directly by backdating a real record 200 days and confirming it flips to "stale".
## D-114 — Mission created as an inert side effect of tender upload (M5)
**What:** Tender.mission_id is NOT NULL, but Mission Orchestrator (M7) doesn't exist yet.
**Resolution:** upload_tender() creates a minimal Mission row (mission_type="tender_evaluation", status=CREATED) alongside the Tender, with zero orchestration logic — matches 06_API_Design.md's existing contract (tender upload already returns both Tender ID and Mission ID).
**Not a schema change, not new orchestration:** just implementing what the frozen API doc already specified.

## D-115 — Whole-tender analysis fails if any single chunk fails (M5)
**What:** If one chunk (out of potentially dozens for a 300+ page tender) returns malformed JSON or fails schema validation, the entire analyze_tender() call raises — no partial results are persisted, even though other chunks succeeded.
**Why kept this way:** Consistent with M3's fail-fast philosophy for a single document. Silently discarding a failed chunk and persisting only the successful ones would hide a real extraction problem behind a technically-successful response.
**Real cost, stated plainly:** one bad chunk (out of many) costs the whole analysis on a large tender, not just that chunk's requirements. If this proves too costly in practice (e.g., a single rare LLM JSON glitch repeatedly failing large-tender analyses), the fix is per-chunk error isolation with partial results plus a warning — a real design change, not a bugfix, and not undertaken here without evidence it's actually needed.

## D-116 — Deterministic exact-match deduplication only (M5)
**What:** Duplicate requirements are removed only on exact (requirement_type, normalized description) match — verified against a real deliberate duplicate spanning two pages of a test tender.
**Not built:** fuzzy/semantic duplicate detection (e.g. two differently-worded restatements of the same requirement). Explicitly out of scope per your instruction ("at least deterministic duplicate removal where practical") — semantic dedup would need embedding similarity, a materially different and riskier mechanism (false-positive merges of genuinely distinct requirements).
## B-004 — Mock's conditional-match branch never actually cited an entity (M6)
**What:** `candidate_lines and 0 or None` — the classic Python and/or idiom breaks when the "true" value is 0. Since 0 is falsy, `0 or None` always evaluated to None, so every "conditional" mock result silently failed to cite any entity index, even when candidates existed. Confirmed via a real test: the eligibility row showed evidence_reference: null when a certification should have been cited.
**Resolution:** Replaced with an explicit conditional expression (`0 if candidate_lines else None`). Re-ran the same evaluation and confirmed the conditional row now correctly cites an entity and gets a CapabilityMapping row.
**Category:** Real bug, caught by testing actual output, not by code review alone.

## D-117 — Procedural requirement categories never enter capability matching (M6)
**What:** Deadline, Evaluation Criteria, and Submission Requirements are facts about the tender process, not claims about company capability — there's no entity that could "satisfy" a deadline.
**Resolution:** These three categories skip matching entirely and get an automatic REVIEW_REQUIRED row with a plain note explaining why, rather than being forced through meaningless capability comparison.

## D-118 — Freshness override: expired forces NOT_MET, stale only downgrades MET to REVIEW_REQUIRED (M6)
**What:** How a deterministic freshness check should affect an LLM's match verdict.
**Resolution (per explicit refinement):** Expired cited evidence forces NOT_MET regardless of the original verdict. Stale cited evidence only downgrades a MET verdict to REVIEW_REQUIRED — never to NOT_MET — and a CONDITIONAL verdict stays CONDITIONAL (already appropriately uncertain). The system never rejects a company solely because evidence is stale.
**Verified:** against three real certifications (fresh/expired/backdated-stale) in a single evaluation run — confirmed both override paths fire correctly and independently.

## D-119 — Weighted, capped confidence propagation, not a simple average (M6)
**What:** How to combine document/entity/matching/recommendation confidence into one overall number without letting a weak stage hide behind strong ones.
**Resolution (per explicit refinement):** Weighted average (document 0.15, entity 0.15, matching 0.50 — highest, since it's the engine's core reasoning — recommendation 0.20), then capped so overall can never exceed the lowest individual stage by more than 0.15.
**Verified by hand:** in the test run, the uncapped weighted average was 0.8933; the cap correctly pulled the actual result to 0.8722 because recommendation_confidence (0.7222) was the weak stage — confirming the cap does real work, not just present in code unused.

## D-120 — Mission → AWAITING_APPROVAL is a fact reflected, not orchestration (M6)
**What:** Whether M6 setting Mission.status encroaches on M7's ownership.
**Resolution:** Once a Recommendation exists, a mission is definitionally awaiting approval — this is a fact being reflected, not a sequencing/coordination decision. No retries, no agent coordination, no state-machine logic beyond this single reflection were added.

## D-121 — Re-evaluation creates a new Recommendation, never replaces (M6)
**What:** What happens if /evaluation/run is called again on the same mission.
**Resolution:** Each run is fully independent — new CapabilitySnapshot and Recommendation rows every time; Mission.recommendation_id updated to the latest; older rows never deleted (matches the Database Design Principle that historical decision data is immutable). Verified: re-ran evaluation on the same mission twice: both original and new Recommendation rows persist in Postgres.
**Not built:** real event-triggered re-evaluation with cascading updates to other affected missions — explicitly M9's job.

## D-122 — Both /evaluation/{mission_id} and /recommendations/{mission_id} implemented identically (M6)
**What:** 06_API_Design.md describes these as two separate endpoints with near-identical response content, with no principled distinction found in the doc.
**Resolution:** Both implemented, backed by the same underlying assembly function (get_evaluation_bundle) — not dropping either since both are in the frozen, approved spec, and inventing an artificial difference would be worse than acknowledging they're the same view under two names.

## D-123 — Executive Summary is a deterministic string template, not an LLM call (M6)
**What:** Whether the executive summary should be LLM-generated prose or computed text.
**Resolution:** Deterministic template over already-decided facts (recommendation type, counts by status, overall confidence) — directly serves this milestone's own instruction to avoid black-box behaviour. The only LLM call anywhere in M6 is the per-requirement matching step.
## D-124 — Orchestrated mission scope is Tender Analysis → Decision Intelligence only (M7)
**What:** 07_AI_Agent_Architecture.md's own workflow walkthrough lists Capability Preparation as a mission step, but nothing in the schema connects a Capability Builder action to a specific Mission, and M3 was built (approved) as a standalone, company-level process independent of any tender context.
**Resolution:** Orchestration covers Tender Analysis → Decision Intelligence only. Capability Builder remains standalone — exactly how M3 and M6 (via CapabilitySnapshot, evaluated against whatever capability graph already exists) already actually work together.

## D-125 — New endpoint: POST /missions/{id}/execute
**What:** 06_API_Design.md's Mission section has no execution trigger.
**Resolution:** New endpoint, same precedent as /auth/register (M1) — filling a genuine gap in the frozen spec, not inventing new scope.

## D-126 — No FAILED value added to MissionStatus; failure reverts to CREATED (M7)
**What:** Unlike Document/Tender.processing_status, the frozen MissionStatus enum has no "failed" state, and adding one would be an unauthorized schema change.
**Resolution:** On any stage failure, Mission.status reverts to CREATED — "not yet successfully completed, safe to retry" — with the actual failure detail captured in AuditLog (finally giving this dormant-since-M0 table real purpose) and in Tender.processing_status ("failed") at the step level.
**Verified:** two distinct failure scenarios (blank tender; zero-requirement tender) both correctly reverted Mission to CREATED and allowed a clean retry afterward.

## D-127 — Stage-needed decisions use authoritative status, never row existence (M7, per explicit refinement)
**What:** Whether to (re-)run Tender Analysis is decided by Tender.processing_status != "completed", not by checking whether Requirement rows exist. Whether to (re-)run Decision Intelligence is decided by Mission.status captured *before* this call sets it to RUNNING (since reaching AWAITING_APPROVAL is itself evidence a Recommendation exists), combined with whether analysis just re-ran this call.
**Why:** Keeps orchestration resilient to future event-driven re-analysis (M9) — a status flip back to PENDING correctly triggers re-execution regardless of what rows already exist from a prior run.
**Scope note:** Document.processing_status is not a meaningful gate for this specific two-stage flow — it belongs to M3's capability-document pipeline, which sits outside what M7 orchestrates per D-124.
**Verified:** re-executing an already-completed mission correctly skipped both stages (confirmed no duplicate Recommendation created); re-executing after a partial failure (analysis succeeded, evaluation failed) correctly skipped analysis and retried only evaluation.

## D-128 — Duplicate-execution guard is in-process, not distributed locking (M7)
**What:** Mission.status == RUNNING is checked and rejected (409) before starting.
**Scope:** A real, meaningful check for this single-process MVP — not distributed locking, consistent with the Execution Plan's deferred-scaling-infrastructure stance. Verified by manually setting a mission to RUNNING and confirming execution is correctly rejected.

## D-129 — DELETE /missions/{id} archives, never deletes (M7)
**What:** Matches the Database Design's existing Active/Archived/Deleted soft-delete principle, not a new pattern. Verified: archived missions correctly reject further execution attempts (409, terminal state).
## D-130 — Human decision lives in AuditLog only; no new column, Recommendation stays immutable (M8)
**What:** Where to record a human's final approve/reject/review decision.
**Resolution:** AuditLog only — no new column anywhere, Recommendation is never modified. Verified directly: a human override (CONDITIONAL_GO) that differed from the AI's own recommendation (NO_GO) left the Recommendation row completely untouched in Postgres; the actual decision is only reconstructable from AuditLog.

## D-131 — decision accepts all four RecommendationType values; GO/CONDITIONAL_GO/NO_GO terminate, REVIEW does not (M8)
**What:** Reconciling 06_API_Design.md's four-value decision field with M8's own binary approve/reject framing.
**Resolution:** All four values accepted (preserving the human's authority to record any final call, including full override of the AI). GO, CONDITIONAL_GO, and NO_GO all move Mission to COMPLETED; REVIEW deliberately leaves it at AWAITING_APPROVAL. Verified: a REVIEW decision left the mission open for a second, real decision afterward.

## D-132 — Approval authority: Executive OR Administrator (per explicit refinement)
**What:** Who may record a mission decision.
**Resolution:** Both roles accepted — Executive is the intended production approver; Administrator is allowed so a newly registered company can complete the full workflow without first creating a separate Executive user. Verified: a Bid Manager (neither role) is correctly rejected (403) but can still read approval history.

## D-133 — Only HIGH/CRITICAL + requires_verification blocks a decision; MEDIUM/LOW stay advisory (per explicit refinement)
**What:** Whether every flagged compliance row must be verified before a decision, or only the highest-risk ones.
**Resolution:** Blocking gate checks requires_verification=true AND risk_level in (HIGH, CRITICAL) AND verified_by IS NULL. Verified twice: a mission with unverified CRITICAL+HIGH rows was correctly blocked (409, naming both rows) until verified; a separate mission with only a MEDIUM-risk unverified row approved successfully without it.

## D-134 — Compliance verification locked after mission finalization (interpretive addition, not explicitly requested)
**What:** Whether a compliance row can be edited/verified after its mission has already reached a terminal decision.
**Resolution:** Locked — matches "nothing overwrites historical recommendations" applied to the evidence backing them, not just the Recommendation row itself. Verified: attempting to re-verify a row on an already-COMPLETED mission is correctly rejected (409).

## Duplication fix (self-review) — consolidated three copies of the same mission lookup
**What:** mission_service.py, decision_service.py, and approval_service.py each independently implemented an identical company-scoped Mission lookup — a real violation of this milestone's explicit "no duplicated logic" principle, caught during self-review rather than at write time.
**Resolution:** Consolidated onto mission_service.get_mission as the single source of truth. This required breaking a resulting circular import (mission_service already imported decision_service/tender_service at module level) by deferring those two imports to inside execute_mission() rather than the module top level — a standard, deliberate technique for breaking this kind of cycle, not a workaround being hidden.
**Verified:** server restarts cleanly with no import error; a full smoke test (register → build capability → upload tender → execute → approve) still passes after the refactor.
## B-005 — Freshness idempotency check produced false positives (M9)
**What:** _freshness_already_reflected() originally checked only whether a ComplianceMatrix row's status was in a "compatible" category (REVIEW_REQUIRED/CONDITIONAL for staleness). This is imprecise — a row can be CONDITIONAL for reasons entirely unrelated to freshness (the mock's general humility about ambiguous technical/eligibility matches), which false-positived as "already reflected" and silently skipped a mission that genuinely needed revalidation. Caught via real testing: a backdated project's mission was incorrectly excluded from the first freshness sweep.
**Resolution:** Added a requirement that the specific override marker text decision_engine.py itself writes when it actually applies a freshness override ("cited evidence is expired" / "cited evidence is ... stale") must also be present — combining the structured status check with a targeted, deterministic text check against text the code controls (not fuzzy human-authored prose). Re-tested: first sweep now correctly finds and revalidates the affected mission; a second identical sweep correctly finds zero.

## D-135 — Employee/Project/Certificate mutation and removal are new endpoints (M9)
**What:** No PATCH/DELETE existed anywhere for capability entities before this milestone.
**Resolution:** PATCH/DELETE /api/v1/capabilities/{id}, Administrator-only, restricted to the three MVP entity types with real patchable field whitelists. Same precedent as every other genuine gap filled across this project.

## D-136 — removed_at added to CapabilityMetadataMixin — one migration, all five tables (M9)
**What:** Applying the Database Design's already-frozen Active/Archived/Deleted soft-delete principle to capability entities, which had never needed it until now.
**Resolution:** Single nullable removed_at column, added symmetrically via the shared mixin. list_capabilities() (the one function feeding both M4's graph view and M6/M9's matching candidates) now filters it; find_capability_by_id() deliberately does not, since PATCH/DELETE need to inspect an entity's removed state directly.

## D-137 — decision_service.run_evaluation() gains preserve_mission_state (M9)
**What:** The refined requirement — revalidating a COMPLETED mission must produce a new Recommendation without touching Mission.status/recommendation_id, the original Recommendation, or the human's decision.
**Resolution:** One new keyword parameter, default False (M6/M7/M8 behavior completely unchanged). True skips only the final Mission mutation; every other step (snapshot, recommendation, mappings, compliance rows) happens identically. Also fixed CapabilitySnapshot.snapshot_version, previously hardcoded to 1, to reflect a real count — a latent gap made newly relevant now that multiple snapshots per mission is a first-class scenario.
**Verified exhaustively:** a mission approved (GO) before the triggering capability change kept its Mission row and original Recommendation/ComplianceMatrix/CapabilitySnapshot byte-for-byte identical after revalidation, while a new Recommendation (correctly NOT_GO, reflecting the change) exists and is reachable via the new GET /missions/{id}/recommendations endpoint.

## D-138 — Dependency traversal filters to the mission's CURRENT latest Recommendation (M9)
**What:** CapabilityMapping rows accumulate across every past evaluation of a mission — a naive traversal would flag missions whose dependency on the changed entity is stale/superseded.
**Resolution:** find_affected_missions() traverses CapabilityMapping -> ComplianceMatrix -> Recommendation -> Mission to find candidates, then filters to only those where the mission's latest Recommendation (by generated_at) still actually cites the entity — never scans every Recommendation, and never acts on superseded dependencies.

## D-139 — check-freshness is on-demand, not scheduled (M9)
**What:** No background job/scheduler infrastructure exists anywhere in this project.
**Resolution:** POST /api/v1/capabilities/check-freshness, an explicit sweep using M4's evaluate_freshness unchanged. Real scheduling is future infrastructure work, same category as the async task queue already deferred since the Execution Plan.

---

# M10 — Integration & Consistency Pass (BidOps v1.0)

M10 added no new functionality. It audited the full repository built across M0–M9 for
genuine cross-milestone inconsistencies and fixed only what was actually found —
nothing was changed on the basis of "could be nicer," only on the basis of "this is
inconsistent with the system's own established pattern" or "this is genuinely unused."

## B-006 — GET /api/v1/company/{id} had no authentication at all
**What:** Built in M0, before M1 introduced authentication, and never revisited. Every
other read endpoint built from M1 onward requires `get_current_user`; this one didn't
require anything, and had no company scoping — any authenticated (or even unauthenticated)
caller could retrieve any company's registration details by guessing/knowing its UUID.
**Resolution:** Added `Depends(get_current_user)`, and scoped so a user may only view
their own company — any other `company_id` returns 404, not 403, consistent with the
"never reveal whether something exists for a tenant that isn't yours" principle used
everywhere else since M1.
**Verified:** authenticated self-access returns 200; a second company's token against
the first company's ID returns 404, alongside the same check across five other
endpoints in one continuous integration run.

## Dead code removed — app/orchestration/ (empty since M0)
**What:** An empty package created during M0's initial layer scaffolding, never
populated and never imported anywhere. Mission Orchestrator logic was deliberately
built into `app/services/mission_service.py` at M7 instead — a decision already made
and not being revisited here.
**Resolution:** Removed the empty folder. Confirmed via grep that nothing imported it
before removal, and via a clean server restart afterward.

## Unused imports removed (found via pyflakes, not manual inspection)
- `decision_service.py`: unused `datetime`/`timezone` import, and a genuinely duplicated
  `from app.services import mission_service` line (a leftover from the M8
  duplication-fix that ironically left its own small duplicate behind).
- `mission_service.py`: unused `datetime`/`timezone` import.
- `schemas/tender.py`: unused `datetime` import (only `date` is actually used).
- `models/recommendation.py`: unused `String` import.
**Verified:** `pyflakes app/` clean before packaging; server restarts without error;
full integration re-run confirms no behavior changed.

## Documentation consistency fixes
- `requirements.txt`'s header comment still said "M0 dependencies only" despite having
  grown to cover every milestone through M9 — corrected.
- `.env.example` was missing `STORAGE_ROOT`/`MAX_UPLOAD_SIZE_MB` (both exist in
  `Settings` with real defaults) and lacked the explanatory comments every other
  setting has — added, matching the established pattern.
- **README rewritten in full.** It had accumulated as a per-milestone diary — each
  milestone's "Current Milestone" section overwrote the previous one's, meaning M1,
  M4, M5, M6, M7, and M8 had no documentation at all by the time M9 shipped; only M0,
  M2, M3, and M9 survived. Replaced with one coherent reference covering the full,
  real, current system — no new claims, only documenting what already exists and was
  already verified in prior milestones. Also fixed its stale reference to
  `app/orchestration/` (removed above).

## Verification Performed (M10)
One continuous, unbroken integration run exercising every milestone in sequence for the
first time — previously each milestone was only ever verified in isolation. Register →
authenticated company self-read (the fixed endpoint) → build Certification/Employee/
Project → view capability graph → upload tender → execute mission (Tender Analysis +
Decision Intelligence via M7 orchestration) → verify a HIGH-risk compliance row →
approve (CONDITIONAL_GO, mission COMPLETED) → expire the approved mission's cited
certificate → confirm the mission's historical state (status, original Recommendation,
ComplianceMatrix, and the human's own decision in AuditLog) remained completely
untouched while a new Recommendation (correctly NO_GO) was created and is reachable via
`GET /missions/{id}/recommendations` → company isolation re-confirmed across six
distinct endpoints in one pass, including the newly-fixed company endpoint. Zero schema
drift confirmed both before and after all fixes. `pyflakes app/` clean.

## BidOps v1.0 — Summary
All ten milestones (M0–M10) complete. Auth, company/user management, document storage,
capability extraction with freshness tracking, tender analysis with chunk-and-merge
provenance, decision intelligence with deterministic confidence propagation and
freshness overrides, mission orchestration, human governance with a risk-tiered
verification gate, and event-driven revalidation with full historical immutability —
verified together, as one system, in this milestone, not just individually. The one
standing, explicitly-flagged limitation across the whole project: no real Qwen Cloud
call has been executed anywhere, since this sandbox cannot reach it (D-111) — every
LLM-dependent behavior was verified via a deliberately humble mock that reads real
document text rather than fantasy data. First real Qwen verification is the one
concrete action item for whoever runs this outside the sandbox.

---

## D-112 — M11: Real Qwen Integration — provider robustness, without touching business logic (M11)

**What:** M11's mandate (frozen during Phase 2 Strategy Review): strengthen the Qwen
provider integration's reliability without expanding into prompt engineering, extraction
quality, or business logic — those are M12's job. Three architectural questions were
resolved before implementation began:

1. **Failure surface.** `QwenClient` previously let raw `openai` SDK exceptions escape
   the provider layer — a Provider Independence violation waiting to happen the moment
   any caller started handling them, since that would couple business logic to
   DashScope/`openai`-specific exception types. Resolved by introducing
   `app/agents/llm_exceptions.py`: a small, provider-agnostic exception family
   (`LLMProviderError` base, with `LLMAuthenticationError`, `LLMTimeoutError`,
   `LLMConnectionError`, `LLMRateLimitError`, `LLMProviderResponseError` subclasses).
   `QwenClient.complete()` now translates every `openai` exception it can encounter into
   one of these before it leaves the module. `capability_builder.py`, `tender_analyzer.py`,
   and `decision_engine.py` are unchanged — they still don't handle LLM failures
   explicitly (matching pre-M11 behavior), but if/when they do, they'll only ever need to
   know about this exception family, never about `openai` or DashScope.
2. **Timeout/retry defaults.** Chosen conservative, production-reasonable values rather
   than aggressive ones: 30s request timeout, 3 bounded retries, exponential backoff
   (base 1.0s → waits of 1s/2s/4s). Exponential over fixed-interval because the failures
   worth retrying (rate limits, transient network blips, momentary timeouts) are exactly
   the cases where retrying immediately makes the underlying problem worse, not better;
   giving the provider increasing room to recover is the standard pattern for this
   failure class. All three values are configurable via `Settings`
   (`QWEN_TIMEOUT_SECONDS`, `QWEN_MAX_RETRIES`, `QWEN_RETRY_BACKOFF_SECONDS`), documented
   in `.env.example`, never hardcoded — consistent with every other tunable in this
   codebase (staleness days, chunk size, etc.).
3. **What is never retried.** Authentication failures (`openai.AuthenticationError`) are
   raised immediately, no retry — a bad API key doesn't become valid on attempt two.
   Malformed LLM *response content* (bad JSON, schema-validation failures) is explicitly
   out of scope for this exception surface: that failure happens downstream, in
   `json_utils.parse_json_response` / Pydantic validation, and retrying it would be
   silent prompt-engineering scope creep into M12 territory, not provider robustness.
   Other non-2xx provider responses (`openai.APIStatusError` — arbitrary 4xx/5xx) are
   treated as non-retryable rather than assumed transient, since there's no documented
   DashScope retry contract for arbitrary status codes to justify retrying a request the
   provider has already explicitly rejected.

**Default provider unchanged:** `Settings.llm_provider` still defaults to `"mock"`.
Confirmed intentional during Phase 2 Strategy Review — Qwen is opt-in via explicit
configuration, never a silent default, even after M11's hardening.

**Verified in this sandbox:** unit-level exception-path verification only, using a
hand-rolled fake `openai.AsyncOpenAI` client (no network) —confirmed (a) an
`AuthenticationError` raises `LLMAuthenticationError` immediately with exactly one call
attempt and no backoff wait; (b) a transient `RateLimitError` followed by success
recovers on the second attempt; (c) sustained `RateLimitError`/`APITimeoutError` failures
exhaust exactly `qwen_max_retries + 1` attempts with the expected exponential backoff
intervals before raising the corresponding provider-agnostic exception. `py_compile`
clean on all changed files.

**Not verified in this sandbox, and this milestone is NOT complete until it is:** an
actual live call to Qwen Cloud/DashScope. Per the Constitution's Verification Before
Completion principle and explicit Phase 2 direction, M11 requires successful real
execution of all three LLM call sites — Capability Builder, Tender Analyzer, Decision
Engine — using a real `QWEN_API_KEY` on a machine with real network access to DashScope.
This is the same standing limitation D-111 flagged for the whole of Phase 1, now scoped
down to exactly the one remaining action: run it for real, once, against all three
workflows, and confirm success (or report back whatever the real call surfaces, which
may itself be new information M11's design didn't anticipate).

**Explicitly out of scope for M11 (deferred to M12):** prompt content, extraction
schemas, matching/confidence logic, OCR, MockLLM behavior — none of these were touched,
and none should be inferred as "fixed" by this milestone.

**Definition of Done for M11:** implementation complete (this entry); unit-level
exception-path verification complete (this entry); real DashScope execution across all
three workflows — **outstanding**, owner: whoever runs this locally with a real key.
M11 is not marked complete until that verification is reported back.

---

## D-113 — M11 defect fixes: shared HTTP client + full exception translation (M11)

**Context:** an independent post-implementation review of D-112 (M11) surfaced two
approved defects before real DashScope verification. Both are fixed here, within the
same M11 scope boundary — no prompt, schema, business-logic, or call-site changes.

**Fix 1 — unclosed provider clients (resource leak).** `QwenClient.__init__` previously
constructed a new `AsyncOpenAI` client (and its own `httpx.AsyncClient` connection pool)
on every instantiation. Since `decision_engine.py` calls `get_llm_client()` once per
requirement inside `decision_service.py`'s loop, a single tender evaluation could spin up
dozens of never-closed HTTP clients — free under `MockLLMClient`, a real resource cost
under `QwenClient`. Fixed by caching a single `AsyncOpenAI` instance at module level via
`_get_qwen_http_client()` (`@lru_cache`, the same idiom already used by `get_settings()`
in this codebase, and structurally the same pattern as the module-level `engine` singleton
in `app/core/database.py`). Verified against the installed SDK's own documentation before
implementing: the `openai` package README recommends explicit client instantiation over
the deprecated global-client pattern, and `AsyncOpenAI` wraps `httpx.AsyncClient`, whose
own docstring states it "can be shared between tasks" — i.e., this is the library's
intended reuse pattern, not a workaround. `QwenClient()` can still be instantiated as
often as callers like; only the underlying HTTP client is now a true singleton.

**Fix 2 — incomplete exception translation.** `openai.APIResponseValidationError`
(raised when the SDK's own response-shape validation fails — a real risk against a
third-party "OpenAI-compatible" endpoint like DashScope, not just OpenAI's own service)
is a direct sibling of `APIStatusError`/`APIConnectionError` under `APIError`, and wasn't
individually enumerated in `QwenClient.complete()`'s exception handling — it would have
leaked out of the provider layer as a raw `openai` exception, contradicting this module's
own documented Provider Independence guarantee. Fixed by adding a final
`except openai.OpenAIError as exc` clause (the root of the entire SDK exception
hierarchy) after all existing specific clauses, translating anything not individually
recognized into the existing `LLMProviderResponseError` — no new exception class
introduced — and never retrying it, since an unrecognized failure can't safely be assumed
transient.

**Files changed:** `app/agents/llm_client.py` (both fixes), `app/agents/llm_exceptions.py`
(docstring update to `LLMProviderResponseError` reflecting its catch-all role — no
behavioral or class-name change).

**Verified in this sandbox (offline, no live DashScope call):** re-ran all previously
verified exception-path scenarios (auth immediate-fail, rate-limit-then-recover,
rate-limit/timeout/connection-error each exhausting bounded retries) against a fake
`openai` client — all five behave identically to pre-fix, confirming no regression.
Additionally confirmed: (a) an `openai.APIResponseValidationError` raised by the fake
client now surfaces as `LLMProviderResponseError`, not the raw SDK exception; (b)
instantiating `QwenClient()` five times, with `AsyncOpenAI.__init__` call-counted via
monkeypatch, constructs the underlying client exactly once, and all five instances share
the identical object. `py_compile` clean across the full `app/` tree.

**Still outstanding, unchanged by this entry:** real DashScope execution across all three
LLM call sites (Capability Builder, Tender Analyzer, Decision Engine), per D-112 — M11
remains "Pending Final Verification" until that real run is performed and reported.
