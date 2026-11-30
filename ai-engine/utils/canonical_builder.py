"""Build the immutable canonical submission from deterministic and extracted data."""

import re
import unicodedata
from typing import Dict, List, Tuple

from utils.evidence_validation import classify_matter_cross_border
from utils.doc_parser import DocumentParser




def merge_lawyer_roster(source_lawyers: List[Dict], extracted_lawyers: List[Dict]) -> List[Dict]:
    """Make the deterministic B9 roster authoritative while retaining safe detail."""

    def normalized(value: str) -> str:
        plain = unicodedata.normalize("NFKD", value or "")
        return re.sub(r"[^a-z0-9]+", " ", plain.encode("ascii", "ignore").decode().lower()).strip()

    extracted_by_name = {
        normalized(str(item.get("name") or "")): item
        for item in extracted_lawyers
        if item.get("name")
    }
    merged = []
    for source in source_lawyers:
        key = normalized(str(source.get("name") or ""))
        model = dict(extracted_by_name.get(key, {}))
        model["name"] = source.get("name")
        model["is_ranked"] = source.get("is_ranked")
        model["current_ranking"] = (
            source.get("current_ranking") or model.get("current_ranking")
        )
        if source.get("is_partner") is not None:
            model["is_partner"] = source.get("is_partner")
        model["source_excerpt"] = source.get("source_excerpt", "")
        merged.append(model)
    return merged


def reconcile_extracted_matters_to_source(
    extracted_matters: List[Dict], source_labels: List[str], source_text: str, auto_recover: bool = False
) -> Tuple[List[Dict], Dict]:
    """Select exactly one grounded extraction record per numbered source label."""

    def normalized_label(value: str) -> str:
        match = re.search(
            r"(publishable|confidential|non[- ]publishable)\s+matter\s+(\d+)",
            value or "",
            re.I,
        )
        if not match:
            return ""
        kind = match.group(1).casefold().replace(" ", "-")
        return f"{kind}:{int(match.group(2))}"

    expected = [(label, normalized_label(label)) for label in source_labels]
    sections = DocumentParser.extract_numbered_matter_sections(source_text)
    d0_e0_statuses = DocumentParser.extract_d0_e0_client_statuses(source_text)
    selected: List[Dict] = []
    used_indices = set()
    missing = []
    duplicate_labels = []

    for exact_label, key in expected:
        candidates = [
            (index, matter)
            for index, matter in enumerate(extracted_matters)
            if normalized_label(str(matter.get("source_label") or "")) == key
        ]
        source_span = str(sections.get(exact_label.casefold(), {}).get("text") or "").casefold()

        # Fallback 1: Match unused extracted matter whose client name appears in source_span
        if not candidates and source_span:
            for index, matter in enumerate(extracted_matters):
                if index in used_indices:
                    continue
                c_name = str(matter.get("client") or "").strip().casefold()
                if c_name and len(c_name) > 3 and c_name in source_span:
                    candidates.append((index, matter))
                    break

        # Fallback 2: Synthesize grounded matter directly from deterministic source section fields if auto_recover is requested
        if not candidates and auto_recover:
            section_text = str(sections.get(exact_label.casefold(), {}).get("text") or "")
            if section_text:
                source_fields = DocumentParser.extract_matter_fields(section_text)
                inferred_client = str(source_fields.get("client") or "").strip()
                if not inferred_client:
                    summary_text = str(source_fields.get("summary") or "").strip()
                    if summary_text:
                        inferred_client = summary_text.split(".")[0][:60].strip()
                    else:
                        inferred_client = f"Matter ({exact_label})"
                synthesized = {
                    "title": inferred_client,
                    "client": inferred_client,
                    "summary": source_fields.get("summary") or "",
                    "significance": "Matter retained from source document.",
                    "lead_partner": source_fields.get("lead_partner") or "",
                    "matter_value": source_fields.get("matter_value") or "",
                    "team_members": source_fields.get("team_members") or "",
                    "other_firms": source_fields.get("other_firms") or "",
                    "completion_date": source_fields.get("completion_date") or "",
                    "source_label": exact_label,
                    "source_excerpt": section_text,
                }
                candidates.append((-1, synthesized))
                print(f"[RECONCILIATION RECOVERY] Synthesized grounded matter for {exact_label} from source text (client: {inferred_client!r})")

        if not candidates:
            missing.append(exact_label)
            continue
        if len(candidates) > 1:
            duplicate_labels.append(exact_label)
        index, chosen = max(
            candidates,
            key=lambda item: (
                bool(str(item[1].get("client") or "").strip())
                and str(item[1].get("client") or "").casefold() in source_span,
                bool(str(item[1].get("source_excerpt") or "").strip())
                and str(item[1].get("source_excerpt") or "").strip() in source_text,
                -item[0],
            ),
        )
        if index >= 0:
            used_indices.add(index)
        grounded = dict(chosen)
        grounded["source_label"] = exact_label
        section_text = str(sections.get(exact_label.casefold(), {}).get("text") or "")
        source_fields = DocumentParser.extract_matter_fields(section_text)
        observed = set(source_fields.pop("_observed_field_numbers", []))
        field_numbers = {
            "client": 1,
            "summary": 2,
            "matter_value": 3,
            "cross_border_jurisdictions": 4,
            "lead_partner": 5,
            "team_members": 6,
            "other_firms": 7,
            "completion_date": 8,
        }
        for field, value in source_fields.items():
            if field in field_numbers:
                if value or field_numbers[field] in observed:
                    grounded[field] = value
            else:
                grounded[field] = value
        
        # v26.24: Auto-recover client name if missing, "Unknown client", or placeholder
        raw_client = str(grounded.get("client") or "").strip()
        from core.docx_cloner import _is_placeholder_client
        if not raw_client or raw_client.casefold() in {"unknown client", "unknown", "n/a", "not provided"} or _is_placeholder_client(raw_client):
            summary_candidate = str(grounded.get("summary") or section_text).strip()
            match_client = re.search(r'^(?:Client:\s*)?([A-Z0-9\s,\.\-&]{2,40}?)(?:\.|\s+–|\s+-|\s+is a\b|\s+es una\b|\s+was hired\b)', summary_candidate)
            if match_client:
                cand = match_client.group(1).strip()
                if cand and cand.casefold() not in {"this will be", "confidential", "publishable", "summary of matter", "our firm", "d2 summary", "e2 summary"}:
                    grounded["client"] = cand
        grounded["source_excerpt"] = section_text
        sec_conf_status = sections.get(exact_label.casefold(), {}).get("confidentiality_status")
        field_conf_status = source_fields.get("confidentiality_status")
        if exact_label.casefold().startswith("confidential") or exact_label.casefold().startswith("non-publishable"):
            conf_status = "confidential"
        elif field_conf_status == "confidential":
            conf_status = "confidential"
        elif sec_conf_status == "confirmation_required":
            conf_status = "confirmation_required"
        elif exact_label.casefold().startswith("publishable"):
            conf_status = "publishable"
        else:
            conf_status = field_conf_status or sec_conf_status or "confirmation_required"

        is_conf = (conf_status == "confidential")
        is_unconfirmed = (conf_status == "confirmation_required")
        grounded["confidentiality_status"] = conf_status
        grounded["confidentialityStatus"] = conf_status
        grounded["confidentialityConfirmed"] = not is_unconfirmed
        grounded["is_confidential"] = is_conf
        grounded["publish_status"] = "confidential" if is_conf else ("confirmation_required" if is_unconfirmed else "publishable")
        grounded["_confidentiality_locked"] = is_conf
        val_conflict = source_fields.get("value_conflict") or chosen.get("value_conflict") or chosen.get("valueConflict")
        if val_conflict:
            grounded["value_conflict"] = val_conflict
            grounded["valueConflict"] = val_conflict
        jurisdiction = str(source_fields.get("cross_border_jurisdictions") or "").strip()
        if jurisdiction:
            # The explicit D4/E4 source answer is authoritative. Classify it
            # in isolation so a stale model boolean cannot overrule values such
            # as ``No.`` or ``Not applicable.`` through truthiness.
            grounded["is_cross_border"] = classify_matter_cross_border({
                "cross_border_jurisdictions": jurisdiction,
            }) is True
        else:
            grounded["is_cross_border"] = None

        client_key = str(grounded.get("client") or "").strip().casefold()
        new_client_raw = str(
            source_fields.get("new_client_status")
            or d0_e0_statuses.get(exact_label.casefold())
            or (d0_e0_statuses.get(client_key) if client_key else "")
            or ""
        ).strip()
        if new_client_raw:
            grounded["is_new_client"] = re.search(r'\byes\b|\bsí\b|\bsi\b|\bnew\b', new_client_raw, re.I) is not None
        else:
            grounded["is_new_client"] = None
        selected.append(grounded)

    dropped = [
        str(matter.get("source_label") or matter.get("client") or f"record-{index + 1}")
        for index, matter in enumerate(extracted_matters)
        if index not in used_indices
    ]
    report = {
        "passed": not missing and len(selected) == len(source_labels),
        "source_count": len(source_labels),
        "selected_count": len(selected),
        "missing_labels": missing,
        "duplicate_labels": duplicate_labels,
        "dropped_records": dropped,
    }
    return selected, report






