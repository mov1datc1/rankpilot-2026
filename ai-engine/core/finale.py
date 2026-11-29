"""v1.0.131: B9 and C2 are written LAST, from the finished case.

Why (17 saved runs, five practices): B9 was written in parallel with the work
highlights, before B10 existed, and C2 in the same call as B10, so neither could
know what the other sections already said. Their prompts and review obligations
also demanded every mandate, every profile unit and a literal quote for each, so
the writer inventoried to pass review. B9 and C2 were 80 % of the fields sent to
repair, and review plus repair was 55-65 % of the cost of a case.

Here each section has one job and a small input, built from what is already
decided and written:
- B9 of a presented lawyer: the individual case (role, judgement, autonomy, client
  trust, legal sophistication), proved by at most three of their own mandates in
  a clause each. It receives the lawyer's profile, the shared decision, at most
  three proofs and the finished B10, and is told that D/E already tells the work.
- Profiles of lawyers not presented: one batched call, short factual profiles.
- C2: the coverage argument, written after B10 and the B9s, which it receives as
  text already said.
- One editorial check of all of them against the owner's criteria and the
  supplied facts; at most one rewrite of a section that fails it.
Facts can only come from the inputs; privacy is checked in code before the check.
"""
import copy
import re
from typing import List

from pydantic import BaseModel, Field

VERSION = 'finale-v1'
PRESENTED_PROOFS = 3
TEAM_PROOFS = 2
B9_WORDS = (150, 350)
TEAM_WORDS = (40, 140)
LEAD = re.compile(r'\b(?:lead|leads|led|co-?lead\w*|head\w*|principal|in charge)\b', re.I)

BRIEF = '''You write one section of a legal-directory submission (Chambers / Legal 500) in
English, in the firm's voice. The case is already decided and its other sections are
written: never change a decision, a category or a fact. Use only facts in the supplied
input. Confidential clients and their figures are already withheld from the input
("a confidential client", "[withheld]"): keep them that way, and never give a size to a
withheld amount ("substantial", "multi-million"). A confidential client must not become
identifiable through a named brand, counterparty, programme or transaction detail:
describe it by its kind ("an international organisation", "a consumer-goods group").'''

B9_TASK = BRIEF + '''

Write the B9 biography of ONE lawyer the firm presents for individual recognition.
B9 answers one question: why does THIS person deserve recognition? It is an argument
about the person, not a summary of their matters: section D/E already tells every
matter, and B10 (supplied as already_said) already presents the practice.

1. Open with who the lawyer is in this practice: current role, confirmed headship, and
   the kind of problem clients bring to them.
2. Make the individual case in two or three points drawn from their profile and the
   shared decision: their judgement, autonomy, the trust clients and authorities place
   in them, the legal sophistication of their own work, how they lead a team.
3. Prove each point with one of the supplied proofs, in a single clause inside a
   sentence about the person (what they did and the result or current stage). Use at
   most three proofs; never a sentence or paragraph that tells a matter, never a list
   of matters, never "was part of the team" more than once.
4. Career credentials (education, teaching, offices, prior posts) once, where they
   explain the expertise.
5. End with one factual sentence on what this work shows; no superlatives, no ranking,
   no band, no request.
Length: about {low} to {high} words; shorter is right when the profile is thin. Never
pad, never invent a quality the profile does not show. Return the one-sentence thesis
of the individual case in argument (internal) and the proof ids you used.'''

TEAM_TASK = BRIEF + '''

Write the B9 profile of each listed lawyer the firm does NOT present for individual
recognition this year. Each profile is short and factual: current role, the kind of
work they do in this practice, credentials, and at most two participations stated in
one sentence ("was part of the teams that ..."). No argument for recognition, no
category, no request, no superlatives. About {low} to {high} words each; shorter when
the profile is thin. Return one entry per listed name.'''

C2_TASK = BRIEF + '''

Write C2: the firm's feedback on the directory's coverage of this practice. It is not a
presentation of the practice (B10 does that) and not the lawyers' biographies (B9 does
that): both are supplied as already_said, and C2 must not repeat their sentences or
their proofs. C2 answers: what should the researcher reconsider, and why?
(a) Start from the current coverage as the firm reads it (original_c2 gives the firm's
    own reading; keep it when it is substantive).
(b) State the precise aspect that deserves reconsideration: the practice's position, a
    named lawyer, a capability or type of work the coverage does not reflect. When
    original_c2 argues from people (a leadership structure, autonomy, client reliance),
    that argument stays, one lawyer at a time.
(c) Support it with evidence chosen for that point only: a mandate in a clause, never
    a summary of a matter, and preferably a proof B10 and the B9s did not use.
(d) Conclude once, at the end, as the consequence of the evidence; a presented
    lawyer's category only as stated in decisions. Never a petition ("seeks",
    "requests", "should be ranked"), never a band to reach.
Usually 250 to 450 words; at most 1,000. Return the one-sentence reconsideration point
in reconsideration (internal).'''

CHECK_TASK = '''You are a senior legal-directory editor. Check each supplied section against
the criteria below and against its own supplied input. Fail a section only for a
concrete, material defect, quoting the passage; wording preferences pass.
- B9 of a presented lawyer: an individual argument (role, judgement, autonomy, client
  trust, legal sophistication), proportionate, with at most three mandates as proof in a
  clause; fails if it re-tells a matter, lists mandates, repeats B10, or asserts a fact,
  role or result its input does not contain.
- B9 of a lawyer not presented: short and factual; fails if it argues for recognition or
  asserts an unsupported fact.
- C2: starts from the coverage, states what deserves reconsideration and why, concludes
  once without a petition; fails if it presents the practice again, repeats B10 or B9
  sentences, or asserts an unsupported fact.
- Every public section: fails if a confidential client is identifiable (a named brand,
  counterparty, programme or transaction detail next to "a confidential client").
For each failed section give the exact correction in one or two sentences.'''


class FinaleBio(BaseModel):
    argument: str = Field(description='Internal: one sentence, the individual case this B9 makes.')
    submission_bio: str
    proofs_used: List[str] = Field(description='Ids of the supplied proofs this B9 cites.')


class TeamProfile(BaseModel):
    name: str
    submission_bio: str


class TeamProfiles(BaseModel):
    profiles: List[TeamProfile]


class FinaleC2(BaseModel):
    reconsideration: str = Field(description='Internal: one sentence, what the researcher should reconsider.')
    c2: str


class SectionCheck(BaseModel):
    section: str = Field(description='B9:<lawyer name> or C2.')
    passed: bool
    defect: str = Field(description='Empty when passed; otherwise the quoted passage and the exact correction.')


class FinaleCheck(BaseModel):
    sections: List[SectionCheck]


def words(text):
    return len(str(text or '').split())


def _matter(package, matter_id):
    return next((m for m in package.get('matters', []) if m.get('id') == matter_id), {})


def _public_name(package, matter):
    from core.public_privacy import is_private_matter
    return 'a confidential client' if is_private_matter(matter) else (matter.get('client') or 'a client')


def masks(package):
    """Names and figures of every confidential mandate, longest first."""
    from core.public_privacy import public_disclosure
    entries = public_disclosure(package, {m.get('id') for m in package.get('matters', [])})
    names = {str(n).strip() for e in entries for n in e.get('client_names_not_public') or [] if len(str(n).strip()) > 2}
    figures = {str(f).strip() for e in entries for f in e.get('figures_not_public') or [] if str(f).strip()}
    return sorted(names, key=len, reverse=True), sorted(figures, key=len, reverse=True)


def mask(value, withheld):
    """Withhold confidential names and figures from any text the writers receive."""
    names, figures = withheld
    if isinstance(value, dict):
        return {k: mask(v, withheld) for k, v in value.items()}
    if isinstance(value, list):
        return [mask(v, withheld) for v in value]
    if not isinstance(value, str):
        return value
    for name in names:
        value = re.sub(r'(?<!\w)' + re.escape(name) + r'(?!\w)', 'a confidential client', value, flags=re.I)
    for figure in figures:
        value = value.replace(figure, '[withheld]')
    return value


def _source_lines(matter):
    return ' '.join(str(matter.get(k) or '') for k in ('summary', 'source_excerpt', 'rawNotes'))


def _first_sentences(text, n=2, cap=70):
    parts = re.split(r'(?<=[.!?])\s+', str(text or '').strip())
    return ' '.join(' '.join(parts[:n]).split()[:cap])


def proofs_for(package, development, candidate, limit):
    """The lawyer's strongest own mandates: led work first, then the plan's order."""
    narratives = {m.get('matter_id'): m for m in development.get('matters', [])}
    order = {m.get('matter_id'): i for i, m in enumerate(development.get('matters', []))}
    seen, ranked = set(), []
    for position, support in enumerate(candidate.get('supporting_matters') or []):
        mid = support.get('matter_id')
        if not mid or mid in seen:
            continue
        seen.add(mid)
        role = str(support.get('personal_role') or '')
        clause = str(support.get('proof_clause') or '')
        lead = bool(LEAD.search(role)) and not re.search(r'\bteam\b', role, re.I)
        ranked.append((0 if lead else 1, order.get(mid, 99), position, mid, role, clause))
    ranked.sort()
    proofs = []
    for lead, _, _, mid, role, clause in ranked[:limit]:
        matter = _matter(package, mid)
        narrative = narratives.get(mid, {})
        proofs.append({'id': f'P{len(proofs) + 1}', 'matter_id': mid, 'client': _public_name(package, matter),
                       'role': role, 'lead': lead == 0,
                       'proof': clause or _first_sentences(narrative.get('text') or _source_lines(matter)),
                       'result_or_stage': (narrative.get('completion_status') or '')[:300]})
    return proofs


def _profile(package, name):
    person = next((p for p in package.get('lawyers', []) if (p.get('name') or p.get('fullName')) == name), {})
    return {k: person.get(k) for k in ('name', 'role', 'bio', 'key_focus', 'standout_work', 'is_partner') if person.get(k)}


def _heads(package):
    return [h.get('name') for h in ((package.get('filing_details') or {}).get('heads') or []) if h.get('name')]


def _decision(candidate):
    return {k: candidate.get(k) for k in ('recommendation', 'suggested_ranking', 'why_candidate', 'category_rationale', 'current_ranking') if candidate.get(k)}


def bio_input(package, development, candidate):
    proofs = proofs_for(package, development, candidate, PRESENTED_PROOFS)
    return {'lawyer': _profile(package, candidate['name']), 'department_heads': _heads(package),
            'practice_area': package.get('practice_area'), 'firm': package.get('firm_name'),
            'decision': _decision(candidate), 'proofs': proofs,
            'already_said': {'b10': development.get('b10', ''),
                             'work_highlights_tell': [p['client'] + ': ' + p['matter_id'][:8] for p in proofs]},
            }


def team_input(package, development, candidates):
    people = []
    for candidate in candidates:
        proofs = proofs_for(package, development, candidate, TEAM_PROOFS)
        people.append({'lawyer': _profile(package, candidate['name']), 'participations': proofs})
    return {'practice_area': package.get('practice_area'), 'firm': package.get('firm_name'),
            'department_heads': _heads(package), 'lawyers': people}


def c2_input(package, development, bios):
    presented = [c for c in development.get('candidates', []) if c.get('recommendation') == 'present']
    evidence = [{'matter_id': m.get('matter_id'),
                 'client': _public_name(package, _matter(package, m.get('matter_id'))),
                 'summary': _first_sentences(m.get('text'), 2, 60),
                 'result_or_stage': (m.get('completion_status') or '')[:200]}
                for m in development.get('matters', [])]
    return {'firm': package.get('firm_name'), 'practice_area': package.get('practice_area'),
            'directory': package.get('directory'), 'original_c2': package.get('c2_source', ''),
            'current_band': package.get('current_band'), 'requested_target': package.get('requested_target'),
            'ranking_verification': package.get('ranking_verification') or {},
            'original_strategy': development.get('original_strategy', ''),
            'decisions': [{'name': c['name'], **_decision(c)} for c in development.get('candidates', [])],
            'presented': [c['name'] for c in presented],
            'evidence': evidence,
            'already_said': {'b10': development.get('b10', ''), 'b9': bios}}


def code_findings(package, strategy, development):
    """Code postconditions, exact and free: confidential names and figures in every B9 and
    in C2, and a C2 that asks for a ranking."""
    from core.editorial_construction import privacy_faults, aspiration_faults
    from core.public_privacy import public_privacy_findings
    found = {}
    for candidate in development.get('candidates', []):
        faults = privacy_faults(package, strategy, {**candidate, 'profile_coverage': []})
        if faults:
            found[f'B9:{candidate["name"]}'] = faults
    c2 = [f for f in public_privacy_findings(package, strategy, development) if f['path'] == 'c2']
    c2 = ['PRIVACY: C2 prints figures of confidential mandate ' + f['matter_id'] + '; state the scale qualitatively and no size for a confidential amount.' for f in c2]
    c2 += aspiration_faults(package, {'c2': development.get('c2', '')})
    if c2:
        found['C2'] = c2
    return found


def _run(invoke, state, unit, schema, task, payload):
    value, trace = invoke({**state, 'rag_disabled': True, 'rag_unit': unit}, 'development', schema, task, payload)
    return value, trace


def build(state, invoke):
    """Write every B9 and C2 of a finished development; return the new development and a report."""
    package, strategy = state['package'], state.get('strategy') or {}
    development = copy.deepcopy(state['development'])
    candidates = development.get('candidates', [])
    presented = [i for i, c in enumerate(candidates) if c.get('recommendation') == 'present']
    team = [i for i, c in enumerate(candidates) if c.get('recommendation') != 'present']
    report = {'version': VERSION, 'calls': [], 'rewrites': [], 'code_findings': {}, 'check': None}
    inputs = {}
    withheld = masks(package)
    for i in presented:
        payload = mask(bio_input(package, development, candidates[i]), withheld)
        inputs[f'B9:{candidates[i]["name"]}'] = payload
        task = B9_TASK.format(low=B9_WORDS[0], high=B9_WORDS[1])
        value, _ = _run(invoke, state, 'bio', FinaleBio, task, payload)
        candidates[i] = {**candidates[i], 'submission_bio': value['submission_bio'], 'finale_argument': value.get('argument', ''),
                         'finale_proofs': [p for p in payload['proofs'] if p['id'] in (value.get('proofs_used') or [])]}
        report['calls'].append(f'B9:{candidates[i]["name"]}')
    if team:
        payload = mask(team_input(package, development, [candidates[i] for i in team]), withheld)
        value, _ = _run(invoke, state, 'bio', TeamProfiles, TEAM_TASK.format(low=TEAM_WORDS[0], high=TEAM_WORDS[1]), payload)
        written = {p['name']: p['submission_bio'] for p in value.get('profiles', [])}
        for i in team:
            if written.get(candidates[i]['name']):
                candidates[i] = {**candidates[i], 'submission_bio': written[candidates[i]['name']]}
                inputs[f'B9:{candidates[i]["name"]}'] = next(p for p in payload['lawyers'] if p['lawyer'].get('name') == candidates[i]['name'])
        report['calls'].append('team profiles')
    bios = {c['name']: c.get('submission_bio', '') for c in candidates}
    c2_payload = mask(c2_input(package, development, bios), withheld)
    value, _ = _run(invoke, state, 'institutional', FinaleC2, C2_TASK, c2_payload)
    development['c2'] = value['c2']
    development['finale_reconsideration'] = value.get('reconsideration', '')
    inputs['C2'] = {k: c2_payload[k] for k in ('original_c2', 'decisions', 'evidence')}
    report['calls'].append('C2')
    # Code postconditions first: they are exact and free.
    development['candidates'] = candidates
    report['code_findings'] = code_findings(package, strategy, development)
    sections = {f'B9:{c["name"]}': c['submission_bio'] for c in candidates}
    sections['C2'] = development['c2']
    check, _ = _run(invoke, state, 'review', FinaleCheck, CHECK_TASK,
                    {'b10_already_said': development.get('b10', ''), 'sections': sections,
                     'presented': [candidates[i]['name'] for i in presented], 'inputs': inputs})
    report['check'] = check
    failed = {s['section']: s['defect'] for s in check.get('sections', []) if not s.get('passed')}
    for key, defects in report['code_findings'].items():
        failed[key] = (failed.get(key, '') + ' ' + ' '.join(defects)).strip()
    # One rewrite per failed section, with its exact correction.
    for key, defect in failed.items():
        if key == 'C2':
            payload = {**c2_payload, 'previous_draft': development['c2'], 'correct_this': defect}
            value, _ = _run(invoke, state, 'institutional', FinaleC2, C2_TASK, payload)
            development['c2'] = value['c2']
        else:
            name = key[3:]
            i = next((j for j, c in enumerate(candidates) if c['name'] == name), None)
            if i is None or i not in presented:
                continue  # team profiles are factual; a failed one keeps the check as an observation
            payload = {**mask(bio_input(package, development, candidates[i]), withheld), 'previous_draft': candidates[i]['submission_bio'], 'correct_this': defect}
            value, _ = _run(invoke, state, 'bio', FinaleBio, B9_TASK.format(low=B9_WORDS[0], high=B9_WORDS[1]), payload)
            candidates[i] = {**candidates[i], 'submission_bio': value['submission_bio']}
        report['rewrites'].append(key)
    development['candidates'] = candidates
    development['finale_version'] = VERSION
    return development, report
