"""One editorial specification for every role (v1.0.127).

The editorial owner's reviews of Labour, Tax and Public Law (24-27 Nov) kept
finding new gaps because each review was answered with a rule for one role. This
module states the method once; writers, field reviewers, repair, the Audit and the
judge read the same text, and the deterministic checks below apply it in code
where a known answer exists.
"""
import re

from core import norm

from core.role_evidence import identity

VERSION = 'editorial-strategy-v2'

SECTION_ROLES = '''ONE STRATEGY, FOUR SECTIONS WITH DIFFERENT FUNCTIONS:
- B9 answers who deserves recognition and why. It is an individual argument for that
  lawyer: their role in the practice, their judgement, autonomy and client trust, and
  the legal sophistication of what they personally do. Mandates are its proof, each in
  a clause with this lawyer's own contribution and its result; a matter is never
  re-told in B9, because section D/E tells it. A compact proof clause ("as in the
  challenge she led against the regulator's suspension order, which the court
  annulled") fully proves a mandate: no reviewer asks B9 for the legal problem, the
  procedure or the team's steps.
- B10 answers what distinguishes this practice in its market: a thesis about what it
  does that other firms do not, carried by its team, with mandates as evidence of that
  thesis, never a list of mandates.
- C2 answers what the current coverage fails to reflect and what proves it. Its opening
  paragraph states the position the case defends: when the objective is a position above
  the current one, or entry into the table, it says that the current position does not
  reflect the practice, and it never accepts the firm's own band or position as accurate
  (acknowledging the quality of the directory's coverage of the market in general is not
  accepting that position). It states precisely what the coverage leaves out (the
  practice's position, a named lawyer, a type of work), argues it from the strongest
  mandates of the case, the main one among them, and keeps the firm's own theses from
  c2_source. It neither presents the practice again nor begs, and it cites a mandate only
  for the point it proves.
- Work highlights (D/E) carry the full evidence for all three.
No section repeats another section's function or sentences, and none re-tells a work
highlight: B9, B10 and C2 may use the same mandate, each for its own point and in a
clause, never by narrating it again.'''

ORIGINAL_STRATEGY = '''THE ORIGINAL STRATEGY: b10_source and c2_source are the firm's own
strategy. Before writing, identify their central thesis: the value proposition and the
positioning argument. When that thesis is specific and well argued it is better than
one you would invent: keep it as the thesis of the section, keep its distinctive
formulations, and add only what strengthens it (the evidence of the mandates, the team
that delivers it). Replace or reframe an original argument only when it is generic,
unsupported or contradicted by the evidence. b10_source and c2_source carry two
different arguments: the B10 value proposition, and the C2 reconsideration argument
(which aspect of the coverage, on what grounds: a leadership structure, named lawyers'
autonomy or client reliance, a volume of work). Keep each in its own section: the C2
argument is never folded into the B10 thesis, and a lawyer the original C2 argues for
stays in C2 (as growing responsibility and bench depth when that lawyer is not
presented now, never as a nomination).'''

CANDIDACY = '''CANDIDACY: a ranking the firm declares for its lawyer is a fact of the case;
official verification only confirms it, and its absence never makes that lawyer
unranked. A lawyer the firm declares ranked is never proposed for an entry band or the
lowest band: the proposal keeps or improves the declared position. Each lawyer is in
one of four states: present (the evidence supports the candidacy now);
under_documented (the candidacy may be viable but the record lacks specific
information: name exactly what to obtain, such as the lawyer's own role, technical
autonomy, client contact or responsibilities on named mandates); development_potential
(the lawyer is building a profile that can carry a candidacy in a later cycle: state
what would develop it); inviable (the lawyer practises in another area or the evidence
contradicts a candidacy). Thin evidence alone never makes a candidacy inviable. The categories a table
uses for individuals are in fact_sheet case.market.individual_categories: a category is
one of them (for an associate, the associates' category when the table has one), and
which category applies is never a pending criterion nor a question to the firm. A ranking
in another practice (fact_sheet other_rankings) is that lawyer's recognised standing: say
so, and assess this practice on the work documented here.'''

MATTER_SIGNIFICANCE = '''MATTER SIGNIFICANCE: judge each matter on five separate dimensions and
never let one stand for another: (1) the client's prominence, (2) the complexity of the
jurisdictional environment, (3) the legal sophistication of the mandate, (4) its
relevance to the practice being assessed, (5) the effective contribution of the firm
and its lawyers. An important client does not make an important matter, and a difficult
jurisdiction does not make a routine filing, registration or permit sophisticated work.'''

MATTER_OPENING = '''A matter narrative opens with the legal problem the mandate addressed,
what made it complex or important, and the firm's contribution. A favourable decisive
result may share the opening sentence with the problem it solved; an adverse,
procedural or jurisdictional outcome is never the opening: state it after the work,
with full transparency and in context.'''

# v1.0.134: the owner's rule on discrepancies of the source, stated once in core/norm.py. Until
# v1.0.133 this paragraph ordered the opposite ("the Submission states neither version ...
# 'an international arbitration', never a treaty, investment or institutional arbitration").
MATERIAL_CONFLICTS = norm.DISCREPANCIES

FORM_FIELDS = '''FORM FIELDS: a work highlight is a form with its own cells for the lead lawyer and
the team (with their titles and committee roles), the cross-border answer and its
jurisdictions, the value and the dates. The narrative is the summary of the matter and
the firm's role: it does not need to repeat what those cells carry, and the absence of
a title, a committee membership, a cross-border answer or a listed jurisdiction from the
narrative is never an omission. The firm's own contribution, a co-lead role and the
legal mechanism of the matter are part of the narrative.'''

# v1.0.130: B9 kept re-telling the matters whatever surface rule it was given (team as
# subject, then long sentences, then subordinate clauses: v1.0.129 probes), because it
# received each matter's full narrative. The plan, which reads everything, now decides
# each lawyer's proof of each mandate in one clause; B9 and C2 receive that clause, and a
# mandate with a usable clause reaches B9 without its narrative.
PROOF_WORDS = 25
PROOF_LIMIT = 35  # longer than this is a narration, not a proof: the record is sent instead

PROOF_CLAUSES = f'''PROOF CLAUSES: for every lawyer, give each supporting_matters entry a
proof_clause: ONE clause of at most {PROOF_WORDS} words, in English, with this lawyer's own
contribution to that mandate, the legal mechanism in a few words (what was challenged,
obtained, defended or advised on) and its result or exact current stage (for example "led
the constitutional challenge to the regulator's tariff interpretation that preserved the
client's non-financial services" or "co-leads the defence of the tax assessment, now
awaiting the court's ruling"). A generic clause ("leads an ongoing regulatory mandate") proves
nothing. It names no client and no confidential figure, and it never re-tells the matter's
procedure or team: B9 and C2 cite the mandate through this clause, and section D/E tells
the matter. A lawyer who is only a team member gets a clause stating that participation
AND the legal work that team did ("was part of the team that assessed the regulatory measures
and their compatibility with constitutional law"), never a leadership role and never a bare
membership. Every mandate (core or reserve)
whose record names the lawyer, as lead or as team member, has its supporting_matters entry
with the actual role and its clause, so that B9 cites each of their mandates through a
clause.'''

PROOF_B9 = '''PROOF CLAUSES: proof_clauses gives, per mandate of this lawyer, the shared
plan's decided proof: their own contribution and its result or current stage. Those
mandate records reach you without their narrative on purpose, because section D/E tells
the matter. In B9 each such mandate appears once, as that proof inside a sentence about
this lawyer (rephrase it to fit, never a lead-in that announces the clause and then repeats
it; add the client's name only when privacy_register publishes it); never add its
procedure, team or other facts. Group a lawyer's team participations in one or two
sentences by type of work, never one sentence per mandate. Read a
complete record only for a mandate without a proof clause, and use it the same way: one
clause with this lawyer's contribution and its result. The body of
B9 is the individual argument (role, judgement, autonomy, client trust); the proofs
support it.'''

PROOF_C2 = '''proof_clauses gives, per presented lawyer, the shared plan's proof of each of
their mandates: when C2 argues for a lawyer, cite their mandates through these clauses
(naming a publishable client), never through the matter's narrative.'''

NARRATIVE_KEYS = ('source_excerpt', 'rawNotes', 'summary', 'notes', 'description', 'otherInfo',
                  'outcome', 'extraction_evidence', 'original_code_extraction', 'extraction_issues')

METHOD = '\n'.join((SECTION_ROLES, ORIGINAL_STRATEGY, CANDIDACY, MATTER_SIGNIFICANCE, MATTER_OPENING, FORM_FIELDS))
# Writers read the norm and then the method. The judge reads the whole norm in its own base
# (review_graph.BASE), so REVIEW adds only the method.
SPEC = norm.SUBMISSION + '\n' + METHOD

REVIEW = ('EDITORIAL METHOD (shared by every writer; judge the output against it, and never '
          'demand what it forbids, such as re-telling a matter inside B9 or a list of mandates in B10):\n' + METHOD)


# ---- Candidacy: the firm's declaration is a fact of the case -----------------

STATES = ('present', 'under_documented', 'development_potential', 'inviable')
RECOMMENDATION = {'present': 'present', 'under_documented': 'develop', 'development_potential': 'develop',
                  'inviable': 'do_not_present'}
FROM_RECOMMENDATION = {'present': 'present', 'develop': 'development_potential', 'do_not_present': 'inviable'}
BAND = re.compile(r'\bBand\s*(\d)\b', re.I)
NOT_RANKED = re.compile(r'\b(?:not\s+ranked|unranked|no\s+rankead\w*|sin\s+ranking)\b', re.I)
RANKED = re.compile(r'\b(?:ranked|rankead\w*|band\s*\d|senior\s+statesp\w*|eminent\s+practitioner|up\s+and\s+coming)\b', re.I)
PENDING = re.compile(r'\bcategory\s+pending\b|\bcategor[ií]a\s+pendiente\b', re.I)
ENTRY = re.compile(r'\bentry[- ]band\b|\blowest\s+band\b|\blower[- ]band\b', re.I)


def declared_position(package, name):
    """('ranked', 'Band 2' or None), ('not_ranked', None) or None, from the firm's own lawyer record."""
    key = identity(name)
    for lawyer in (package or {}).get('lawyers') or []:
        if identity(lawyer.get('name') or lawyer.get('fullName')) != key:
            continue
        text = ' '.join(str(lawyer.get(k) or '') for k in ('current_ranking', 'currentRank'))
        if NOT_RANKED.search(text) or lawyer.get('is_ranked') is False and not RANKED.search(text):
            return ('not_ranked', None)
        band = BAND.search(text)
        if band or lawyer.get('is_ranked') is True or RANKED.search(text):
            return ('ranked', f'Band {band.group(1)}' if band else None)
        return None
    return None


def observed_position(package, name):
    """The category the application read for this lawyer in the official table, or None."""
    key = identity(name)
    for row in ((package or {}).get('ranking_verification') or {}).get('individuals') or []:
        if (isinstance(row, dict) and identity(row.get('lawyer_name')) == key
                and str(row.get('status') or '').startswith('verified') and str(row.get('observed_band') or '').strip()):
            return ' '.join(str(row['observed_band']).split())
    return None


def _pending(c, criterion, action, rationale):
    c['suggested_ranking'] = 'Category pending'
    c['category_missing_criterion'] = criterion
    c['recommended_action'] = action
    c['category_rationale'] = rationale
    if c.get('category_assessment'):
        c['category_assessment'] = {**c['category_assessment'], 'decision': 'pending', 'criterion': 'pending'}


def apply_candidacy(plan, package):
    """Known answers about each lawyer's candidacy, applied before any prose.

    The state and the recommendation say the same thing. The current position is the starting
    point of the category (v1.0.132): the one the application read in the official table, or
    else the one the firm declares. A proposal is never an entry band nor a band below it. A
    lawyer declared ranked whose current category could not be recovered gets no concrete band:
    in saved runs the same lawyer, in Band 2 in the table, was proposed Band 4, Band 1 and
    Band 4, because the starting point arrived empty."""
    for c in plan.get('candidates', []):
        label = ' '.join(str(c.get('suggested_ranking') or '').split())
        if PENDING.search(label) and label.casefold() != 'category pending':
            # "Category pending (keep the declared position…)": the category is the
            # form's label; the explanation belongs in the criterion (Public Law probe).
            note = PENDING.sub('', label).strip(' ()-:;,.')
            c['suggested_ranking'] = 'Category pending'
            if not str(c.get('category_missing_criterion') or '').strip() and note:
                c['category_missing_criterion'] = note
        state = c.get('candidacy_state')
        if state in STATES:
            c['recommendation'] = RECOMMENDATION[state]
        else:
            c['candidacy_state'] = FROM_RECOMMENDATION.get(c.get('recommendation'), 'development_potential')
        declared = declared_position(package, c.get('name'))
        observed = observed_position(package, c.get('name'))
        if not observed and (not declared or declared[0] != 'ranked'):
            continue
        current = observed or declared[1]
        label = str(c.get('suggested_ranking') or '')
        proposed = BAND.search(label)
        held = BAND.search(current or '')
        lower = bool(proposed and held and int(proposed.group(1)) > int(held.group(1)))
        if current:
            # "Ranked" with no category, once the table gave one, is written as that category.
            generic = bool(observed and re.match(r'\s*ranked\b', label, re.I) and not proposed)
            if not (ENTRY.search(label) or lower or generic):
                continue
            basis = (f'{c.get("name")} holds {current} in the official table read by the application'
                     if observed else f'The firm declares {c.get("name")} ranked in {current}')
            c['suggested_ranking'] = current
            if isinstance(c.get('category_assessment'), dict) and (BAND.search(current) or re.search(r'senior\s+statesp|eminent', current, re.I)):
                # The structured assessment says what the category now says (it is validated).
                c['category_assessment'] = {**c['category_assessment'], 'decision': 'supported', 'criterion': 'established_individual'}
            c['category_rationale'] = (basis + '; the current position is the starting point: the proposal keeps it, and the '
                                       'evidence argues for it. ' + str(c.get('category_rationale') or '')).strip()
        elif ENTRY.search(label) or proposed:
            # Declared ranked, current category not recovered: recovering it is the tool's
            # research, not a question for the firm, and no concrete band is proposed meanwhile.
            _pending(c,
                     'La firma declara que ya está rankeado y la categoría vigente no se pudo recuperar de la tabla oficial: '
                     'sin ese punto de partida no se propone una banda concreta.',
                     'Recuperar la categoría vigente de ' + str(c.get('name')) + ' en el directorio (investigación de Rankings Decoded, '
                     'no una consulta a la firma) y, con ella, fijar el objetivo de mantenerla o mejorarla; nunca una banda de '
                     'entrada ni una inferior a la vigente.',
                     'Category pending. The firm declares this lawyer already ranked and the current category was not '
                     'recovered; a concrete band without that starting point would be arbitrary.')
    return plan


STATE_LABEL = {'present': 'proponer candidatura', 'under_documented': 'candidatura insuficientemente documentada',
               'development_potential': 'candidatura con potencial de desarrollo', 'inviable': 'candidatura inviable'}


# ---- Contested facts never reach the Submission ------------------------------

STOP = set('''a an the of in on at to for by with and or under before after from into its their this that these those
as is are was were be been being which who whom whose applicable filed filled matter mandate arbitration
proceedings proceeding case client firm law legal'''.split())


def _terms(text):
    return {w.casefold() for w in re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñ][\w'’-]{2,}", str(text or ''))} - STOP


def _proper(text):
    return {w.casefold() for w in re.findall(r"\b(?:[A-Z]{2,}|[A-Z][a-záéíóúñ]+)\b", str(text or ''))} - STOP


WORDS = re.compile(r"[A-Za-zÁÉÍÓÚÑáéíóúñ][\w'’-]{2,}")
FUNCTION = STOP - {'arbitration', 'proceedings', 'proceeding'}


def _modifiers(text, own, shared):
    """Own terms of one version placed right before the disputed object both versions
    name ("investment arbitration" when the versions disagree on the arbitration)."""
    words = [w.casefold() for w in WORDS.findall(str(text or ''))]
    return {words[j] for i, w in enumerate(words) if w in shared for j in (i - 1, i - 2) if j >= 0 and words[j] in own}


def conflict_faults(package, matters):
    """A narrative that states either version of a contested fact (Public Law: the
    forum of an arbitration given both as a treaty arbitration and as an ICC one).
    v1.0.131: one implementation, core.fact_check.contested_terms. The former rule needed
    two words of one version and let "international investment law" through."""
    from core.fact_check import contested_terms, party_words
    register = {m['id']: m for m in (package or {}).get('matters', [])}
    faults = []
    for item in matters:
        source = register.get(item.get('matter_id'), {})
        label = source.get('client_name') or source.get('client') or item.get('matter_id')
        for conflict in source.get('contested_facts') or []:
            used = contested_terms(conflict, item.get('text'), party_words(package, source))
            if used:
                a, b = conflict.get('quote_a', ''), conflict.get('quote_b', '')
                faults.append(f'{label}: the narrative states a contested {conflict.get("subject") or "fact"} '
                              f'(“{a[:90]}” versus “{b[:90]}”; it uses: {", ".join(used[:5])}). These are two incompatible '
                              'versions of that one fact: state neither of them, keep every other supported fact and '
                              'legal characterisation of the mandate, and the Audit asks the firm to confirm it.')
    return faults


# ---- C2 reconsiders the coverage; it does not present the practice again ------

COVERAGE = re.compile(r'\b(?:coverage|ranking|ranked|rankings|band|tier|table|guide|directory|research(?:ers)?|recogni\w*|chambers|legal\s*500|reconsider\w*)\b', re.I)


def _sentences(text):
    return [s for s in re.split(r'(?<=[.!?])\s+', str(text or '').strip()) if len(s.split()) >= 6]


# ---- No section re-tells a work highlight (v1.0.129) -------------------------

def retold_sentences(text, matters, threshold=0.6, shared=6, min_words=14):
    """Long sentences of a section that narrate a sentence of a D/E work highlight
    again (Public Law: the B9 told each matter in full; 29 of 53 saved sections)."""
    narrative = [_terms(s) for m in (matters or []) for s in _sentences((m or {}).get('text', ''))]
    if not narrative:
        return []
    found = []
    for sentence in _sentences(text):
        terms = _terms(sentence)
        if len(sentence.split()) < min_words or len(terms) < 6:
            continue
        if any(len(terms & other) >= shared and len(terms & other) / len(terms) >= threshold for other in narrative):
            found.append(sentence)
    return found


def retold_faults(label, text, matters):
    found = retold_sentences(text, matters)
    if len(found) < 2:
        return []
    return [f'{label} re-tells the work highlights ({len(found)} sentences narrate section D/E again, for example "'
            + ' '.join(found[0].split()[:24]) + ' …"). Section D/E tells each matter; here prove the point with the mandate '
            'in a clause: the own contribution and the result, without the legal problem, the procedure or the team narrative.']


# A B9 is about the lawyer; a C2 about the coverage. Sentences whose subject is the
# team, the firm or a matter narrate the work highlight again (Public Law probe of
# v1.0.129: "The Public Law team prepared…", "The engagement addresses…", "The
# ongoing … matter similarly concerns…"), even when they paraphrase it.
_B9_SUBJECT = r'(?:team|firm|department|engagement|matter|mandate|work|representation|intervention|opinion|advice|practice|proceedings?|dispute|case)'
_C2_SUBJECT = r'(?:matter|mandate|engagement|dispute|proceedings?|case|representation|opinion|motion|litigation)'


def _subject(nouns, firm=''):
    first = re.escape(str(firm or '').split()[0]) if str(firm or '').split() else None
    alternatives = [r"(?:the|this|that|its|their|our|an?)\s+(?:[\w’'-]+\s+){0,4}?" + nouns + r"(?:’s|'s)?\b"]
    if first:
        alternatives.append(first + r"(?:’s|'s)?\b")
    return re.compile(r'^(?:' + '|'.join(alternatives) + r')', re.I)


def narration_sentences(text, nouns, firm=''):
    pattern = _subject(nouns, firm)
    return [s for s in _sentences(text) if pattern.search(s.strip())]


B9_SENTENCE_WORDS = 45


def b9_narration_faults(package, name, text):
    """Narration in B9: two or more sentences about the team, the firm or the matter, or
    a sentence over 45 words (the v1.0.129 probe answered the first rule by folding the
    same narration into 50-60-word sentences with the lawyer as subject)."""
    found = narration_sentences(text, _B9_SUBJECT, (package or {}).get('firm_name', ''))
    long = [s for s in _sentences(text) if len(s.split()) > B9_SENTENCE_WORDS]
    faults = []
    if len(found) >= 2:
        faults.append(f'B9 of {name} narrates the matters: {len(found)} sentences have the team, the firm or the matter as subject '
                      '(for example "' + ' '.join(found[0].split()[:16]) + ' …"). B9 is about this lawyer: make the lawyer the subject '
                      'and keep each mandate as proof in a clause (own contribution and result); section D/E tells the matter.')
    if long:
        faults.append(f'B9 of {name} has {len(long)} sentence(s) over {B9_SENTENCE_WORDS} words (for example "'
                      + ' '.join(long[0].split()[:16]) + ' …"). A mandate is proof in a clause: state what this lawyer did and the '
                      'result in a short sentence, and leave the matter\'s problem, procedure and team work to section D/E.')
    return faults


def c2_narration_faults(text):
    found = narration_sentences(text, _C2_SUBJECT)
    if len(found) < 2:
        return []
    return [f'C2 summarises matters: {len(found)} sentences have a matter as subject (for example "'
            + ' '.join(found[0].split()[:16]) + ' …"). C2 argues what the coverage should reconsider; cite a mandate only '
            'in a clause for the point it proves, inside a sentence about the practice or a lawyer.']


def _plain(text):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFKD', str(text or '').casefold()) if not unicodedata.combining(c))


def named_lawyers(package, text):
    """Roster lawyers a text names (full name, or a surname of a multi-word name)."""
    words = set(re.findall(r"[a-z][a-z'’-]+", _plain(text)))
    plain = _plain(text)
    found = []
    for person in (package or {}).get('lawyers', []):
        name = str(person.get('name') or person.get('fullName') or '').strip()
        tokens = [t for t in re.findall(r"[a-z][a-z'’-]+", _plain(name)) if len(t) > 2]
        if not tokens:
            continue
        if _plain(name) in plain or (len(tokens) > 1 and any(t in words for t in tokens[1:])):
            found.append(name)
    return found


def c2_argument_faults(package, c2):
    """The original C2 argues for named lawyers; the generated C2 keeps that argument."""
    source = str((package or {}).get('c2_source') or '')
    if not source.strip() or not str(c2 or '').strip():
        return []
    missing = [n for n in named_lawyers(package, source) if n not in named_lawyers(package, c2)]
    if not missing:
        return []
    return ['C2 drops the original argument about ' + ', '.join(missing) + ': c2_source argues their position (leadership, '
            'autonomy, client reliance). Keep that argument as part of the reconsideration, with its evidence; for a lawyer '
            'not presented now, as growing responsibility and bench depth, never as a nomination.']


def section_faults(package, value, matters=None):
    """C2 opens on the coverage, keeps the original C2 argument and does not restate B10;
    neither B10 nor C2 re-tells a work highlight."""
    c2, b10 = str((value or {}).get('c2') or ''), str((value or {}).get('b10') or '')
    faults = retold_faults('B10', b10, matters) if b10.strip() else []
    if not c2.strip():
        return faults
    faults += retold_faults('C2', c2, matters) + c2_narration_faults(c2) + c2_argument_faults(package, c2)
    first = [p for p in c2.split('\n') if p.strip()][0]
    if not COVERAGE.search(first):
        faults.append('C2 opens by presenting the practice ("' + first.strip()[:140] + '"). C2 answers what the directory '
                      'should reconsider in its coverage and why: open from the current coverage and the aspect that deserves '
                      'reconsideration, then give the evidence that justifies it.')
    b10_sentences = [_terms(s) for s in _sentences(b10)]
    repeated = []
    for sentence in _sentences(c2):
        terms = _terms(sentence)
        if len(terms) >= 6 and any(len(terms & other) / len(terms) >= 0.6 for other in b10_sentences):
            repeated.append(sentence)
    if len(repeated) >= 2:
        faults.append('C2 repeats B10 (for example "' + repeated[0][:140] + '"). Keep each mandate in C2 only for the point '
                      'it proves about the coverage; the presentation of the practice belongs to B10.')
    return faults


# ---- Proof clauses: the plan decides, B9 and C2 cite (v1.0.130) ---------------

def proof_clauses(candidate, eligible=None, completed=None):
    """matter_id -> this lawyer's proof clause from the shared plan (or from the proof
    completion unit), when it is a usable clause. A missing, overlong or foreign clause is
    skipped: that mandate reaches B9 with its full record, as before, so a weak plan never
    blocks the case."""
    result = {}
    for support in (candidate or {}).get('supporting_matters') or []:
        clause = ' '.join(str(support.get('proof_clause') or '').split())
        matter_id = support.get('matter_id')
        if (not clause or not matter_id or matter_id in result or len(clause.split()) > PROOF_LIMIT
                or (eligible is not None and matter_id not in eligible)):
            continue
        result[matter_id] = clause
    for matter_id, clause in (completed or {}).items():
        if matter_id not in result and (eligible is None or matter_id in eligible):
            result[matter_id] = clause
    return result


PROOF_COMPLETION_MAX = 40
PROOF_COMPLETION = '''Write ONLY the proof clauses listed in missing: one per key, for that
lawyer and that mandate, read from its complete record. role says whether the record names
the lawyer as lead; otherwise state their participation, never leadership. The shared plan
and every other unit are read-only.'''


def _named_in(name, text):
    target = identity(name)
    return bool(target and re.search(r'(?<!\w)' + re.escape(target) + r'(?!\w)', identity(text)))


def missing_proofs(package, strategy, candidates, completed=None):
    """key -> lawyer and mandate the plan left without a proof clause: every eligible
    mandate whose record names the lawyer (the plan once skipped a core mandate a presented
    lawyer leads, and B9 re-told it). At most PROOF_COMPLETION_MAX, presented lawyers first."""
    from core.editorial_case import support_ids
    from core.role_evidence import matter_names_person
    eligible = support_ids(package, strategy)
    ordered = sorted(candidates or [], key=lambda c: c.get('recommendation') != 'present')
    result = {}
    for candidate in ordered:
        have = set(proof_clauses(candidate, completed=(completed or {}).get(candidate['name'])))
        for matter in package.get('matters', []):
            if matter['id'] in eligible and matter['id'] not in have and matter_names_person(candidate['name'], matter):
                if len(result) >= PROOF_COMPLETION_MAX:
                    return result
                lead = _named_in(candidate['name'], matter.get('leadPartner') or matter.get('lead_partner') or '')
                result[f'P{len(result) + 1:02d}'] = {'lawyer': candidate['name'], 'matter_id': matter['id'],
                                                     'role': 'lead' if lead else 'named in the record, not as lead'}
    return result


def completed_proofs(missing, proofs):
    """lawyer -> {matter_id: clause} from the completion unit's answer; unusable entries dropped."""
    result = {}
    for item in proofs or []:
        spec = (missing or {}).get(item.get('key'))
        clause = ' '.join(str(item.get('proof_clause') or '').split())
        if spec and clause and len(clause.split()) <= PROOF_LIMIT:
            result.setdefault(spec['lawyer'], {})[spec['matter_id']] = clause
    return result


def proof_record(matter, clause):
    """A mandate as B9 reads it once the plan has decided its proof: identity, roles, stage,
    value and restrictions, plus the clause; without the narrative that D/E tells."""
    record = {k: v for k, v in (matter or {}).items() if k not in NARRATIVE_KEYS}
    record['proof_clause'] = clause
    return record


def keep_proofs(value, current):
    """A repaired candidate keeps the plan's proof clauses: the repair writes prose, never
    the shared decision. A clause the current candidate does not have is not added."""
    if not isinstance(value, dict) or not isinstance(current, dict) or not isinstance(value.get('supporting_matters'), list):
        return value
    decided = {s.get('matter_id'): s.get('proof_clause') for s in current.get('supporting_matters') or []
               if isinstance(s, dict) and s.get('proof_clause')}
    result = dict(value)
    result['supporting_matters'] = []
    for support in value['supporting_matters']:
        if isinstance(support, dict):
            support = {k: v for k, v in support.items() if k != 'proof_clause'}
            if decided.get(support.get('matter_id')):
                support['proof_clause'] = decided[support.get('matter_id')]
        result['supporting_matters'].append(support)
    return result


def presented_proofs(candidates, completed=None):
    """For C2: each presented lawyer's proof clauses, in the plan's order."""
    result = {}
    for candidate in candidates or []:
        if candidate.get('recommendation') != 'present':
            continue
        clauses = proof_clauses(candidate, completed=(completed or {}).get(candidate['name']))
        if clauses:
            result[candidate['name']] = [{'matter_id': k, 'proof_clause': v} for k, v in clauses.items()]
    return result


# ---- A matter does not open with a procedural outcome ------------------------

PROCEDURAL_OPENING = re.compile(r'\b(?:tribunal|court|chamber|panel|authority)\b[^.]{0,80}\b(?:determined|held|ruled|found|declared|decided|dismissed|declined|rejected)\b'
                                r'|\b(?:lacked|had\s+no|declined)\s+jurisdiction\b|\bno\s+jurisdiction\b', re.I)


def opening_faults(package, matters):
    register = {m['id']: m for m in (package or {}).get('matters', [])}
    faults = []
    for item in matters:
        text = str(item.get('text') or '').strip()
        first = re.split(r'(?<=[.!?])\s+', text)[0] if text else ''
        if first and PROCEDURAL_OPENING.search(first):
            source = register.get(item.get('matter_id'), {})
            label = source.get('client_name') or source.get('client') or item.get('matter_id')
            faults.append(f'{label}: the narrative opens with a procedural outcome ("{first[:140]}"). Open with the legal '
                          'problem, what made it complex and the firm\'s contribution; state the outcome after the work, in context.')
    return faults
