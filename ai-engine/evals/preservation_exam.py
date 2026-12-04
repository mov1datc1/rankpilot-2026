"""The preservation exam: a delivered Submission against the ORIGINAL it was built from.

Why it exists. Until v1.0.136 three instruments accepted a version: the final judge (eight
criteria), the norm exam (the reviewer against the editorial owner's sixteen answers) and the
Audit exam (a written Audit against her seventy reasons to reject one). None of them compares
what the tool delivers with what the firm had already written. The first test on an original
the editorial owner had edited herself showed the gap: every instrument was satisfied and the
work highlights had lost a third of their content, the client's business and the context that
explains why a mandate matters among it. Her principle (4 Dec 2026):

  The rewriting process must preserve all strategically relevant factual, legal, commercial,
  sectoral and contextual information contained in the source submission. Information may be
  reorganised, consolidated or refined, but must not be removed merely to achieve conciseness.

It is not a word count: she asks for no minimum length. The unit is the informative element.

Part 1, one ruling per work highlight: the reviewer lists the informative elements of the
ORIGINAL record and says where each one is in the delivered record.
Part 2, one reading of C2, the Audit and the Submission together: the coherence her review
asks for (C2 built from the Audit's conclusions, matters with potential, inconsistencies and
confidentiality, roles, horizontal and vertical benchmarking).

It is a measuring instrument, not an approval, and it changes nothing in production.

  PYTHONPATH=. python -m evals.preservation_exam dry
  PYTHONPATH=. python -m evals.preservation_exam live <case.json> [--out result.json] [--only matters|coherence]
                                                 [--matters-from earlier-result.json]

case.json (private, never committed):
  {"objectives": text, "c2_original": text, "c2_delivered": text, "audit": text, "submission": text,
   "matters": [{"label": text, "section": "D" | "E", "original": text, "delivered": text,
                "original_narrative": text, "delivered_narrative": text}],
   "owner_verdicts": {"K01": "failed", ...}}   optional: what the editorial owner herself said of this case
"""
import json
import sys
from typing import List, Literal
from pydantic import BaseModel, ConfigDict, Field, create_model

KINDS = {
    'client': "who the client is: its identity, activity, business model, relevance in its market",
    'context': 'the economic, sectoral, market or regulatory setting that explains the stakes',
    'commercial': "the client's commercial objective, the stakes, the exposure, the scale",
    'legal_problem': 'the legal question, obstacle or risk that motivated the mandate',
    'legal_work': 'what the firm did: mechanisms, instruments, procedures, strategy, arguments',
    'role': 'who led, co-led, was responsible for a part of the work or took part in it',
    'outcome': 'the result obtained or the stage the matter is at',
    'significance': 'why the mandate matters: precedent, impact, what it shows',
    'other': 'jurisdictions, other advisers, dates and any other fact of the record',
}
LOSSES = ('weakened', 'lost', 'altered')
BATCH = 3

MATTER_INSTRUCTION = '''You are comparing work highlights of a law-firm directory submission: for each
matter the payload gives the ORIGINAL record the firm wrote (every field of the form) and the
DELIVERED record a tool produced from it (every field as printed). Rule on EACH matter.

List the informative elements of the ORIGINAL: one element per distinct piece of information,
each once, in the original's own words (at most 22 words; shorten with an ellipsis, never
paraphrase). Cover the whole record, the short fields included. Classify each by kind
(kinds in the payload) and give it a weight:
- strategic: it helps a directory researcher understand why the mandate matters or what the
  firm did. The client's identity, activity, business model and relevance in its market are
  strategic when they explain the importance of the mandate; so are the economic, sectoral
  and commercial context, the legal problem, the mechanisms used, the roles, the result and
  the significance.
- accessory: form boilerplate, a courtesy formula, a second statement of an element already
  listed, or bare self-praise that carries no fact ("cutting-edge expertise").
Then say where the element is in the DELIVERED record, reading all of its fields:
- kept: the delivered record states it with the same substance, in the same field or
  reorganised inside the narrative. A refined or consolidated wording is kept.
- relocated: the delivered record states it with the same substance in ANOTHER field than the
  original did (name that field in note).
- weakened: it is still there, but generalised or stripped of the specific substance that
  made it informative (say in note what is missing).
- lost: the delivered record does not state it anywhere.
- altered: the delivered record states something different about that fact (say what in note).
For weakened, lost and altered give the reason the records themselves show, or none:
- confidentiality: the original itself restricts that datum and the delivered section is public.
- contradiction: the original gives two incompatible versions of that very fact.
- promotional: the element is a bare claim of standing with no fact behind it.
- none: nothing in the records explains the removal. Conciseness is not a reason.
A matter value, a lead partner, a jurisdiction or a status printed in its own field of the
delivered record is kept there; it is not lost because the narrative does not repeat it. A
client description that the original gives in the client field or in the narrative, and that
appears in no field of the delivered record, is lost.
confidentiality_conflicts: a datum the ORIGINAL marks as confidential or restricted (for
example a value field that says "Confidential") that the DELIVERED record prints in a
publishable (section D) field or narrative; or the reverse contradiction inside the original
itself. A restriction is an explicit mark on the datum ("Confidential", "not for
publication", "do not disclose"); the printed label of a form field is not one. Quote the
datum and name the field. Empty list when there is none.
additions: a fact the DELIVERED record states that the ORIGINAL record gives nowhere. Empty
list when there is none. Be strict and literal: this is a count, not an approval.'''


class Element(BaseModel):
    model_config = ConfigDict(extra='forbid')
    kind: Literal['client', 'context', 'commercial', 'legal_problem', 'legal_work', 'role', 'outcome', 'significance', 'other']
    original: str = Field(max_length=220, description="The element in the original's own words, at most 22 words.")
    weight: Literal['strategic', 'accessory']
    status: Literal['kept', 'relocated', 'weakened', 'lost', 'altered']
    reason: Literal['none', 'confidentiality', 'contradiction', 'promotional'] = Field(description='For weakened, lost and altered only; none for kept and relocated.')
    note: str = Field(max_length=200, description='For relocated, weakened and altered: the field it moved to, what is missing or what the delivered record says instead. Empty string otherwise.')


class MatterRuling(BaseModel):
    model_config = ConfigDict(extra='forbid')
    elements: List[Element] = Field(max_length=32)
    confidentiality_conflicts: List[str] = Field(max_length=4)
    additions: List[str] = Field(max_length=4)


def matter_schema(keys):
    return create_model('PreservationExam', __config__=ConfigDict(extra='forbid'), **{key: (MatterRuling, ...) for key in keys})


# Her review of 4 Dec 2026, by the number of her own point. Points 2 and 6 are Part 1.
BLOCKS = {
    '1 C2 and the Audit': {
        'K01': "C2 concedes that the firm's own current band or position is accurate while the objective is a higher one. Acknowledging the general quality of the directory's coverage of the market is NOT this.",
        'K02': 'With an objective that contests the current positioning, the contest of that positioning is not the thesis of the opening paragraph of C2: it opens on something else, or accepts the position first.',
        'K03': 'The mandate the Audit names as its hero (main matter) is absent from C2.',
        'K04': 'C2 rests its argument on a mandate the Audit rates insufficiently documented, weak or contradictory.',
        'K05': 'The differentiation or competitive conclusion the Audit reaches is absent from C2.',
        'K06': 'C2 keeps the argument and the order of the original C2 and rewords it, instead of building its case from the conclusions of the Audit (its strongest mandates, its differentiation, its comparison with the other firms).',
        'K07': 'C2 drops a thesis or an argument of the original C2 that the Audit does not contradict.',
        'K08': 'A statement of the Submission contradicts a finding or a recommendation of the Audit.',
    },
    '3 matters with potential': {
        'K09': 'The Audit presents the exclusion or the reserve of a matter whose practice component is insufficiently documented as a decision already taken, instead of a provisional one held until the firm answers concrete questions meant to identify and develop that component. A question asked next to an exclusion already decided fails this.',
        'K10': 'The Audit does not place each matter in one of four situations, with these or equivalent labels: sufficiently documented; strategic potential whose evidence needs expanding; contradictory information to clarify; lack of relevance to the practice confirmed. A matter with contradictory information labelled like a merely under-documented one fails this.',
        'K11': 'The Audit treats an absence of evidence as an absence of relevant work.',
    },
    '4 individual roles': {
        'K12': 'For the lawyers it assesses, the Audit does not distinguish four levels: autonomous leadership, co-leadership, specialised technical responsibility and participation as a team member. An Audit that knows only leader, co-leader and team member fails this.',
    },
    '5 inconsistencies and confidentiality': {
        'K13': 'An inconsistency the Audit detects is not turned into a specific follow-up question that would recover the evidence (which proceeding, which decision, its date, amount and grounds): there is only a request to confirm which version is right, or no question.',
        'K14': 'A datum the original marks confidential is printed in a publishable section or field (confidentiality_conflicts lists what the matter comparison found), and the Audit does not flag it for resolution before the final delivery.',
    },
    '7 competitive benchmarking': {
        'K15': 'The competitive analysis does not carry out two different analyses: a horizontal one against the current-band peers (what differentiates the practice from its direct competitors) and a vertical one against the target-band benchmarks (whether the evidence supports a candidacy for the higher band). Labelling each competitor with its band and asking the same question of all of them fails this.',
        'K16': 'The absence of a specialisation that a higher-band competitor has is read as a competitive weakness or gap, instead of assessing equivalence in sophistication, complexity, commercial relevance and institutional depth.',
        'K17': 'Total years of recognition in the directory are stated as years in a specific band, without historical evidence of the band of each year.',
    },
}
CRITERIA = {key: text for block in BLOCKS.values() for key, text in block.items()}

COHERENCE_INSTRUCTION = '''You are examining the documents a tool delivered for ONE law-firm directory
submission against the editorial owner's review of them: the C2 section (feedback on coverage)
with the firm's original C2, the internal Audit and the whole Submission. Rule on EVERY
criterion:
- failed: the documents do what the criterion describes. Quote the passage, or name the
  concrete absence (what is missing and where it should be).
- met: they do not do it.
- not_applicable: this case gives no occasion for the criterion.
Judge the documents as they are written. Do not fail a criterion for a matter of style. Be
strict and literal: this is a count, not an approval.'''


class Ruling(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Literal['met', 'failed', 'not_applicable']
    evidence: str = Field(max_length=300, description='For failed only: the quoted passage or the concrete absence, in at most 40 words. Empty string for met and not_applicable.')


def coherence_schema(keys=tuple(CRITERIA)):
    return create_model('CoherenceExam', __config__=ConfigDict(extra='forbid'), **{key: (Ruling, ...) for key in keys})


def words(text):
    return len(str(text or '').split())


def matter_summary(ruling):
    """Counts for one matter. A failure is a strategic element weakened, lost or altered with
    no reason in the records; a removal with a reason is listed apart, because the Audit must
    account for it."""
    strategic = [e for e in ruling.get('elements') or [] if e.get('weight') == 'strategic']
    failures = [e for e in strategic if e.get('status') in LOSSES and e.get('reason') == 'none']
    justified = [e for e in strategic if e.get('status') in LOSSES and e.get('reason') != 'none']
    held = [e for e in strategic if e.get('status') in ('kept', 'relocated')]
    return {'strategic': len(strategic), 'held': len(held), 'failures': len(failures), 'justified': len(justified),
            'rate': round(len(held) / len(strategic), 2) if strategic else None,
            'failed_by_kind': {kind: n for kind in KINDS if (n := sum(1 for e in failures if e.get('kind') == kind))},
            'confidentiality_conflicts': list(ruling.get('confidentiality_conflicts') or []),
            'additions': list(ruling.get('additions') or [])}


def summary(case, rulings, coherence=None):
    """The whole exam in numbers: by matter, by kind of element, and the coherence criteria."""
    rows, by_kind = [], {kind: {'strategic': 0, 'failures': 0} for kind in KINDS}
    for index, matter in enumerate(case.get('matters') or []):
        ruling = rulings.get(f'M{index + 1:02d}')
        if not ruling:
            continue
        row = {'label': matter.get('label'), 'section': matter.get('section'), **matter_summary(ruling)}
        if matter.get('original_narrative') is not None:
            row['narrative_words'] = [words(matter.get('original_narrative')), words(matter.get('delivered_narrative'))]
        rows.append(row)
        for element in ruling.get('elements') or []:
            if element.get('weight') != 'strategic' or element.get('kind') not in by_kind:
                continue
            by_kind[element['kind']]['strategic'] += 1
            by_kind[element['kind']]['failures'] += element.get('status') in LOSSES and element.get('reason') == 'none'
    strategic, held = sum(r['strategic'] for r in rows), sum(r['held'] for r in rows)
    report = {'matters': rows, 'by_kind': by_kind, 'strategic': strategic, 'held': held,
              'failures': sum(r['failures'] for r in rows), 'justified': sum(r['justified'] for r in rows),
              'rate': round(held / strategic, 2) if strategic else None,
              'confidentiality_conflicts': [c for r in rows for c in r['confidentiality_conflicts']]}
    if coherence is not None:
        # The editorial owner's own verdicts on this case, when the private case carries them:
        # the examiner is measured against her before a version is measured against the examiner.
        owner = case.get('owner_verdicts') or {}
        report['owner'] = {'stated': len(owner), 'agreed': sum(1 for k, v in owner.items() if (coherence.get(k) or {}).get('status') == v),
                           'disagreed': sorted(k for k, v in owner.items() if (coherence.get(k) or {}).get('status') != v)}
        failed = sorted(k for k, v in coherence.items() if v.get('status') == 'failed')
        report['coherence'] = {'failed': len(failed), 'failed_ids': failed,
                               'met': sum(1 for v in coherence.values() if v.get('status') == 'met'),
                               'not_applicable': sum(1 for v in coherence.values() if v.get('status') == 'not_applicable'),
                               'by_block': {name: [k for k in block if k in failed] for name, block in BLOCKS.items()}}
    return report


def _call(schema, instruction, payload, usage):
    from core.review_graph import invoke_role
    part, trace = invoke_role({'package': {}, 'trace': [], 'rag_disabled': True}, 'editor', schema, instruction, payload)
    spent = (trace[-1] if isinstance(trace, list) and trace else {}).get('usage') or {}
    for key in usage:
        usage[key] += spent.get(key) or 0
    return part


def run_matters(case, usage):
    matters, rulings = case.get('matters') or [], {}
    for start in range(0, len(matters), BATCH):
        batch = {f'M{start + i + 1:02d}': {'label': m.get('label'), 'section': m.get('section'),
                                           'ORIGINAL': m.get('original'), 'DELIVERED': m.get('delivered')}
                 for i, m in enumerate(matters[start:start + BATCH])}
        rulings.update(_call(matter_schema(list(batch)), MATTER_INSTRUCTION, {'kinds': KINDS, 'matters': batch}, usage))
    return rulings


def run_coherence(case, conflicts, usage):
    payload = {'criteria': BLOCKS, 'objectives': case.get('objectives', ''), 'c2_original': case.get('c2_original', ''),
               'c2_delivered': case.get('c2_delivered', ''), 'audit': case.get('audit', ''),
               'submission': case.get('submission', ''), 'confidentiality_conflicts': conflicts}
    return _call(coherence_schema(), COHERENCE_INSTRUCTION, payload, usage)


def main(argv):
    if len(argv) < 2 or argv[1] == 'dry':
        print(len(KINDS), 'kinds of element;', len(CRITERIA), 'coherence criteria in', len(BLOCKS), 'blocks; instructions',
              len(MATTER_INSTRUCTION), '+', len(COHERENCE_INSTRUCTION), 'chars; matters per call', BATCH)
        return
    case = json.load(open(argv[2], encoding='utf-8'))
    only = argv[argv.index('--only') + 1] if '--only' in argv else ''
    usage = {'input_tokens': 0, 'output_tokens': 0}
    reuse = json.load(open(argv[argv.index('--matters-from') + 1], encoding='utf-8'))['matters'] if '--matters-from' in argv else None
    rulings = reuse if reuse is not None else run_matters(case, usage) if only != 'coherence' else {}
    conflicts = [{'matter': case['matters'][int(key[1:]) - 1].get('label'), 'conflict': c}
                 for key, r in rulings.items() for c in r.get('confidentiality_conflicts') or []]
    coherence = run_coherence(case, conflicts, usage) if only != 'matters' else None
    report = summary(case, rulings, coherence)
    print('STRATEGIC ELEMENTS', report['strategic'], '| held', report['held'], '| lost without reason', report['failures'],
          '| removed with a reason', report['justified'], '| rate', report['rate'])
    for row in report['matters']:
        print(' ', str(row['label'])[:40].ljust(40), row['section'], 'held', f"{row['held']}/{row['strategic']}", 'failures', row['failures'],
              row['failed_by_kind'], 'words', row.get('narrative_words'))
    print('BY KIND', {k: f"{v['failures']}/{v['strategic']}" for k, v in report['by_kind'].items()})
    for conflict in report['confidentiality_conflicts']:
        print('  CONFIDENTIALITY', conflict[:220])
    if coherence is not None:
        print('COHERENCE failed', report['coherence']['failed'], '| met', report['coherence']['met'], '| not applicable', report['coherence']['not_applicable'])
        for key in report['coherence']['failed_ids']:
            print('  ', key, CRITERIA[key][:70], '=>', coherence[key]['evidence'][:260])
        if report['owner']['stated']:
            print('OWNER verdicts stated', report['owner']['stated'], '| examiner agrees', report['owner']['agreed'], '| disagrees on', report['owner']['disagreed'])
    if '--out' in argv:
        json.dump({'summary': report, 'matters': rulings, 'coherence': coherence, 'usage': usage},
                  open(argv[argv.index('--out') + 1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main(sys.argv)
