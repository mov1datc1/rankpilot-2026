"""One code check of every generated text against the case's confirmed facts (v1.0.131).

Root-cause inventory of 30 Nov 2026 (172 final-judge defects in 16 saved verdicts and two
probes): about 107 of about 140 were facts the application already held in structured form
(core/fact_sheet.py). The sheet reached the writers as prompt text only, and the final judge
was the one place that compared the prose with it, after every paid step. The same fact was
also written by several independent pieces of code.

This module is the code comparison. It interprets no legal substance: each check reads a
structured fact (publication, lead roles, the source's own sentences about who did an act,
declared and verified rankings, confirmed headship, contested facts) and reports a sentence
that contradicts it, with the exact correction. Each finding names the field that owns it,
so the writer of that field rewrites it before any review (blocking).

    findings(package, strategy, development) -> Submission fields (B9, B10, C2, matters, categories)
    audit_findings(package, development, slots) -> Audit slots (Spanish)
"""
import re

from core.role_evidence import identity

VERSION = 'fact-check-v1'

SENTENCE = re.compile(r'(?<=[.!?;])\s+|\n+')

# ---- source facts derived in code (no model reading) ------------------------------------------

# A sentence of the source where the team, the firm or "we" did the work.
TEAM_ACT = re.compile(r"\b(?:we|our\s+(?:[\w-]+\s+){0,3}?(?:team|firm)(?:\s+of\s+\w+)?|the\s+(?:[\w-]+\s+){0,3}?team(?:\s+of\s+\w+)?|the\s+firm|the\s+department)\s*:?\s+(?:also\s+|then\s+|successfully\s+|jointly\s+)?"
                      r"(?:argu|advanc|draft|develop|prepar|present|submit|fil|fram|built|build|rais|assert|contend|challeng|design|analy[sz]|obtain|secur|defend|litigat|negotiat|structur|initiat|launch|brought|bring|lodg|promot|request|achiev)\w*", re.I)
SOURCE_KEYS = ('summary', 'source_excerpt', 'rawNotes', 'otherInfo', 'description')


def source_text(matter):
    return ' '.join(str(matter.get(k) or '') for k in SOURCE_KEYS)


def team_acts(matter):
    """The source's sentences in which the team or the firm did the work (at most three)."""
    out = []
    # v1.0.135: a source that writes the team's work as a list ("The team:" and one act per line)
    # is read as one sentence; until now it gave no team act, so a team member's profile had
    # nothing to state and stayed generic.
    text = re.sub(r',\s*\n+\s*', ', ', re.sub(r':\s*\n+\s*', ': ', source_text(matter)))
    for sentence in SENTENCE.split(text):
        sentence = ' '.join(sentence.split())
        if sentence and TEAM_ACT.search(sentence) and sentence not in out:
            out.append(' '.join(sentence.split()[:45]))
    return out[:3]


def person_acts(matter, name):
    """True when the source itself makes this lawyer the author of an act in the matter."""
    parts = [p for p in str(name or '').split() if len(p) > 2]
    if not parts:
        return False
    surname = re.escape(parts[-1])
    return bool(re.search(surname + r"\s+(?:also\s+|personally\s+)?(?:argu|draft|prepar|present|develop|fram|fil|submit|conduct|direct|negotiat|plead|appear)\w*",
                          source_text(matter), re.I))


def declared_ranked(value):
    value = str(value or '').strip()
    if not value or re.search(r'\b(?:not|un|no|sin|non)[\s-]*(?:ranked|rankead|clasificad)|\bunranked\b|^(?:n/?a|none|no|-)$', value, re.I):
        return False
    return bool(re.search(r'\branked\b|\brankead|\bband\s*\d|\btier\s*\d|\bstar\b|\beminent\b|\bleading\b|senior\s+statesp|up\s+and\s+coming|associates?\s+to\s+watch|\byes\b|^y$', value, re.I))


def verified(package):
    return str((package.get('ranking_verification') or {}).get('status') or '').startswith('verified')


def _profile(package, name):
    key = identity(name)
    return next((p for p in package.get('lawyers', []) if identity(p.get('name') or p.get('fullName')) == key), {})


def _sentences(text):
    return [s.strip() for s in SENTENCE.split(str(text or '')) if s.strip()]


def _finding(family, path, fault):
    return {'family': family, 'path': path, 'fault': fault, 'version': VERSION}


# ---- Submission checks (English) --------------------------------------------------------------

LEAD_ALONE_VERB = re.compile(r"(?<![\w-])(?:leads|led|leading|heads|headed)\b(?![\s-]+(?:by|with|alongside|together|jointly))", re.I)
CO_LEAD = re.compile(r"\bco-?lead\w*|\bjointly\b|\btogether with\b|\balongside\b|\bwith\s+[A-Z][\w'’-]+\s+[A-Z]", re.I)
# The person made the author of the team's work: a participle hung on the lead role, or the act with the person as subject.
AUTHORED = re.compile(r"\b(?:lead|leads|led|leading|direct\w*|head\w*|coordinat\w*|oversee\w*|oversaw|steer\w*)\b[^.;]{0,160}?,\s*"
                      r"(?P<act>(?:advanc|argu|draft|develop|prepar|present|submitt|fil|fram|build|rais|assert|contend|design|analy[sz])ing\b[^.;,]{0,60})", re.I)
ABSENCE = re.compile(r"\b(?:does|do)\s+not\s+(?:currently\s+)?(?:appear|feature)|\b(?:is|are)\s+(?:currently\s+)?(?:not\s+(?:ranked|listed|included|covered)|unranked|absent)\b|"
                     r"\bnot\s+(?:currently\s+)?(?:ranked|listed)\s+in\b|\babsent\s+from\s+the\s+(?:table|ranking|guide)\b|\bthe\s+current\s+table\s+(?:shows|lists|places)\b", re.I)
ENTRY = re.compile(r"\bentry[- ]?(?:band|level|tier)\b|\bfirst[- ]time\b|\binitial\s+(?:ranking|recognition|listing)\b|\bnew\s+entr", re.I)
CATEGORY_QUESTION = re.compile(r"(?:confirm\w*|determin\w*|verific\w*|establish\w*|aclarar|precisar)[^.;]{0,60}?(?:categor[ií]a|category)[^.;]{0,40}?(?:aplicable|applicable|applies|aplica)|(?:categor[ií]a|category)\s+(?:individual\s+)?(?:aplicable|applicable)\s+(?:a|to)\s+(?:los\s+)?(?:asociad\w+|associates?)", re.I)
HEAD_WORDS = re.compile(r"\bheads?\b|\bheaded\b|\bhead\s+of\b|\bleads?\s+the\s+(?:department|practice|team)\b", re.I)


def public_fields(development, skip_b9_c2=False):
    fields = {}
    if not skip_b9_c2:
        fields['c2'] = development.get('c2', '')
        for i, c in enumerate(development.get('candidates', [])):
            fields[f'candidates/{i}/submission_bio'] = c.get('submission_bio', '')
    fields['b10'] = development.get('b10', '')
    for i, m in enumerate(development.get('matters', [])):
        fields[f'matters/{i}/text'] = m.get('text', '')
    return fields


def _confidential_names(package):
    from core.client_identity import register_names, clean_name
    names = {}
    for m in package.get('matters', []):
        from core.fact_sheet import publication
        if publication(m) != 'confidential':
            continue
        for raw in register_names(m)[:1] + list(m.get('client_other_names') or []):
            name = clean_name(raw)
            if len(name) >= 4 and name[:1].isupper():
                names[name] = m.get('id')
    return names


def _matter_of_field(development, path):
    if path.startswith('matters/'):
        return (development.get('matters') or [{}])[int(path.split('/')[1])].get('matter_id')
    return None


def findings(package, strategy, development, skip_b9_c2=False):
    """Findings on the Submission fields. skip_b9_c2: the final stage writes them later."""
    from core.fact_sheet import lead_scope, department_heads, listed_names
    out = []
    fields = public_fields(development, skip_b9_c2)
    register = {m.get('id'): m for m in package.get('matters', [])}
    candidates = development.get('candidates', [])

    # 1. Privacy: confidential client names in B9/B10/C2 (section D/E text is the renderer's).
    names = _confidential_names(package)
    for path, text in fields.items():
        if path.startswith('matters/'):
            continue
        for name in names:
            if re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', text):
                out.append(_finding('privacy', path, f'Names the confidential client "{name}". Write "a confidential client" (described by its kind) and keep the legal work.'))
    # (v1.0.134, norm, confidentiality: until v1.0.133 a check here rejected "substantial" or
    # "significant" for a confidential amount. The owner's rule is the opposite: a qualitative
    # characterisation the source supports is how a confidential figure keeps its value.)
    # 1c. Privacy: figures of a confidential mandate (existing postcondition).
    from core.public_privacy import public_privacy_findings
    for f in public_privacy_findings(package, strategy, development):
        if f['path'] in fields:
            out.append(_finding('privacy', f['path'], 'Prints figures of confidential mandate ' + str(f['matter_id'])[:8] + ': keep the figures out of public prose and state the scale qualitatively ("substantial", "a multi-jurisdictional mandate").'))

    # 2. Actor: lead verbs against the lead roles; the team's acts never become the person's.
    for path, text in fields.items():
        subject = candidates[int(path.split('/')[1])].get('name') if path.startswith('candidates/') else None
        for sentence in _sentences(text):
            scope = lead_scope(sentence, package, subject)
            if scope == 'shared' and LEAD_ALONE_VERB.search(sentence) and not CO_LEAD.search(sentence):
                out.append(_finding('actor', path, f'Says a co-led mandate is led alone ("{sentence[:140]}"): write "co-leads" and name the co-lead.'))
            elif scope == 'alone' and re.search(r'\bco-?lead', sentence, re.I):
                out.append(_finding('actor', path, f'Says a mandate this lawyer leads alone is co-led ("{sentence[:140]}"): write "leads".'))
    for i, c in enumerate(candidates):
        path = f'candidates/{i}/submission_bio'
        if path not in fields or c.get('recommendation') != 'present':
            continue
        ids = [p.get('matter_id') for p in c.get('finale_proofs') or []] or [s.get('matter_id') for s in c.get('supporting_matters') or []]
        team = [register.get(mid, {}) for mid in ids if team_acts(register.get(mid, {}))]
        if team and not any(person_acts(m, c.get('name')) for m in team):
            for m in AUTHORED.finditer(c.get('submission_bio') or ''):
                out.append(_finding('actor', path, f'Makes {c.get("name")} the author of work the source attributes to the team ("{m.group("act").strip()}"): keep the lawyer as the one who leads and state that the team did that work.'))

    for i, draft in enumerate(development.get('matters', [])):
        matter = register.get(draft.get('matter_id'), {})
        leads = [n for n in listed_names(matter.get('leadPartner') or matter.get('lead_partner')) if n]
        if team_acts(matter) and leads and not any(person_acts(matter, n) for n in leads):
            for m in AUTHORED.finditer(draft.get('text') or ''):
                out.append(_finding('actor', f'matters/{i}/text', f'Makes the lead lawyers the authors of work the source attributes to the team ("{m.group("act").strip()}"): state the firm\'s work first and then who led the mandate and who took part.'))
    # 3. Ranking: a lawyer the firm declares ranked is never proposed for an entry band;
    #    an unverified table is never stated as a fact.
    for i, c in enumerate(candidates):
        declared = _profile(package, c.get('name')).get('current_ranking') or _profile(package, c.get('name')).get('currentRank')
        if declared_ranked(declared) and ENTRY.search(str(c.get('suggested_ranking') or '')):
            out.append(_finding('ranking', f'candidates/{i}/suggested_ranking',
                                f'{c.get("name")} is declared ranked by the firm ("{declared}"), yet the category is "{c.get("suggested_ranking")}". A lawyer declared ranked is never proposed for an entry band: maintain the declared position or state the category the evidence supports.'))
    if not verified(package):
        for path in ('c2', 'b10'):
            for m in ABSENCE.finditer(fields.get(path, '')):
                out.append(_finding('ranking', path, f'States an unverified directory table as a fact ("{m.group(0)}"). The table was not verified: speak of the firm\'s own reading ("we consider that ...").'))

    # 4. C2 petition (final-stage checks are the one implementation).
    if 'c2' in fields:
        from core.finale import MOVEMENT, petitions
        from core.editorial_construction import aspiration_faults
        moves = MOVEMENT.findall(fields['c2']) + petitions(package, fields['c2'])
        if moves:
            out.append(_finding('petition', 'c2', 'C2 asks for a movement or for recognition ("' + '", "'.join(moves[:3]) + '"): conclude on the standing the evidence shows, never a band to reach or a request.'))
        out.extend(_finding('petition', 'c2', f) for f in aspiration_faults(package, {'c2': fields['c2']}))

    # 5. Identity: a head named only incompletely is never the fully named lawyer.
    for head in department_heads(package):
        for longer in head.get('not_confirmed_as') or []:
            for path in ('b10', 'c2'):
                for sentence in _sentences(fields.get(path, '')):
                    if longer in sentence and HEAD_WORDS.search(sentence):
                        out.append(_finding('identity', path, f'Says {longer} heads the department, but the form names the head only as "{head["name"]}" and does not confirm it is the same person: state what {longer} leads in the mandates instead.'))

    # 6a. A form's jurisdiction list is never a claim about where the work happened.
    for i, draft in enumerate(development.get('matters', [])):
        for fault in form_enumeration_faults(package, [draft]):
            out.append(_finding('form', f'matters/{i}/text', fault))

    # 6. Contested facts: no Submission text states either version.
    for i, draft in enumerate(development.get('matters', [])):
        matter = register.get(draft.get('matter_id'), {})
        for conflict in matter.get('contested_facts') or []:
            hits = contested_terms(conflict, draft.get('text', ''), party_words(package, matter))
            if hits:
                out.append(_finding('conflict', f'matters/{i}/text', 'States a contested fact ("' + '", "'.join(hits[:3]) + '") which the source gives in two incompatible versions: state neither version of that one fact and keep every other supported fact and legal characterisation of the mandate.'))
    return _unique(out)


# A contested fact is a forum, a legal basis, an outcome or a date. Only the words that name
# one of those can state a version; context words of a long quote ("major", "works") cannot.
CONTESTED_TERMS = set(('treaty investment bilateral sovereign institutional commercial contractual constitutional administrative '
                       'chamber commerce paris london geneva madrid miami washington hague stockholm singapore '
                       'amparo nullity annulment enforcement settlement settled award awarded dismissed upheld granted '
                       'denied withdrawn won lost favourable favorable unfavourable unfavorable').split())


def party_words(package, matter):
    """The words of the names of a mandate's constant parties: the firm and the client under
    every name the register holds for it.

    v1.0.137. A word in capitals counts as a version of a contested fact because institutions
    are written that way (ICC, ICSID). A firm or a client written in capitals is not an
    institution and is never the fact in dispute: in a real case (4 Dec 2026) the two passages
    disagreed on whether a mandate had concluded, only one of them named the firm, and every
    narrative that named the firm was reported as stating a contested fact, rewritten once
    more and reported again."""
    names = [(package or {}).get('firm_name'), (matter or {}).get('client_name'), (matter or {}).get('client'),
             *((matter or {}).get('client_other_names') or [])]
    return {w.lower() for name in names for w in re.findall(r"[A-Za-z][\w'-]+", str(name or ''))}


def _distinct(a, b, parties=()):
    def terms(text):
        words = re.findall(r"[A-Za-z][\w'-]+", str(text or ''))
        return {w for w in words if (w.isupper() and len(w) >= 3 and w.lower() not in parties)
                or w.lower() in CONTESTED_TERMS or re.fullmatch(r'(?:19|20)\d\d', w)}
    wa, lower_b = terms(a), {w.lower() for w in terms(b)}
    return [w for w in wa if w.lower() not in lower_b]


def contested_terms(conflict, text, parties=()):
    """Words of either version of a contested fact that the text uses (one is enough: the
    fact sheet rule is that no Submission section states EITHER version). `parties` are the
    words of the firm's and the client's names (party_words): they name who, never a version."""
    a, b = conflict.get('quote_a') or conflict.get('version_a'), conflict.get('quote_b') or conflict.get('version_b')
    found = []
    for mine, other in ((a, b), (b, a)):
        found += [w for w in _distinct(mine, other, parties) if re.search(r'(?<!\w)' + re.escape(w) + r'(?!\w)', str(text or ''), re.I) and w not in found]
    return found


_contested_hits = contested_terms

# (v1.0.134: neutralize_contested, which deleted from a narrative every word of either version
# of a discrepancy, is retired. It turned "treaty arbitration ... international investment
# law" into "arbitration ... international law": supported information removed so that a text
# would pass, which the norm forbids.)


# A form cell that lists jurisdictions ("Yes – Norland, Sudria, Westmark, Eastvale")
# says which jurisdictions the matter involves, not that the work happened in each of them.
def form_enumeration_faults(package, matters):
    """Narrative sentences that turn the form's jurisdiction list into a claim about the work
    (v1.0.131 final run: "advancing enforcement across" all four listed jurisdictions when the
    narrative places the attachment proceedings in one of them)."""
    register = {m.get('id'): m for m in (package or {}).get('matters', [])}
    faults = []
    for item in matters:
        source = register.get(item.get('matter_id'), {})
        cell = str(source.get('crossBorder') or source.get('cross_border') or '')
        places = [p.strip(' .') for p in re.split(r',|\band\b|;|/', re.sub(r'^\s*(?:yes|s[ií])\s*[-–—:]\s*', '', cell, flags=re.I)) if len(p.strip(' .')) >= 3]
        if len(places) < 3:
            continue
        narrative = ' '.join(str(source.get(k) or '') for k in ('summary', 'description', 'rawNotes')).replace(cell, ' ')
        for sentence in _sentences(item.get('text')):
            named = [p for p in places if re.search(r'(?<!\w)' + re.escape(p) + r'(?!\w)', sentence, re.I)]
            if len(named) < 3:
                continue
            backed = any(sum(1 for p in named if re.search(r'(?<!\w)' + re.escape(p) + r'(?!\w)', s, re.I)) >= len(named) for s in _sentences(narrative))
            if not backed:
                label = source.get('client_name') or source.get('client') or item.get('matter_id')
                faults.append(f'{label}: "{sentence[:160]}" turns the form\'s list of jurisdictions ({", ".join(places)}) into a claim about where the work happened. '
                              'The list says which jurisdictions the matter involves: state an act only where the narrative places it.')
    return faults


def _requested_for(sentence, subject, package):
    """The categories a request sentence asks for THIS lawyer. One sentence often asks for
    several people ("Ms A deserves Band 1, Ms B should be listed in Band 2 and Ms C ... associate
    to watch"): each category belongs to the lawyer named last before it, by a word of their
    name that no other lawyer shares."""
    from core.fact_sheet import _CATEGORY
    names = [identity(p.get('name') or p.get('fullName') or '') for p in package.get('lawyers', [])]
    counts = {}
    for n in names:
        for w in set(n.split()):
            counts[w] = counts.get(w, 0) + 1
    folded = identity(sentence)
    spots = []
    for n in names:
        for w in [w for w in n.split() if len(w) >= 4 and counts.get(w) == 1]:
            spots += [(m.start(), n) for m in re.finditer(r'(?<!\w)' + re.escape(w) + r'(?!\w)', folded)]
    out = []
    for m in _CATEGORY.finditer(sentence):
        at = len(identity(sentence[:m.start()]))
        before = [s for s in spots if s[0] < at]
        if before and max(before)[1] == identity(subject):
            out.append(m.group(0))
    return out


def _names_client(sentence, matter):
    from core.client_identity import client_aliases, register_names
    folded = identity(sentence)
    return any(len(identity(a)) >= 4 and re.search(r'(?<!\w)' + re.escape(identity(a)) + r'(?!\w)', folded) for a in client_aliases(register_names(matter)[:1]))


def _unique(items):
    seen, out = set(), []
    for item in items:
        key = (item['path'], item['fault'][:120])
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


# ---- Audit checks (Spanish slots) -------------------------------------------------------------

EXECUTION_ES = re.compile(r"\b(?:condu(?:jo|ce|cía|cir)|dirig(?:ió|e|ía|ir)|present(?:ó|a)|interpus(?:o|ieron)|elabor(?:ó|a)|redact(?:ó|a)|argument(?:ó|a)|prepar(?:ó|a)|"
                          r"impugn(?:ó|a)|defendi(?:ó)?|defiende|promovi(?:ó)?|promueve|litig(?:ó|a)|tramit(?:ó|a)|plante(?:ó|a))\s+(?:personalmente\s+)?"
                          r"(?:el|la|los|las|un|una|dos|tres)\s+(?:\w+\s+){0,2}?(?:amparo|amparos|defensa|impugnaci\w+|estrategia|argument\w*|plan|recurso|recursos|demanda|acci\w+|respuesta|escrito|an[aá]lisis|prueba|nulidad|v[ií]a)\b", re.I)
UNDECLARED_ES = re.compile(r'\bsin ranking declarado\b|\bno declar[oó] (?:un |una )?(?:ranking|posici[oó]n)\b', re.I)
NOT_FOUND_ES = re.compile(r'\bno encontr[oó] (?:una )?coincidencia\b|\bsin coincidencia exacta\b|\bno figura en la tabla\b', re.I)
# v1.0.134 (norm: the Audit is not an execution log): the mechanics of a search and the tool's
# internal vocabulary never reach the Audit.
LOG_ES = re.compile(r'\bconsulta acotada\b|\bcoincidencia exacta\b|\bno (?:la |lo )?confirma ni (?:la |lo )?descarta\b|\besta unidad\b|\bdecisiones vigentes\b', re.I)


# v1.0.137 (the owner's review of 4 Dec 2026, point 7): total years of recognition in the
# directory are not years in a specific band. The official profiles list the years in which a
# lawyer or a firm was ranked and no band for any past year, so a tenure in a band has no
# evidence. On a real case the Audit turned a lawyer's years in the directory into years in
# that lawyer's current category. Narrow on purpose: a band or category tied to a duration.
_BAND = (r'(?:band\s*\d|banda\s*\d|tier\s*\d|senior\s+states(?:people|person|man|woman|men)|eminent\s+practitioners?|'
         r'up\s+and\s+coming|star\s+(?:associates?|individuals?)|associates?\s+to\s+watch|spotlight\s+table)')
_SINCE = r'(?:desde\s+(?:hace\s+)?(?:el\s+a[nñ]o\s+)?\d+(?:\s+a[nñ]os)?|durante\s+(?:los\s+[uú]ltimos\s+|m[aá]s\s+de\s+)?\d+\s+a[nñ]os|(?:hace|por|tras|a\s+lo\s+largo\s+de)\s+(?:m[aá]s\s+de\s+)?\d+\s+a[nñ]os|\(\d+\s+a[nñ]os\))'
BAND_TENURE = re.compile(r'(?:' + _BAND + r'(?P<gap>[^.;:\n]{0,45}?)' + _SINCE + r'|\d+\s+a[nñ]os\s+(?:consecutivos\s+|seguidos\s+)?(?:en|como|de)\s+(?:la\s+)?(?:categor[ií]a\s+)?' + _BAND
                         + r'|desde\s+(?:hace\s+\d+\s+a[nñ]os|\d{4})\s+(?:en|como)\s+' + _BAND + r')', re.I)
_DIRECTORY = re.compile(r'(?i)directorio|gu[ií]a|tabla|reconoc|ranking|clasificad|chambers|legal\s*500')
_FIRM_SAYS = re.compile(r'(?i)seg[uú]n\s+la\s+firma|la\s+firma\s+(?:declara|indica|afirma|se[nñ]ala)')


def band_tenure(text):
    """Passages that state a tenure in a band or category: ["Band 2 desde 2010", ...]."""
    found = []
    for sentence in _sentences(text):
        if _FIRM_SAYS.search(sentence):
            continue
        for m in BAND_TENURE.finditer(sentence):
            if m.group('gap') is not None and _DIRECTORY.search(m.group('gap')):
                continue  # "Band 2 y en el directorio desde 2010": the years are of the directory
            found.append(' '.join(m.group(0).split()))
    return found


def audit_findings(package, development, texts):
    """texts: (slot_path, text, subject) as audit_construction.slot_texts yields them."""
    # slot_texts is a generator and every check below reads all the slots. Since v1.0.134 the
    # first loop exhausted it, so on a real Audit only that check ran: leading-is-not-executing,
    # declared rankings, internal vocabulary and the firm's own request were never checked.
    texts = list(texts)
    out = []
    register = {m.get('id'): m for m in package.get('matters', [])}
    status = {identity(i.get('lawyer_name')): str(i.get('status') or '') for i in ((package.get('ranking_verification') or {}).get('individuals') or []) if isinstance(i, dict)}
    # v1.0.135 (norm: research before asking): a question the tool must answer itself. Checked on
    # the Audit's own slots, which have a repairer; a candidate's internal fields have none, so
    # there the answer is given to the planner in the fact sheet instead of being demanded later.
    categories = ', '.join((((package.get('ranking_verification') or {}).get('market_context') or {}).get('individual_categories') or []))
    for path, text, _ in texts:
        hit = CATEGORY_QUESTION.search(str(text or ''))
        if hit:
            out.append(_finding('ranking', path, f'Pide a la firma un dato del directorio («{hit.group(0)}»). Las categorías de una tabla las investiga Rankings Decoded' + (f' (esta tabla usa: {categories})' if categories else '') + ': retira la pregunta y, si procede, nombra la categoría.'))
    for path, text, _ in texts:
        for passage in band_tenure(text):
            out.append(_finding('ranking', path, f'Afirma una permanencia en una banda o categoría («{passage}»). El directorio publica los años en que un abogado o una firma '
                                                 'figuran clasificados, no la banda de cada año: escribe esos años como años en el directorio, en cualquier banda, o no los repitas.'))
    for path, text, _ in texts:
        for m in LOG_ES.finditer(str(text or '')):
            out.append(_finding('log', path, f'Describe la mecánica de una búsqueda o usa vocabulario interno de la herramienta («{m.group(0)}»). El Audit presenta la conclusión y, si algo falta por investigar, dice que está pendiente para Rankings Decoded; nunca relata la consulta.'))
    for path, text, subject in texts:
        if not subject or not str(text or '').strip():
            continue
        from core.fact_sheet import matter_roles
        roles = matter_roles(package)
        key = identity(subject)
        led = [register[mid] for mid, r in roles.items() if key in r['lead_roster'] and mid in register]
        # Leading is not executing (v1.0.113 Audit rule, now checked): a verb of personal
        # execution only where the source attributes that act to the person by name. The
        # source may give it to the team, the firm or nobody (passive voice).
        for sentence in _sentences(text):
            hits = list(EXECUTION_ES.finditer(sentence))
            if not hits or not led:
                continue
            named = [m for m in led if _names_client(sentence, m)]
            if all(not person_acts(m, subject) for m in (named or led)):
                for m in hits:
                    out.append(_finding('actor', path, f'Convierte el liderazgo de {subject} en ejecución personal («{m.group(0)}»): la fuente no le atribuye esa actuación por su nombre. '
                                                        f'Separa las dos proposiciones: {subject} lidera el asunto, y la actuación es del equipo o del despacho.'))
        # A declared ranking is never written as absent; an unavailable check is never "no match".
        profile = _profile(package, subject)
        declared = profile.get('current_ranking') or profile.get('currentRank')
        if declared and UNDECLARED_ES.search(str(text)):
            out.append(_finding('ranking', path, f'Dice que {subject} no tiene ranking declarado, pero la firma declara «{declared}». Escribe que es una declaración de la firma no verificada en la tabla oficial.'))
        if status.get(key) and status[key] != 'not_found' and NOT_FOUND_ES.search(str(text)):
            out.append(_finding('ranking', path, f'Dice que {subject} no figura en la tabla, pero su estado es «{status[key]}». Escribe la posición que declara la firma y que su categoría vigente está pendiente de recuperar por Rankings Decoded.'))
    # The firm's own request for a lawyer (fact_sheet.firm_request): when the decision gives
    # another category, the Audit states what the firm asked for and why it differs.
    from core.fact_sheet import firm_requests, _CATEGORY
    requests = firm_requests(package)
    decisions = {identity(c.get('name')): str(c.get('suggested_ranking') or '') for c in (development or {}).get('candidates', [])}
    by_person = {}
    for path, text, subject in texts:
        if subject:
            by_person.setdefault(identity(subject), []).append((path, str(text or ''), subject))
    for key, items in by_person.items():
        asked = [c for s in requests.get(key, []) for c in _requested_for(s, items[0][2], package)]
        decision = decisions.get(key, '')
        missing = [a for a in dict.fromkeys(asked) if a.lower() not in decision.lower()]
        if missing and not any(a.lower() in ' '.join(t for _, t, _ in items).lower() for a in missing):
            path = next((p for p, _, _ in items if p.endswith('/argument')), items[0][0])
            out.append(_finding('ranking', path, f'La firma pidió «{missing[0]}» para {items[0][2]} y la decisión es «{decision or "otra"}», pero el Audit no lo dice. '
                                                 f'Indica lo que pidió la firma y por qué la decisión es distinta.'))
    return _unique(out)
