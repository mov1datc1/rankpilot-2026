import json
import re
from typing import Dict
from dotenv import load_dotenv
from chains.extraction_chain import get_extraction_chain
# Importaciones de LangChain y Core

from core.state import AgentState
from utils.model_factory import get_model_profile

load_dotenv()


# ═══════════════════════════════════════════════════════════════
# v26.13: STRUCTURED OUTPUT SCHEMAS
# These Pydantic models replace the legacy json_object response format.
# Using with_structured_output() eliminates the reasoning+JSON
# concatenation problem that caused safe_json_loads Strategy 1 failures
# on every matter optimization call.
# ═══════════════════════════════════════════════════════════════







# --- UTILIDADES DE NODOS ---

def sanitize_text(text: str) -> str:
    """Remove problematic Unicode and control characters from text."""
    if not isinstance(text, str):
        return str(text) if text is not None else ""
    text = text.replace('\x00', '')
    text = re.sub(r'[\x01-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    text = text.encode('utf-8', errors='replace').decode('utf-8', errors='replace')
    return text







# ═══════════════════════════════════════════════════════════════
# v17.5: CENTRALIZED FILLER PHRASE STRIPPER (Module Level)
# Owner directive: "The system substitutes evidence with elegance.
# 'played a pivotal role', 'robust framework', 'comprehensive advice'
# — all seven matters end up sounding the same."
# This runs on ALL LLM output: matters, B7, any future text.
# ═══════════════════════════════════════════════════════════════
GENERIC_FILLERS = [
    # === STANDALONE ADJECTIVES (the LLM's favorite crutches) ===
    (r'\bpivotal\b', 'important'),
    (r'\bseamlessly\b', 'effectively'),
    (r'\bmeticulously\b', 'carefully'),
    (r'\bholistic\b', 'integrated'),
    (r'\bparamount\b', 'significant'),
    # === FILLER PHRASES ===
    (r'\bstands as a (?:beacon|testament|cornerstone|pillar)\b', 'is'),
    (r'\bserves as a (?:beacon|testament|cornerstone|pillar)\b', 'is'),
    (r'\bis a testament to\b', 'demonstrates'),
    (r'\bcarved out a niche\b', 'specialises'),
    (r'\bsolidified its\b', 'established its'),
    (r'\bunderscores\b', 'demonstrates'),
    (r'\brobust (?:framework|infrastructure|system|platform)\b', 'framework'),
    (r'\bcomprehensive\b', 'thorough'),
    (r'\bdistinguished\b', 'recognised'),
    (r'\benhanced compliance posture\b', 'improved compliance'),
    (r'\bcomplex regulatory landscape\b', 'regulatory environment'),
    (r'\bnavigate the intricacies\b', 'address the requirements'),
    (r'\bnavigate (?:the )?complex\b', 'address'),
    (r'\binstrumental in\b', 'central to'),
    (r'\bplayed a (?:crucial|key|critical|instrumental|significant|pivotal) role\b', 'contributed'),
    (r'\bat the forefront of\b', 'active in'),
    (r'\bbeacon of (?:expertise|excellence)\b', 'centre of expertise'),
    (r'\bexemplifies\b', 'demonstrates'),
    (r'\bprofound and enduring\b', 'long-standing'),
    (r'\btestament to\b', 'evidence of'),
    (r'\bcornerstone of\b', 'central to'),
    (r'\bauthoritative role\b', 'role'),
    (r'\bstrengthened compliance\b', 'improved compliance'),
    (r'\bdemonstrating expertise\b', 'showing capability'),
    (r'\bwith a keen focus\b', 'focusing'),
    # === v18.0: EXTENDED PATTERNS (compensate for logit_bias removal on GPT-5.6) ===
    (r'\bunderpinned\b', 'supported'),
    (r'\bspearheaded\b', 'led'),
    (r'\bsafeguarding\b', 'protecting'),
    (r'\blandscape\b(?!\s+(?:of|in|for))', 'environment'),
    (r'\brobust\b', 'strong'),
    (r'\bleveraged?\b', 'used'),
    (r'\bfacilitated?\b', 'enabled'),
    (r'\bcommitment to\b', 'focus on'),
    (r'\bdemonstrated a\b', 'showed'),
    (r'\bnotable\b', 'significant'),
    (r'\binvaluable\b', 'important'),
    (r'\btransformative\b', 'significant'),
    (r'\brendered\b', 'provided'),
    (r'\bprofound\b', 'significant'),
    (r'\boutstanding\b', 'strong'),
    # === v18.7: WEAK OUTCOME PHRASES (found duplicated across matters in v18-4) ===
    (r'\breduced regulatory exposure\b', 'reduced specific regulatory risk'),
    (r'\bstrengthened compliance posture\b', 'achieved measurable compliance'),
    (r'\bmitigated potential risks\b', 'addressed identified risks'),
    (r'\bwidely recognised\b', 'recognised'),
    (r'\bparticularly recognised\b', 'recognised'),
    (r'\bstrategic advisory role\b', 'advisory function'),
]

def strip_fillers(text: str) -> str:
    """v17.5: Remove generic filler phrases from any LLM-generated text.
    Centralized function called on all output: matters, B7, audit sections."""
    if not text:
        return text
    cleaned = text
    count = 0
    for pattern, replacement in GENERIC_FILLERS:
        new_text = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
        if new_text != cleaned:
            count += 1
        cleaned = new_text
    if count > 0:
        print(f"[FILLER STRIP v17.5] Cleaned {count} filler patterns")
    return cleaned


















# 1. INGESTION NODE (v14.0 — Trust Layer)

# 2. EXTRACTION NODE (v14.0 — Trust Layer Validator)
def extraction_node(state: AgentState) -> Dict:
    from utils.doc_parser import DocumentParser

    doc_text = sanitize_text(state.get("doc_text", ""))
    chat_history = "\n".join([sanitize_text(msg.content) for msg in state["messages"] if hasattr(msg, 'content')])
    source_manifest = state.get("pipeline_manifest", {}).get("document", {}).get("source_matters", {})
    known_count = source_manifest.get("total")
    if source_manifest.get("count_status") == "unknown" or known_count is None:
        manifest_block = "Numbered matter count is unavailable. Detect distinct legal mandates from the source narrative; unrelated content contains no matters."
    else:
        manifest_block = json.dumps(source_manifest, ensure_ascii=False)
    full_input = (
        f"SOURCE MANIFEST:\n{manifest_block}\n\n"
        f"SOURCE DOCUMENT:\n{doc_text}\n\nUpdates from chat:\n{chat_history}"
    )

    try:
        chain = get_extraction_chain()
        structured_data = chain.invoke({"text": full_input})
    except Exception as e:
        print(f"[EXTRACTION ERROR] Chain failed: {e}")
        return {
            "metadata": {"firm_name": "", "practice_area": "", "location": "", "narrative": ""},
            "matters": [],
            "current_step": "context",
            "extraction_error": "EXTRACTION_PROVIDER_ERROR"
        }
    
    if hasattr(structured_data, "model_dump"):
        data_dict = structured_data.model_dump()
    elif isinstance(structured_data, dict):
        data_dict = structured_data
    else:
        data_dict = {"metadata": {}, "matters": [], "department": {}, "lawyers": [], "contacts": []}

    ext_meta = data_dict.get("metadata", {})
    if not isinstance(ext_meta, dict):
        ext_meta = {}

    ext_dept = data_dict.get("department", {})
    if not isinstance(ext_dept, dict):
        ext_dept = {}
    ext_lawyers = data_dict.get("lawyers", [])
    ext_contacts = data_dict.get("contacts", [])
    deterministic_lawyers = DocumentParser.extract_lawyer_roster(doc_text)
    deterministic_heads = DocumentParser.extract_department_heads(doc_text)
    if deterministic_heads:
        ext_dept["department_heads"] = [
            {"name": name, "email": "", "phone": ""}
            for name in deterministic_heads
        ]
        print(f"[DEPARTMENT HEADS] Source-authoritative B7 roster: {', '.join(deterministic_heads)}")
    if deterministic_lawyers:
        from utils.canonical_builder import merge_lawyer_roster
        ext_lawyers = merge_lawyer_roster(deterministic_lawyers, ext_lawyers)
        print(
            f"[LAWYER ROSTER] Reconciled {len(ext_lawyers)} source lawyers "
            f"({sum(bool(lawyer.get('is_ranked')) for lawyer in ext_lawyers)} ranked)"
        )

    # v10.1: CONFIDENTIALITY GUARDRAIL — Calibrated lock
    # RULE: Respect the source document's classification. Only lock matters that have
    # EXPLICIT confidential signals. Do NOT default everything to confidential.
    # - If extraction found is_confidential=True → lock as non_publishable
    # - If extraction set publish_status to non_publishable/confidential → lock and sync is_confidential
    # - If NEITHER flag is explicitly set → KEEP the default publish_status ("publishable")
    # This prevents the bug where all 20 matters end up in Section E with 0 in Section D.
    matters_list = data_dict.get("matters", [])
    manifest = state.get("pipeline_manifest", {})
    source_labels = list(
        manifest.get("document", {}).get("source_matters", {}).get("matter_labels", [])
    )
    if source_labels:
        from utils.canonical_builder import reconcile_extracted_matters_to_source
        matters_list, register_report = reconcile_extracted_matters_to_source(
            matters_list, source_labels, doc_text, auto_recover=True
        )
        manifest["extraction_register_reconciliation"] = register_report
        print(
            f"[EXTRACTION REGISTER] passed={register_report['passed']} "
            f"selected={register_report['selected_count']}/{register_report['source_count']} "
            f"dropped={len(register_report['dropped_records'])}"
        )
    for matter in matters_list:
        if isinstance(matter, dict):
            explicitly_confidential = matter.get("is_confidential", False)
            ps = matter.get("publish_status", "confirmation_required")
            explicitly_non_pub = ps in ("non_publishable", "confidential")
            
            if ps == "confirmation_required":
                matter["confidentiality_status"] = "confirmation_required"
                matter["is_confidential"] = True  # Restrict public rendering, without asserting confirmed confidentiality.
                matter["publish_status"] = "confirmation_required"
            elif explicitly_confidential and not explicitly_non_pub:
                # Extraction said confidential but publish_status wasn't set → sync them
                matter["publish_status"] = "non_publishable"
                matter["_confidentiality_locked"] = True
            elif explicitly_non_pub:
                # Publish status explicitly non-publishable → sync is_confidential
                matter["is_confidential"] = True
                matter["_confidentiality_locked"] = True
            # else: both default → matter stays as publishable, no lock needed
    
    locked_count = sum(1 for m in matters_list if isinstance(m, dict) and m.get('_confidentiality_locked'))
    pub_count = sum(1 for m in matters_list if isinstance(m, dict) and m.get('publish_status') == 'publishable')
    print(f"[CONFIDENTIALITY GUARDRAIL v10.1] {len(matters_list)} matters: "
          f"{locked_count} locked as confidential, {pub_count} publishable")

    # =====================================================
    # v14.0 TRUST LAYER — Rule 70: Extraction Validator
    # Compare LLM-extracted matter count vs. programmatic source count.
    # If mismatch, log a WARNING — this is the #1 root cause of
    # incorrect downstream analysis (owner feedback July 2026).
    # =====================================================
    source_matters = manifest.get("document", {}).get("source_matters", {})
    source_count_known = isinstance(source_matters.get("total"), int)
    source_total = source_matters.get("total") if source_count_known else 0
    extracted_total = len(matters_list)
    
    extraction_validation = {
        "source_matter_count": source_total if source_count_known else None,
        "count_status": "known" if source_count_known else "unknown",
        "extracted_matter_count": extracted_total,
        "match": source_total > 0 and source_total == extracted_total,
        "loss_count": max(0, source_total - extracted_total),
        "over_extraction_count": max(0, extracted_total - source_total) if source_count_known else None,
        "loss_percentage": round(max(0, source_total - extracted_total) / source_total * 100, 1) if source_total > 0 else 0,
        "extracted_titles": [m.get("title", "?") for m in matters_list if isinstance(m, dict)],
    }
    
    if source_total > 0 and extracted_total < source_total:
        print(f"[MATTER LOSS WARNING] ⚠️ Source has {source_total} matters but extraction found only {extracted_total}")
        print(f"[MATTER LOSS WARNING] ⚠️ {source_total - extracted_total} matters LOST ({extraction_validation['loss_percentage']}% loss)")
        print(f"[MATTER LOSS WARNING] Source labels: {source_matters.get('matter_labels', [])}")
        print(f"[MATTER LOSS WARNING] Extracted titles: {extraction_validation['extracted_titles']}")
    elif source_total > 0 and extracted_total > source_total:
        print(f"[MATTER OVER-EXTRACTION] ❌ Source has {source_total} matters but extraction found {extracted_total}")
        print(f"[MATTER OVER-EXTRACTION] ❌ {extracted_total - source_total} unsupported matter(s) added")
    elif source_total > 0:
        print(f"[EXTRACTION VALIDATOR ✅] Source: {source_total} matters | Extracted: {extracted_total} — MATCH")
    
    # Update manifest with extraction results
    manifest["extraction"] = extraction_validation
    manifest["model_profiles"] = {
        "extraction": get_model_profile("extraction"),
        "standard": get_model_profile("standard"),
        "editorial": get_model_profile("editorial"),
        "judge": get_model_profile("judge"),
    }
    manifest["source_lawyers"] = deterministic_lawyers
    manifest.setdefault("validation", {})["extraction_match"] = extraction_validation["match"]
    manifest.setdefault("validation", {})["matter_loss"] = extraction_validation["loss_count"]

    # v24.3: Metadata Context Unification — Fallback to submission_context & doc_text if LLM extraction returned Unknown/Empty
    submission_context = state.get("submission_context", {})
    preliminary = DocumentParser.extract_chambers_preliminary_fields(doc_text)
    resolved_firm = preliminary.get("firm_name") or ext_meta.get("firm_name") or ""
    resolved_practice = preliminary.get("practice_area") or ext_meta.get("practice_area") or ""
    resolved_location = preliminary.get("jurisdiction") or ext_meta.get("location") or ""
    if preliminary.get("practice_area"):
        print(
            "[SOURCE IDENTITY] "
            f"firm='{resolved_firm}' practice='{resolved_practice}' jurisdiction='{resolved_location}'"
        )

    if not resolved_firm or resolved_firm.lower() in ["unknown", "n/a", "none"]:
        import re as _re_meta
        firm_match = _re_meta.search(r'(?:A1\s*Firm\s*name|Firm\s*name|Name\s*of\s*firm):\s*([^\n\|]+)', doc_text, _re_meta.IGNORECASE)
        if firm_match:
            resolved_firm = firm_match.group(1).strip()
        elif "ARAQUEREYNA" in doc_text.upper():
            resolved_firm = "ARAQUEREYNA"
        else:
            resolved_firm = submission_context.get("firm_name") or submission_context.get("firmName") or ""

    if not resolved_practice or resolved_practice.lower() in ["unknown", "n/a", "none"]:
        resolved_practice = submission_context.get("practice_area") or submission_context.get("practiceArea") or ""

    if not resolved_location or resolved_location.lower() in ["unknown", "n/a", "none"]:
        resolved_location = submission_context.get("jurisdiction") or submission_context.get("guideRegion") or "Global"

    return {
        "metadata": {
            "firm_name": resolved_firm,
            "practice_area": resolved_practice,
            "location": resolved_location,
            "narrative": ext_meta.get("narrative_overview", ""),
            "department": ext_dept,
            "lawyers": ext_lawyers,
            "contacts": ext_contacts,
            "filing_findings": data_dict.get("filing_findings", []),
        },
        "matters": matters_list,
        "_original_extracted_matters": [dict(m) for m in matters_list if isinstance(m, dict)],
        "pipeline_manifest": manifest,
        "current_step": "pre_flight"
    }



# =====================================================
# 2.1 PRE-FLIGHT GATE NODE (v14.1 — Rule 74)
# Runs 5 validations BEFORE any analysis or reasoning.
# If critical validations fail, pipeline HALTS.
# Owner's 5 requirements:
#   1. Reading the correct submission
#   2. Extracted all matters
#   3. Correctly distinguishes publishable/confidential
#   4. Identifies correct directory and practice
#   5. Contrasts ranking status with editorial context
# =====================================================

# 2.5 CONTEXT ENGINE NODE (8-Layer Methodology)


# 3. ANALYSIS NODE (Now thesis-driven via Editorial Reasoning Engine)



# 4. INTERROGATOR NODE

# 5. OPTIMIZATION NODE



# 6. WRITER NODE
