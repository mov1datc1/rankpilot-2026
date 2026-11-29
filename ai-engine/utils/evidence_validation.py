"""Fail-closed validation for canonical submissions and generated claims."""

import re
from typing import Any, List, Mapping, Optional











def classify_matter_cross_border(matter: Mapping[str, Any]) -> Optional[bool]:
    """Return explicit source cross-border status, preserving ``False``.

    Chambers forms commonly store the answer ``No`` in the jurisdictions field.
    Treating that non-empty string as truthy previously turned domestic matters
    into cross-border evidence. ``None`` means that the source did not answer;
    callers may then use a conservative secondary inference if appropriate.
    """

    negative = re.compile(
        r"^(?:no\b.*|none\b.*|false\b.*|0\b.*|n\s*/?\s*a\b.*|"
        r"not applicable\b.*|not stated\b.*|not (?:a )?cross[- ]border\b.*|"
        r"domestic(?:\s+only)?\b.*)$",
        re.IGNORECASE,
    )
    positive = re.compile(r"^(?:yes|true|y)\b", re.IGNORECASE)
    classifications: List[bool] = []
    for key in ("is_cross_border", "cross_border_jurisdictions"):
        value = matter.get(key)
        if isinstance(value, bool):
            classifications.append(value)
            continue
        normalized = str(value or "").strip()
        if not normalized:
            continue
        if negative.match(normalized):
            classifications.append(False)
        elif positive.match(normalized) or normalized:
            classifications.append(True)

    if True in classifications:
        return True
    if False in classifications:
        return False
    return None












def strip_carpentry_and_labels(text: str) -> str:
    """Ensure Zero Carpentry by stripping any visible field labels or markdown scaffolding."""
    if not text:
        return ""
    # Strip markdown bold or plain mechanism headers
    cleaned = re.sub(
        r'(?i)(?:\*\*)?(?:IMPACT|HERO STATEMENT|EXECUTION|THE HEROES|BACKGROUND|CHALLENGE|RESULT|STRATEGY|OUTCOME|TEAM):\s*(?:\*\*)?\s*',
        '',
        text
    )
    # Check paragraphs: if first paragraph is just a standalone client line
    paras = [p.strip() for p in cleaned.split("\n\n") if p.strip()]
    if paras:
        first = paras[0]
        client_label_match = re.match(
            r'^(?:\*\*)?(?:client|name of client|cliente|d2\s*summary|e2\s*summary|summary\s*of\s*matter|resumen)(?:\*\*)?\s*:\s*(.+)$',
            first,
            re.IGNORECASE
        )
        if client_label_match:
            client_val = client_label_match.group(1).strip()
            paras = paras[1:]
            if paras:
                tokens = [t for t in re.split(r'[\s,\.]+', client_val) if len(t) > 3 and t.lower() not in ('group', 'company', 'corp', 'de', 'cv', 'sa', 'mexico', 'operaciones')]
                rest_text = " ".join(paras).lower()
                if not any(tok.lower() in rest_text for tok in tokens) and len(tokens) > 0:
                    first_p = paras[0]
                    if not first_p.lower().startswith("representing") and not first_p.lower().startswith("acting for"):
                        paras[0] = f"Representing {client_val}, {first_p[0].lower()}{first_p[1:]}"
            else:
                paras = [f"Ramos Castillo advised {client_val} on the strategic execution of this mandate."]
        cleaned = "\n\n".join(paras)

    # Strip any remaining inline "Client: ...", "D2: ...", etc. at line starts
    cleaned = re.sub(
        r'(?im)^\s*(?:\*\*)?(?:client|name of client|cliente|d2\s*summary|e2\s*summary|summary\s*of\s*matter|resumen|matter\s*summary)(?:\*\*)?\s*:\s*',
        '',
        cleaned
    )
    return cleaned.strip()




