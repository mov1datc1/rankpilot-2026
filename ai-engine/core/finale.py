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
- Code postconditions (confidential names and figures, a B9 that narrates its own
  argument, a C2 that asks for a band or a movement); at most one rewrite of a
  section that fails them. A model check was tried and removed: it failed sound
  sections and its rewrites erased legal substance.
Facts can only come from the inputs.
"""
import copy
import re
from typing import List

from pydantic import BaseModel, Field

VERSION = 'finale-v7'
MAX_REWRITES = 2  # v1.0.131: blocking code check; after two rewrites the finding is a delivery observation
PRESENTED_PROOFS = 3
TEAM_PROOFS = 2
B9_WORDS = (150, 350)
TEAM_WORDS = (40, 140)
LEAD = re.compile(r'\b(?:lead|leads|led|co-?lead\w*|head\w*|principal|in charge)\b', re.I)

BRIEF = '''You write one section of a legal-directory submission (Chambers / Legal 500) in
English, in the firm's voice. The case is already decided and its other sections are
written: never change a decision, a category or a fact. Use only facts in the supplied
input. Confidential clients and their figures are already withheld from the input
("a confidential client", "[withheld]"): keep them that way. A withheld amount is never
printed, nor its range; where the input says a mandate is large, a qualitative word for it
("substantial", "significant", "high-value") is permitted. A confidential client must not become
identifiable through a named brand, counterparty, programme or transaction detail:
describe it by its kind ("an international organisation", "a consumer-goods group").'''

B9_TASK = BRIEF + '''

Write the B9 biography of ONE lawyer the firm presents for individual recognition.
B9 answers one question: why does THIS person deserve recognition? It is an argument
about the person, not a summary of their matters: section D/E already tells every
matter, and B10 (supplied as already_said) already presents the practice.

1. Open with who the lawyer is in this practice: current role, confirmed headship, and
   the kind of problem clients bring to them.
2. Make the individual case in two or three points drawn from their profile, the firm's
   own description of them (firm_describes) and the shared decision: their judgement,
   autonomy, the legal sophistication of their own work, how they lead a team, and the
   trust clients or authorities place in them ONLY where a supplied text says so. Never
   infer client behaviour or a client-facing role ("clients seek his direction", "a primary
   client contact") from a title or a lead role. SHOW each point through what the lawyer does;
   never narrate the argument or the evidence ("his individual case rests on", "his case
   for recognition", "evidences", "this role places him", "sole-lead responsibility"),
   and never use a lead or co-lead label as the argument itself.
3. Prove each point with one of the supplied proofs, in a single clause inside a
   sentence about the person (what they did and the result or current stage). Use at
   most three proofs; never a sentence or paragraph that tells a matter, never a list
   of matters, never "was part of the team" more than once.
   The lawyer is the subject only of their own role in the proof (role, lead): leading,
   directing, advising. What the source says the team or the firm did (team_work: the
   response, the arguments, the drafting) stays the team's work: "he leads the challenge,
   in which the team argued that ...", never "he leads the challenge, advancing
   arguments that ..." nor "he argued that ...".
4. Career credentials (education, teaching, offices, prior posts) once, where they
   explain the expertise.
5. End with one factual sentence on what this work shows; no superlatives, no ranking,
   no band, no request.
Length: about {low} to {high} words; shorter is right when the profile is thin. Never
pad, never invent a quality the profile does not show. Return the one-sentence thesis
of the individual case in argument (internal) and the proof ids you used.'''

TEAM_TASK = BRIEF + '''

Write the B9 profile of each listed lawyer the firm does NOT present for individual
recognition this year. Each profile is factual and never generic: current role, the experience this practice gives
them, credentials, and their participations with the legal work those teams did, taken from
team_work ("his experience includes participation in international arbitration mandates
involving regulatory and constitutional law; he formed part of the team that assessed the
regulatory measures, examined their compatibility with constitutional law and supported the
arguments on State responsibility"). Experience stated from an accredited participation is
permitted; a leadership role, a personal execution of an act or a whole career drawn from one
matter is not. No argument for recognition, no category, no request, no superlatives. About
{low} to {high} words each; shorter only when the sources say little about the work. Return
one entry per listed name.'''

C2_TASK = BRIEF + '''

Write C2: the firm's feedback on the directory's coverage of this practice. It is not a
presentation of the practice (B10 does that) and not the lawyers' biographies (B9 does
that): both are supplied as already_said, and C2 must not repeat their sentences or
their proofs. C2 answers: what should the researcher reconsider, and why?
(a) Start from the current coverage as the firm reads it (original_c2 gives the firm's
    own reading; keep it when it is substantive). When coverage_verified is false, the
    directory's table and its individual entries were not verified: never state as a fact
    whether the firm or a lawyer appears in a table, at what position, or what the current
    coverage says; speak of the firm's own reading ("we consider that ...").
(b) State the precise aspect that deserves reconsideration: the practice's position, a
    named lawyer, a capability or type of work the coverage does not reflect. When
    original_c2 argues from people (a leadership structure, autonomy, client reliance),
    that argument stays, one lawyer at a time.
(c) Support it with evidence chosen for that point only: a mandate in a clause, never
    a summary of a matter. The same mandates as B10 or B9 may be used, but for the point
    C2 makes, never with their sentences. When original_c2 makes a substantive argument,
    that argument is the backbone of C2: keep its thesis and its people, and do not
    replace it with a different or minor matter.
(d) Close once, at the end, on the case's objective (objectives / requested_target),
    stated as the conclusion the evidence demonstrates, never as a request: for a
    practice not yet in the table, that this is the work of a practice that belongs in
    it ("This body of work is that of a Regulatory practice that belongs in the
    Chambers table"); for a ranked practice, the band the work demonstrates ("those of
    a Band 1 practice"). Name the lawyers the firm presents for individual recognition
    in that same closing, by name, never with the internal decision label of their
    category. Never a petition ("seeks", "requests", "should be ranked", "supports /
    merits / deserves recognition or inclusion"), never a movement ("move up", "a
    higher band", "promotion"), never "first-time" or "for the first time".
Usually 250 to 450 words; at most 1,000. Return the one-sentence reconsideration point
in reconsideration (internal).'''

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
        if not mid or mid in seen or _matter(package, mid).get('public_use_restricted'):
            continue  # a mandate the source forbids describing publicly is never a B9 proof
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
                       'team_work': team_work(matter),
                       'result_or_stage': (narrative.get('completion_status') or '')[:300]})
    return proofs


def team_work(matter):
    """The source's sentences where the team or the firm did the work: one implementation, core.fact_check."""
    from core.fact_check import team_acts
    return team_acts(matter)


def _profile(package, name):
    person = next((p for p in package.get('lawyers', []) if (p.get('name') or p.get('fullName')) == name), {})
    return {k: person.get(k) for k in ('name', 'role', 'bio', 'key_focus', 'standout_work', 'is_partner') if person.get(k)}


def _heads(package):
    return [h.get('name') for h in ((package.get('filing_details') or {}).get('heads') or []) if h.get('name')]


def _decision(candidate):
    return {k: candidate.get(k) for k in ('recommendation', 'suggested_ranking', 'why_candidate', 'category_rationale', 'current_ranking') if candidate.get(k)}


def firm_describes(package, name):
    """The firm's own sentences about this lawyer in its original B10 and C2."""
    surname = name.split()[-1] if name.split() else name
    found = []
    for key in ('b10_source', 'c2_source'):
        for sentence in re.split(r'(?<=[.!?])\s+', str(package.get(key) or '')):
            if re.search(r'\b' + re.escape(surname) + r'\b', sentence) and sentence not in found:
                found.append(sentence.strip())
    return found[:8]


def bio_input(package, development, candidate):
    proofs = proofs_for(package, development, candidate, PRESENTED_PROOFS)
    return {'lawyer': _profile(package, candidate['name']), 'firm_describes': firm_describes(package, candidate['name']),
            'department_heads': _heads(package),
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
                for m in development.get('matters', []) if not _matter(package, m.get('matter_id')).get('public_use_restricted')]
    return {'firm': package.get('firm_name'), 'practice_area': package.get('practice_area'),
            'directory': package.get('directory'), 'original_c2': package.get('c2_source', ''),
            'current_band': package.get('current_band'), 'requested_target': package.get('requested_target'),
            'ranking_verification': package.get('ranking_verification') or {},
            # v1.0.131 graph probe: an unverified table was stated as fact ("does not currently appear").
            'coverage_verified': str((package.get('ranking_verification') or {}).get('status', '')).startswith('verified'),
            'original_strategy': development.get('original_strategy', ''),
            'decisions': [{'name': c['name'], **_decision(c)} for c in development.get('candidates', [])],
            'presented': [c['name'] for c in presented],
            'evidence': evidence,
            'already_said': {'b10': development.get('b10', ''), 'b9': bios}}


NARRATED = re.compile(r"\b(?:(?:his|her|their) (?:individual )?case(?: for recognition)? rests on|case for recognition|"
                      r"evidenc(?:es|ing) (?:his|her|their)|this role places (?:him|her|them)|sole-lead responsibility)\b", re.I)
MOVEMENT = re.compile(r"\b(?:mov(?:e|ing) up|higher band|up one band|one band or tier|promot\w+|upgrad\w+|"
                      r"first[- ]time\s+(?:recognition|rankings?|inclusion|listing|entry)|"
                      # v1.0.131 Claude/Terra A/B: "supports reconsideration of the firm's current Band 4 position",
                      # "X and Y are each presented as Entry-band candidates". A positioning stated as the
                      # conclusion of the evidence ("those of a Band 1 practice") stays valid (v1.0.125).
                      # v1.0.131 final run: "is presented as an Entry-band candidate" is no longer a
                      # petition here; the C2 contract names presented lawyers and states categories once
                      # as a conclusion (editorial owner, 27 Nov). A check that contradicted the task stopped the case.
                      r"reconsider\w*[^.]{0,60}\b(?:band|tier|ranking|position)\b)", re.I)
# v1.0.131 full run: "the record supports first-time recognition" (a petition; v1.0.113 contract).
# "supports the recognition of foreign awards" is law, not a petition: "recognition of X" only
# counts when X is the firm, the practice, its team or one of its lawyers.
RECOGNITION = re.compile(r"\b(?:supports?|justif(?:y|ies)|merits?|warrants?|deserves?)\s+(?:(?:its|their|the|a|an|first[- ]time|initial|formal|individual)\s+)*"
                         r"(?:[\w-]+(?:'s|’s)\s+)?(?:recognition|inclusion|listing|ranking)\b(?:\s+(?:of|for)\s+(?P<obj>(?:[\w’'-]+\s*){1,4}))?", re.I)


def petitions(package, text):
    own = [w for w in [package.get('firm_name') or ''] + [l.get('name') or '' for l in package.get('lawyers', [])] for w in w.split() if len(w) > 3]
    own_re = re.compile(r"\b(?:practice|firm|team|department|group|us|our|it|them|him|her|" + '|'.join(map(re.escape, own)) + r")\b" if own else r"\b(?:practice|firm|team|department|group|us|our|it|them|him|her)\b", re.I)
    return [m.group(0).strip() for m in RECOGNITION.finditer(text or '') if not m.group('obj') or own_re.search(m.group('obj'))]


# The writers see proofs as P1, P2...; the label never belongs in the submission (v1.0.131 Claude/Terra A/B).
PROOF_LABEL = re.compile(r"\s*\((?:P\d+(?:\s*[,;/]\s*|\s+and\s+)?)+\)")


def clean(text):
    return PROOF_LABEL.sub('', text or '')


def finish_bio(text, package, name):
    """Proof labels out, then the same B9 text rules as the construction (v1.0.131 full run)."""
    from core.prose_rules import polish_bio_text
    return polish_bio_text(clean(text), package, name)


def finish_c2(text, package):
    """Proof labels out, then the same C2 rules as the construction: the final stage wrote after
    them and "first-time recognition" came back (v1.0.119 regression, v1.0.131 full run)."""
    from core.prose_rules import polish_institutional
    return polish_institutional(clean(text), 'c2', package)


def code_findings(package, strategy, development):
    """Blocking code postconditions of the stage's B9 and C2: the stage's own checks (a bound
    confidential profile client, a B9 that narrates its argument) and every check of
    core.fact_check on these fields (privacy, actor, ranking, petition, identity). Keys: 'B9:<name>', 'C2'."""
    from core.editorial_construction import privacy_faults
    from core import fact_check
    found = {}
    candidates = development.get('candidates', [])
    for candidate in candidates:
        faults = privacy_faults(package, strategy, {**candidate, 'profile_coverage': []})
        narrated = NARRATED.findall(candidate.get('submission_bio', '')) if candidate.get('recommendation') == 'present' else []
        if narrated:
            faults.append('B9 narrates its own argument ("' + '", "'.join(narrated[:3]) + '"): show what the lawyer does instead.')
        if faults:
            found[f'B9:{candidate["name"]}'] = faults
    for f in fact_check.findings(package, strategy, development):
        if f['path'] == 'c2':
            key = 'C2'
        elif f['path'].endswith('/submission_bio'):
            key = 'B9:' + candidates[int(f['path'].split('/')[1])]['name']
        else:
            continue
        if f['fault'] not in found.setdefault(key, []):
            found[key].append(f['fault'])
    return found


def retire_bindings(development):
    """One contract per field (v1.0.131 root-cause inventory). The construction bound its own
    B9/C2 text with literal quotes (c2_quote, the personal and profile public_quote), checked
    in fifteen modules; once the stage rewrites B9 and C2 those quotes describe a text that no
    longer exists, and their guards vetoed the new text (a reverted C2 polish, 20 release errors).
    The quotes are retired here, once. A career mention (former employer, association) is bound
    to the new B9 sentence that names it, so the renderer still keeps it out of anonymization."""
    for link in development.get('institutional_execution') or []:
        if 'c2_quote' in link:
            link['c2_quote'] = ''
    for candidate in development.get('candidates', []):
        bio = str(candidate.get('submission_bio') or '')
        sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', bio) if s.strip()]
        for item in candidate.get('submission_case_coverage') or []:
            item['public_quote'] = ''
        for item in candidate.get('profile_coverage') or []:
            entity = str(item.get('entity_name') or '')
            hits = [s for s in sentences if entity and entity in s] if item.get('relationship') in ('former_employer', 'professional_association') else []
            item['public_quote'] = hits[0] if len(hits) == 1 and hits[0].count(entity) == 1 else ''
    return development


def _run(invoke, state, unit, schema, task, payload, traces=None):
    value, trace = invoke({**state, 'rag_disabled': True, 'rag_unit': unit}, 'development', schema, task, payload)
    if traces is not None and trace:
        traces.append(trace[-1])
    return value, trace


def _parallel(jobs):
    """Run independent calls together (each B9 and the team profiles); results in job order."""
    if len(jobs) < 2:
        return [job() for job in jobs]
    from concurrent.futures import ThreadPoolExecutor
    from core.editorial_construction import parallel_units
    with ThreadPoolExecutor(max_workers=max(1, min(len(jobs), parallel_units()))) as pool:
        return [f.result() for f in [pool.submit(job) for job in jobs]]


def build(state, invoke):
    """Write every B9 and C2 of a finished development; return the new development and a report."""
    package, strategy = state['package'], state.get('strategy') or {}
    development = copy.deepcopy(state['development'])
    candidates = development.get('candidates', [])
    presented = [i for i, c in enumerate(candidates) if c.get('recommendation') == 'present']
    team = [i for i, c in enumerate(candidates) if c.get('recommendation') != 'present']
    traces = []
    report = {'version': VERSION, 'calls': [], 'rewrites': [], 'code_findings': {}, 'trace': traces}
    withheld = masks(package)
    task = B9_TASK.format(low=B9_WORDS[0], high=B9_WORDS[1])
    bio_payloads = {i: mask(bio_input(package, development, candidates[i]), withheld) for i in presented}
    jobs = [(lambda i=i: _run(invoke, state, 'bio', FinaleBio, task, bio_payloads[i], traces)[0]) for i in presented]
    if team:
        team_payload = mask(team_input(package, development, [candidates[i] for i in team]), withheld)
        jobs.append(lambda: _run(invoke, state, 'bio', TeamProfiles, TEAM_TASK.format(low=TEAM_WORDS[0], high=TEAM_WORDS[1]), team_payload, traces)[0])
    results = _parallel(jobs)
    for i, value in zip(presented, results):
        candidates[i] = {**candidates[i], 'submission_bio': finish_bio(value['submission_bio'], package, candidates[i]['name']), 'finale_argument': value.get('argument', ''),
                         'finale_proofs': [p for p in bio_payloads[i]['proofs'] if p['id'] in (value.get('proofs_used') or [])]}
        report['calls'].append(f'B9:{candidates[i]["name"]}')
    if team:
        written = {p['name']: p['submission_bio'] for p in results[-1].get('profiles', [])}
        for i in team:
            if written.get(candidates[i]['name']):
                candidates[i] = {**candidates[i], 'submission_bio': finish_bio(written[candidates[i]['name']], package, candidates[i]['name'])}
        report['calls'].append('team profiles')
    bios = {c['name']: c.get('submission_bio', '') for c in candidates}
    c2_payload = mask(c2_input(package, development, bios), withheld)
    value, _ = _run(invoke, state, 'institutional', FinaleC2, C2_TASK, c2_payload, traces)
    development['c2'] = finish_c2(value['c2'], package)
    development['finale_reconsideration'] = value.get('reconsideration', '')
    report['calls'].append('C2')
    # Only exact code postconditions buy a rewrite (v1.0.131 A/B: a model check failed
    # sound sections as "identifiable" and its rewrites erased legal substance; a
    # 307-word C2 became 49 words). Blocking since the root-cause inventory: a failed
    # section is rewritten with the exact correction, at most MAX_REWRITES times.
    development['candidates'] = candidates
    report['code_findings'] = code_findings(package, strategy, development)
    development = enforce(state, invoke, development, report, traces, bio_payloads, c2_payload)
    development['finale_version'] = VERSION
    return retire_bindings(development), report


def rewrite(state, invoke, development, faults, traces, bio_payloads=None, c2_payload=None):
    """Rewrite the named sections ({'C2' | 'B9:<name>': [faults]}) with their exact corrections.
    Used by the blocking check and by a final-judge repair of B9/C2 (v1.0.131): the section is
    rewritten under the stage's contract, never by the construction-era repairer."""
    package = state['package']
    withheld = masks(package)
    candidates = development.get('candidates', [])
    task = B9_TASK.format(low=B9_WORDS[0], high=B9_WORDS[1])
    done = []
    for key, items in faults.items():
        defect = ' '.join(items)
        if key == 'C2':
            base = c2_payload or mask(c2_input(package, development, {c['name']: c.get('submission_bio', '') for c in candidates}), withheld)
            value, _ = _run(invoke, state, 'institutional', FinaleC2, C2_TASK, {**base, 'previous_draft': development.get('c2', ''), 'correct_this': defect}, traces)
            development['c2'] = finish_c2(value['c2'], package)
        else:
            name = key[3:]
            i = next((j for j, c in enumerate(candidates) if c['name'] == name), None)
            if i is None or candidates[i].get('recommendation') != 'present':
                continue  # a team profile keeps its finding as an observation
            base = (bio_payloads or {}).get(i) or mask(bio_input(package, development, candidates[i]), withheld)
            value, _ = _run(invoke, state, 'bio', FinaleBio, task, {**base, 'previous_draft': candidates[i].get('submission_bio', ''), 'correct_this': defect}, traces)
            candidates[i] = {**candidates[i], 'submission_bio': finish_bio(value['submission_bio'], package, name)}
        done.append(key)
    development['candidates'] = candidates
    return development, done


def enforce(state, invoke, development, report, traces, bio_payloads=None, c2_payload=None):
    """Blocking: rewrite every section that fails a code check, recheck, at most MAX_REWRITES rounds."""
    package, strategy = state['package'], state.get('strategy') or {}
    presented = {'B9:' + c['name'] for c in development.get('candidates', []) if c.get('recommendation') == 'present'} | {'C2'}
    for _ in range(MAX_REWRITES):
        failing = {k: v for k, v in code_findings(package, strategy, development).items() if k in presented}
        if not failing:
            break
        development, done = rewrite(state, invoke, development, failing, traces, bio_payloads, c2_payload)
        report['rewrites'].extend(done)
    report['remaining_findings'] = code_findings(package, strategy, development)
    return development


def owns(defect):
    """A final-judge defect on a B9 or on C2: the stage rewrites it under its own contract."""
    return (isinstance(defect, dict) and defect.get('owner') != 'user' and defect.get('scope') != 'letter'
            and bool(re.fullmatch(r'candidates/\d+/submission_bio|c2', str(defect.get('field_path') or ''))))


def repair(state, development):
    """Rewrite B9/C2 for the final judge's defects and any remaining code finding (v1.0.131).

    The construction-era repairer rewrote the stage's sections with its own contract and
    brought back what the stage forbids (paid repair test, 30 Nov). Idempotent: each defect
    and each code finding is attempted once per development (finale_repairs), so a later
    continuation never pays for the same rewrite again. Returns (development, rewritten, trace)."""
    import hashlib
    package, strategy = state['package'], state.get('strategy') or {}
    development = copy.deepcopy(development)
    candidates = development.get('candidates', [])
    done = set(development.get('finale_repairs') or [])
    tag = lambda key, text: hashlib.sha256((key + '|' + str(text)).encode()).hexdigest()[:16]
    faults = {}
    for defect in state.get('repair_feedback') or []:
        if not owns(defect):
            continue
        path = defect['field_path']
        key = 'C2' if path == 'c2' else 'B9:' + str((candidates[int(path.split('/')[1])] if int(path.split('/')[1]) < len(candidates) else {}).get('name'))
        text = str(defect.get('message') or '') + (' Text to correct: "' + str(defect['artifact_quote']) + '".' if defect.get('artifact_quote') else '')
        if tag(key, text) not in done:
            faults.setdefault(key, []).append(text)
            done.add(tag(key, text))
    presented = {'B9:' + c['name'] for c in candidates if c.get('recommendation') == 'present'} | {'C2'}
    # Any other validation error on these fields (auditor voice, a repeated sentence) is the stage's too.
    from core.editorial_development import development_errors
    for error in development_errors(package, strategy, development):
        m = re.search(r'(?:candidates/(\d+)/submission_bio|\bc2)\s*$', str(error))
        if m and not str(error).startswith(('Etapa final', 'Hecho del caso')):
            key = 'C2' if m.group(1) is None else 'B9:' + str(candidates[int(m.group(1))].get('name'))
            if tag(key, error) not in done:
                faults.setdefault(key, []).append(str(error))
                done.add(tag(key, error))
    for key, items in code_findings(package, strategy, development).items():
        for text in items:
            if key in presented and tag(key, text) not in done:
                faults.setdefault(key, []).append(text)
                done.add(tag(key, text))
    faults = {k: v for k, v in faults.items() if k in presented}
    if not faults:
        return development, False, list(state.get('trace', []))
    traces, report = [], {'rewrites': []}
    development, _ = rewrite(state, graph_invoke, development, faults, traces)
    development = enforce(state, graph_invoke, development, report, traces)
    development['finale_repairs'] = sorted(done)
    return retire_bindings(development), True, list(state.get('trace', [])) + traces


# ---------------------------------------------------------------- the graph

def enabled():
    """On by default since v1.0.131; RANKPILOT_FINALE=off returns to the construction-era B9/C2."""
    import os
    return os.environ.get('RANKPILOT_FINALE', 'on').strip().lower() not in ('0', 'false', 'off')


def section_model(schema):
    """Per-section model: RANKPILOT_FINALE_C2_MODEL / RANKPILOT_FINALE_B9_MODEL; empty = the graph's model."""
    import os
    key = 'RANKPILOT_FINALE_C2_MODEL' if schema is FinaleC2 else 'RANKPILOT_FINALE_B9_MODEL'
    return os.environ.get(key, '').strip()


def graph_invoke(state, role, schema, task, payload):
    model = section_model(schema)
    if model.startswith('claude-'):
        from utils.anthropic_role import invoke_claude
        return invoke_claude(state, role, schema, task, payload, model)
    from core.review_graph import invoke_role
    return invoke_role(state, role, schema, task, payload)


def due(state):
    """Run once per development, before a fresh Audit (a letter repair keeps the written sections)."""
    development = state.get('development') or {}
    return (enabled() and development.get('candidates') is not None and not state.get('letter')
            and development.get('finale_version') != VERSION)


def before_audit(state):
    """The Audit reads the final B9s, so the stage runs first in the writer node."""
    development, report = build(state, graph_invoke)
    trace = list(state.get('trace', [])) + report.pop('trace')
    return {**state, 'development': development, 'trace': trace, 'finale_report': report}


FINALE_B9_REVIEW = ('Verify this B9 against these sources only. Every fact, role, credential and result it states must be '
                    'supported. It is the lawyer\'s individual case (role, judgement, autonomy, client trust, legal '
                    'sophistication) proved by the mandates it chose, at most three, each a clause with their own '
                    'contribution and its result or current stage. It does NOT need to cover other mandates, every profile '
                    'credential or re-tell a matter: section D/E and the Audit carry them. No confidential client or '
                    'figure may be identifiable; no band or ranking request. Person: ')
FINALE_C2_REVIEW = ('Verify this C2 against these sources: it starts from the current coverage, argues the one aspect it asks '
                    'the researchers to reconsider with supported evidence, keeps the firm\'s own thesis, concludes once, '
                    'and never asks for a band, a tier or a movement. Every fact must be supported; it does not need to '
                    'repeat B10, the B9s or every mandate.')


def obligations(package, strategy, proposal, result, register):
    """With the final stage, B9 and C2 are reviewed against ITS contract.

    The construction-era obligations asked every B9 for every attributed mandate,
    every profile unit and a literal quote for each (personal_case, depth, profile,
    b9_audit_consistency) and C2 for each argument: the final judge would fail a
    three-proof B9 and send it back to the inventory. The confirmed-head obligation
    stays (it is a fact), and the Audit/B9 consistency is checked from the Audit side.
    """
    if not proposal.get('finale_version'):
        return result
    kept = [o for o in result if not (
        (o['field'].endswith('/submission_bio') and not o['id'].startswith('head:'))
        or o['field'] == 'c2' or o['id'].startswith('personal_audit:'))]
    people = {str(p.get('name') or p.get('fullName') or '').casefold(): p for p in package.get('lawyers', [])}
    for i, candidate in enumerate(proposal.get('candidates', [])):
        if not str(candidate.get('submission_bio') or '').strip():
            continue
        person = people.get(str(candidate.get('name') or '').casefold(), {})
        ids = [p['matter_id'] for p in candidate.get('finale_proofs') or []] or [
            s['matter_id'] for s in candidate.get('supporting_matters', [])[:PRESENTED_PROOFS]]
        sources = [person] + [register[m] for m in ids if m in register]
        kept.append({'id': f'finale:{i}:b9', 'field': f'candidates/{i}/submission_bio', 'sources': sources,
                     'instruction': FINALE_B9_REVIEW + str(candidate.get('name')), 'output_scope': 'submission'})
        if candidate.get('recommendation') == 'present':
            kept.append({'id': f'finale:{i}:audit', 'field': 'leadership', 'sources': sources, 'output_scope': 'audit',
                         'instruction': 'The Audit argument for ' + str(candidate.get('name')) + ' agrees with their B9 and never contradicts it: '
                                        'same role, same proofs and results; the Audit may add internal gaps and other mandates. B9: '
                                        + str(candidate.get('submission_bio'))})
    core = [register[d['matter_id']] for d in strategy.get('matters', []) if d.get('disposition') == 'core' and d['matter_id'] in register]
    kept.append({'id': 'finale:c2', 'field': 'c2', 'sources': core, 'instruction': FINALE_C2_REVIEW, 'output_scope': 'submission'})
    return kept


def governs(proposal):
    """One decision, used by every validator and repairer (v1.0.131 final run): the stage owns
    B9 and C2 once it has written them, and also before, when it is on, because it will
    rewrite them. The construction-era B9/C2 contract never applies to such a case."""
    return bool((proposal or {}).get('finale_version')) or enabled()


def reviewed_later(path):
    """Before the final stage the field review skips what the final stage rewrites."""
    return enabled() and (path == 'c2' or path.endswith('/submission_bio'))
