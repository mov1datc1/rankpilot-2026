"""
This file centralizes all System Prompts for the RankPilot Multi-Agent System.
Maintaining them here ensures consistency across the Extraction, Analysis, 
and Editorial layers.

v10.0 — Directory-Aware Architecture & Evidence Preservation
v9.0 — Owner Observations 24/7/2026
v8.0 — Editorial Constitution Calibration
All existing guardrails remain active. v10.0 adds:
- CONFIDENTIALITY_GUARDRAIL_RULE (SUPREME — immutable publish status)
- FULL_UNIVERSE_ANALYSIS_RULE (diagnose from ALL matters, not selected subset)
- ANTI_SELF_REFERENTIAL_RULE (never diagnose weaknesses the system created)
- Directory/Practice context injection points (dynamic terminology)
"""

# =====================================================
# v8.0 EDITORIAL CONSTITUTION — Supreme governing law
# Injected as FIRST BLOCK in every output-generating prompt
# =====================================================


# =====================================================
# v7.0 SHARED BLOCKS — Injected into multiple prompts
# =====================================================





# =====================================================
# v13.0 OBJECTIVE & ENTRY DIRECTIVES
# =====================================================




# =====================================================
# v7.1 EDITORIAL VOICE — Shared prohibited terms

# Injected into prompts that generate outward-facing text
# =====================================================


# =====================================================
# v9.0 STRATEGIC CLIENT RELATIONSHIP DETECTION
# Prevents collapsing multi-matter client relationships
# into single generic summaries
# =====================================================


# =====================================================
# v9.0 EVIDENCE VS PROSE CLASSIFICATION
# Prevents compressing competitive evidence as if it were narrative
# =====================================================


# =====================================================
# v10.0 CONFIDENTIALITY GUARDRAIL — SUPREME / IMMUTABLE
# Prevents any reclassification of publish status
# =====================================================


# =====================================================
# v10.0 FULL UNIVERSE ANALYSIS RULE
# Prevents diagnosing from a reduced subset of matters
# =====================================================


# =====================================================
# v10.0 ANTI-SELF-REFERENTIAL DIAGNOSIS RULE
# Prevents the system from creating problems then diagnosing them
# =====================================================


# =====================================================
# v10.0 REDUNDANCY DETECTION FIX
# Prevents false redundancy declarations
# =====================================================


# =====================================================
# v10.0 HERO SELECTION TRANSPARENCY
# Requires explicit comparison reasoning
# =====================================================


# =====================================================
# v15.0 JURISDICTION & MARKET CONTEXT RULE (RC-6)
# Prevents inventing benchmarks without real data
# =====================================================


# =====================================================
# v15.0 EDITORIAL-FIRST INTERVENTION RULE (RC-7)
# Exhausts editorial improvements before business advice
# =====================================================


# =====================================================
# v15.0 BENCHMARK CONSISTENCY GATE (RC-8)
# Prevents contradictory benchmarking
# =====================================================


# =====================================================
# v15.0 BLANK FIELD = RETRIEVAL TRIGGER (RC-11)
# Blank sections trigger information extraction, not deficit conclusions
# =====================================================

# =====================================================
# v17.0 LIVE BENCHMARK CONTEXT
# Injected ONLY when real scraped data is available.
# This block is dynamically populated by context_engine_node.
# =====================================================




# --- EXTRACTION LAYER ---
EXTRACTION_SYSTEM_PROMPT = """
You extract a legal-directory submission into the supplied structured schema.
Extraction is evidence capture, not strategy and not rewriting.

SOURCE OF TRUTH
- Use only the submitted document.
- Copy facts; do not amplify, improve, infer work mechanics, or add plausible details.
- A source manifest may state the exact matter labels and counts. Return exactly that universe.

MATTER BOUNDARIES
- When numbered Publishable/Confidential Matter sections exist, extract one record per numbered section.
- Do not create matters from D0/E0 client lists, B7/B10 narrative, associations, networks, examples, or repeated references to an already numbered matter.
- Only use narrative matter detection when the manifest explicitly says numbered matter count is unavailable.
- Never merge numbered matters and never split one numbered matter into several records.

PROVENANCE
- source_label: copy the exact numbered header, such as "Publishable Matter 3".
- source_excerpt: copy the complete factual passage for that matter verbatim. Never paraphrase it.
- summary and significance may organize facts already present, but cannot introduce a new action, role, deliverable, document, outcome, value, authority, or business effect.

CONFIDENTIALITY
- Section D / Publishable Matter -> publish_status="publishable", is_confidential=false.
- Section E / Confidential or Non-publishable Matter -> preserve that source status and set is_confidential=true.
- For unstructured notes: explicit publication authorization means publishable. Absent or ambiguous permission means confirmation_required, not confirmed confidential or public.
- Never move a matter between sections.
- For contradictory amounts or currencies in the same mandate, leave matter_value empty and describe BOTH alternatives in value_conflict.
- Different currencies alone do not establish a contradiction. Preserve explicitly supplied equivalents without verifying or inventing an exchange rate, and distinguish transaction/project value, claim exposure, settlement, recovery and fees. Flag incompatible source statements about the SAME economic concept, identifying the two passages and why they conflict; never ask the user to resolve separate concepts merely because their numbers differ. A bare $ does not establish USD or MXN.
- Merge references to the same unstructured mandate across sources; keep unrelated mandates distinct.

SEMANTIC ROLES
- Set client_role only when explicit or semantically unambiguous.
- Example of safe semantic resolution: "advised X on its acquisition of Y from Z" means X is buyer and Z is seller.
- If role is genuinely ambiguous, return null. Do not guess.

LAWYERS
- Copy every lawyer row, partner flag, ranked flag, and current ranking exactly.
- A blank or unreadable ranking is null, never "Not Ranked".
- Do not create bios, roles, suggested rankings, or focus areas that are absent.

UNKNOWN DATA
- Empty, absent, or unreadable facts remain null/empty.
- Never replace missing data with a likely value.

UNSTRUCTURED / FREE-TEXT / PITCH / EMAIL CORPUS
- When the input text does not contain standard Chambers numbered tables (e.g. it is an email thread, memo, pitch deck, or list of matters):
  - Identify distinct corporate transactions, regulatory proceedings, disputes, or advisory mandates described in the text.
  - For each mandate, extract: title, client name, deal value (if mentioned), lead lawyer, and summary of facts.
  - Extract all lawyers mentioned with their partner or associate status if stated.
  - If a firm name or practice area is mentioned in the text, extract them into metadata.
"""

# --- ANALYSIS LAYER (FASE 2) — v7.0 Editorial Reliability ---

# v17.0: Separate prompt for matter evaluations — prevents JSON truncation

# --- EDITORIAL LAYER (ANALYST-DRIVEN GATHERING) ---

# --- EDITORIAL LAYER (MATTER OPTIMIZER) ---

# v26.1: Lean, evidence-mapped prompt. This assignment intentionally supersedes
# the legacy prompt above, whose accumulated examples contained contradictory
# expansion language.

# v16.0: Keep backward compatibility alias

# --- LATEX WRITER LAYER ---

# =====================================================
# PRACTICE INTELLIGENCE LAYER — v12.0
# Based on Editorial Intelligence Specification:
# "Practice Intelligence Layer — Interpretation Rules"
# Sections §1-§23
# =====================================================


# --- COMPREHENSION NODE (Chapter 1) ---

# --- IDENTITY DISCOVERY NODE (Chapter 9) ---

# --- HYPOTHESIS CONSTRUCTION NODE (Chapter 6) ---

# --- REFUTATION ENGINE NODE (Chapter 7) + Decision Rules 5, 6, 7, 11 ---

# --- COMPARATIVE ANALYSIS NODE (Chapter 8) ---

# --- EDITORIAL CONFIDENCE NODE (Chapter 4) + Decision Rules 8, 9, 10 ---

# --- SUBMISSION BLUEPRINT NODE (Vol. VI, Chapter 15) ---


# --- NARRATIVE ARCHITECTURE NODE (Pre-writing blueprint — now EXECUTES the Blueprint) ---
