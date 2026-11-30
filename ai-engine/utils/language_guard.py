"""
Language Guard — v7.0 Epistemic Safety Net
==========================================
Deterministic post-processor that scans ALL text output from the pipeline
and replaces forbidden epistemic patterns with submission-scoped alternatives.

This is the LAST line of defense — even if the LLM ignores prompt instructions,
this module will catch and fix definitive claims about the firm.

"Absence of evidence is NOT evidence of absence."
"""

import re


# ─────────────────────────────────────────────
# FORBIDDEN → REPLACEMENT PATTERN PAIRS
# Order matters: more specific patterns first
# ─────────────────────────────────────────────



# ─────────────────────────────────────────────
# SUBMISSION VOICE SANITIZER (v22.0)
# Removes meta-evaluative commentary and audit voice from Chambers submission texts
# ─────────────────────────────────────────────

SUBMISSION_VOICE_REPLACEMENTS = [
    # Meta-evaluative framing
    ("For ranking purposes, the matter provides", "The engagement provides"),
    ("for ranking purposes, the matter provides", "the engagement provides"),
    ("For ranking purposes, ", ""),
    ("for ranking purposes, ", ""),
    ("For ranking purposes", ""),
    ("for ranking purposes", ""),
    
    # Audit voice in matter opening / significance
    ("This is important ranking evidence because", "The mandate addressed critical operational requirements, as"),
    ("this is important ranking evidence because", "the mandate addressed critical operational requirements, as"),
    ("is important ranking evidence because", "addressed critical operational requirements, as"),
    ("is important ranking evidence", "represents significant operational work"),
    ("Is important ranking evidence", "Represents significant operational work"),
    
    ("The defining significance of this mandate lies in", "The mandate centered on"),
    ("the defining significance of this mandate lies in", "the mandate centered on"),
    ("is the defining significance of", "is a central feature of"),
    ("The defining significance of", "The core scope of"),
    ("the defining significance of", "the core scope of"),
    
    # Meta-evidence claims
    ("This is the submission's clearest matter-led evidence", "A key demonstration of our practice"),
    ("this is the submission's clearest matter-led evidence", "a key demonstration of our practice"),
    ("This is the submission's clearest evidence", "A key demonstration of our practice"),
    ("this is the submission's clearest evidence", "a key demonstration of our practice"),
    
    ("The evidenced mandates for", "Our mandates for"),
    ("the evidenced mandates for", "our mandates for"),
    ("The evidenced mandates", "Our mandates"),
    ("the evidenced mandates", "our mandates"),
    
    ("This matter demonstrates", "The engagement involved"),
    ("this matter demonstrates", "the engagement involved"),
    ("The matter demonstrates", "The engagement involved"),
    ("the matter demonstrates", "the engagement involved"),
    
    ("provides the submission with concrete evidence", "provides documented experience"),
    ("provides the submission with evidence", "provides documented experience"),
    ("provides the submission with", "provides"),
    ("Provides the submission with", "Provides"),
    
    ("reinforces the practice's identity", "reinforces our operational focus"),
    ("reinforces the practice's operational-governance identity", "reinforces our operational governance advisory"),
    ("The submitted work connects", "Our work connects"),
    ("the submitted work connects", "our work connects"),
    ("is significant to the submission narrative because", "is significant because"),
    ("Is significant to the submission narrative because", "Is significant because"),
    
    ("provides concrete evidence of institutional change", "established meaningful institutional governance"),
    ("Provides concrete evidence of institutional change", "Established meaningful institutional governance"),
]


def sanitize_submission_voice(text: str) -> str:
    """v22.0: Strip all meta-evaluative, audit-voice artifacts from submission text.
    
    Guarantees that phrases like 'for ranking purposes', 'this matter demonstrates',
    or 'on the present three-matter record' never reach the final Chambers DOCX.
    """
    if not isinstance(text, str) or not text:
        return text
    
    result = text
    
    # Regex cleans for dynamic patterns like 'on the present X-matter record'
    result = re.sub(
        r'(?i)\bOn the present\s+(?:\w+|\d+)-matter record,?\s*(?:however,?\s*)?',
        '',
        result
    )
    result = re.sub(
        r'(?i)\bon the present\s+(?:\w+|\d+)-matter record,?\s*(?:however,?\s*)?',
        '',
        result
    )
    result = re.sub(
        r'(?i)(?:while\s+)?(?:the\s+)?available\s+mandate\s+record\s+does\s+not\s+state\s+[^.!?]*[.!?]?',
        '',
        result
    )
    result = re.sub(
        r'(?i)(?:while\s+)?(?:the\s+)?available\s+(?:evidence|record|dossier|documentation)\s+does\s+not\s+(?:state|disclose|contain|provide)\s+[^.!?]*[.!?]?',
        '',
        result
    )
    result = re.sub(
        r'(?i)(?:although\s+|while\s+)?no\s+discrete\s+matter\s+value\s+has\s+been\s+specified[^.!?]*[.!?]?',
        '',
        result
    )
    result = re.sub(
        r'(?i)(?:although\s+|while\s+)?monetary\s+amounts\s+are\s+not\s+stated[^.!?]*[.!?]?',
        '',
        result
    )
    result = re.sub(
        r'(?i)\[(?:Relevance|Strategic Tier|Confirm|Pending|Dilution Risk|Off-Category)[^\]]*\]',
        '',
        result
    )
    
    # Transform meta-audit phrases to natural firm voice
    result = re.sub(r'(?i)\b(?:The matter|The engagement|The proceeding)\s+is\s+recorded\s+as\s+ongoing\b', 'The engagement remains ongoing', result)
    result = re.sub(r'(?i),?\s*but\s+does\s+not\s+provide\s+a\s+(?:monetary\s+value|formal\s+current\s+status|matter\s+value)[^.]*\.', '.', result)
    result = re.sub(r'(?i)\bThe\s+documented\s+result\s+should\s+therefore\s+be\s+limited\s+to[^.]*\.', '', result)
    result = re.sub(r'(?i);\s*the\s+avoidance\s+of\s+[^.]*is\s+a\s+documented\s+interim\s+result[^.]*', '', result)
    result = re.sub(r'(?i);\s*the\s+constitutional\s+relief\s+is\s+a\s+decisive\s+procedural\s+result,\s*while\s+the\s+ultimate\s+outcome[^.]*', '. The constitutional amparo restored key procedural protections, with the defense remaining active.', result)
    
    # Strip trailing or semicolon audit caveats
    result = re.sub(r'(?i);\s*(?:no completion or approval should be inferred|the ultimate (?:merits )?outcome is not stated|it does not state a final conclusion[^.]*|without claiming a final decision[^.]*)', '', result)
    result = re.sub(r'(?i),\s*(?:while the ultimate (?:merits )?outcome is not stated|so these results are interim operational outcomes[^.]*)', '', result)
    
    # Sentence-level audit voice filter
    audit_voice_pat = re.compile(
        r'(?i)(?:\b(?:the (?:submitted )?(?:source|narrative|dossier|record)|this record|the available (?:record|evidence))\s+(?:narrative\s+)?(?:refers|characterises|characterizes|identifies|distinguishes|separately records|does not|doesn\'t|gives no|contains no|does not report|does not provide|does not define|does not state|states|describes|records|reports)\b|'
        r'\bno (?:completion|approval|result|outcome|final decision) should be inferred\b|'
        r'\b(?:the )?(?:ultimate|final) (?:merits )?(?:result|outcome) is not stated\b|'
        r'\bwithout claiming a final decision\b|'
        r'\bso the matter should be presented as\b|'
        r'\bit does not identify that figure as\b|'
        r'\bthe narrative therefore records\b|'
        r'\bdoes not provide a matter value\b|'
        r'\bdoes not define that economic concept\b|'
        r'\bno discrete matter value has been specified\b|'
        r'\bmonetary amounts are not stated\b)'
    )
    sentences = re.split(r'(?<=[.!?])\s+', result)
    clean_sents = []
    for sent in sentences:
        s = sent.strip()
        if not s:
            continue
        if audit_voice_pat.search(s):
            sub_part = re.sub(r'(?i);\s*no completion or approval should be inferred.*', '', s).strip()
            if not audit_voice_pat.search(sub_part) and len(sub_part.split()) >= 6:
                if not sub_part.endswith('.'): sub_part += '.'
                clean_sents.append(sub_part)
            continue
        clean_sents.append(s)
    result = ' '.join(clean_sents).strip()
    
    # Static string replacements
    for forbidden, replacement in SUBMISSION_VOICE_REPLACEMENTS:
        result = result.replace(forbidden, replacement)
    
    # Clean up double spaces or awkward leading commas resulting from removals
    result = re.sub(r'  +', ' ', result)
    result = re.sub(r'\(\s*,', '(', result)
    result = re.sub(r'^\s*,\s*', '', result)
    result = re.sub(r'\.\s*,\s*', '. ', result)
    
    return result.strip()






