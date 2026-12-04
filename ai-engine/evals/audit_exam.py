"""The Audit exam: the editorial owner's seventy reasons to reject an Audit (v1.0.136).

The norm exam (evals/norm_exam.py) measures the reviewer against her sixteen answers. This
one measures a WRITTEN Audit against the inventory she added (blocks 9 to 15): research,
competitive intelligence, strategic assessment, evidence, questions, recommendations and the
Audit as a consulting product. Until now a version was accepted with the judge's eight
criteria, none of which looks at any of that.

It is a measuring instrument, not an approval: a reviewer model reads one Audit with the
research the tool retrieved and the Submission, and rules on each criterion. She states that
not every criterion blocks; the exam counts them, it does not weigh them.

  PYTHONPATH=. python -m evals.audit_exam dry
  PYTHONPATH=. python -m evals.audit_exam live <case.json> [--out result.json]

case.json (private, never committed): {"audit": text, "submission": text, "research": text}.
"""
import json
import sys
from typing import List, Literal
from pydantic import BaseModel, ConfigDict, Field, create_model

BLOCKS = {
    '9 research': {
        'A01': 'It does not know the current ranking of the firm or of the lawyers it assesses, where that ranking decides the analysis.',
        'A02': 'It contains no research on the history of the positioning.',
        'A03': 'It uses information that is out of date or belongs to another practice or jurisdiction as if it were of this one.',
        'A04': 'It confuses information not retrieved, information not verified and information that does not exist.',
        'A05': 'It says the public information is insufficient without reasonable research having been exhausted.',
        'A06': 'It uses no alternative source when the main source was not available.',
        'A07': 'External information that was retrieved is not brought into the analysis.',
        'A08': 'The sources that support its strategic conclusions cannot be traced.',
        'A09': 'It uses promotional sources as if they were independent evidence.',
        'A10': 'It passes to the client research that belongs to the consultancy.',
    },
    '10 competitive intelligence': {
        'A11': 'It does not identify the relevant competitive universe.',
        'A12': 'Its competitors are chosen arbitrarily, without saying why they are the comparison.',
        'A13': 'It does not compare with the firms and lawyers of the same band and of the target categories.',
        'A14': 'Its benchmark reproduces public profiles without drawing conclusions.',
        'A15': 'Its comparisons are superficial: only team size, value or number of matters.',
        'A16': 'It does not identify relative strengths and weaknesses.',
        'A17': 'It does not place the mandates in the dynamics of the market.',
        'A18': 'A comparison treats an absence of public evidence as an absence of professional capability.',
        'A19': 'A categorical competitive conclusion goes beyond the evidence available.',
        'A20': 'It omits a differentiation opportunity that the retrieved information shows.',
    },
    '11 strategic assessment': {
        'A21': 'A positioning recommendation ignores the current ranking.',
        'A22': 'It recommends a descent without objective evidence of competitive decline.',
        'A23': 'It recommends a promotion without sufficient argument.',
        'A24': 'It confuses the current position, the client aspiration, the recommended objective and the long-term potential.',
        'A25': 'It reproduces the aspirations of the firm uncritically.',
        'A26': 'It rejects the aspirations of the firm arbitrarily.',
        'A27': 'It does not identify the gaps that keep the desired positioning out of reach.',
        'A28': 'It does not assess each individual candidacy separately.',
        'A29': 'It confuses the institutional credentials of the practice with the individual credentials of its members.',
        'A30': 'An assessment penalises a lawyer for a research deficiency of the tool.',
        'A31': 'A recommendation is incompatible with the categories that exist in the directory.',
        'A32': 'It has no strategy to consolidate existing recognitions or defend potentially vulnerable positions.',
    },
    '12 evidence': {
        'A33': 'It does not tell a weak credential from an insufficiently documented one.',
        'A34': 'It does not identify the strategic potential of mandates whose original description is poor.',
        'A35': 'It assesses the mandates only by the quality of their original drafting.',
        'A36': 'It omits relevant gaps about the legal work done.',
        'A37': 'It omits gaps about leadership, responsibilities and individual contributions.',
        'A38': 'It does not assess the sophistication, complexity, relevance and impact of the mandates.',
        'A39': 'It does not name the information that would turn an apparently ordinary mandate into a competitive credential.',
        'A40': 'It confuses lack of evidence of a fact with evidence that the fact did not happen.',
    },
    '13 questions to the client': {
        'A41': 'It asks something already answered in the Submission or in the sources supplied.',
        'A42': 'It asks something reasonable public research would answer.',
        'A43': 'It asks generic questions that cannot yield strategically useful information.',
        'A44': 'Its requests for information are too long or disproportionate.',
        'A45': 'It duplicates questions that come from one and the same lack of information.',
        'A46': 'Its questions are not prioritised by strategic impact.',
        'A47': 'A question does not say clearly what information is needed and what for.',
        'A48': 'A request for information is unrelated to the positioning objectives.',
        'A49': 'It does not ask about material elements that only the firm can confirm.',
        'A50': 'It asks the client in order to solve a technical error or an operational limitation of the consultancy.',
    },
    '14 recommendations': {
        'A51': 'A recommendation is generic: it could be made to any firm.',
        'A52': 'A recommendation does not derive from the diagnosis.',
        'A53': 'It has no concrete actions to close the gaps it identifies.',
        'A54': 'Its recommendations do not tell immediate actions from medium or long term ones.',
        'A55': 'Its recommendations are not prioritised by impact, urgency and feasibility.',
        'A56': 'Recommendations contradict each other across sections.',
        'A57': 'It does not say who is responsible for carrying out the actions.',
        'A58': 'Its recommendations add needless work to the client.',
        'A59': 'It has no roadmap to reach the strategic objectives.',
        'A60': 'A recommendation promises or guarantees a result that depends on the independent decision of the directory.',
    },
    '15 consulting product': {
        'A61': 'Its executive assessment only summarises the Submission.',
        'A62': 'It has no clear strategic conclusions.',
        'A63': 'It describes problems without proposing solutions.',
        'A64': 'Defensive language keeps it from reaching useful conclusions.',
        'A65': 'It reproduces technical incidents, internal decisions or processing logs of no strategic relevance to the client.',
        'A66': 'It does not tell accredited facts, inferences, hypotheses and recommendations apart.',
        'A67': 'The executive diagnosis and the detailed assessments contradict each other.',
        'A68': 'The recommended action is out of proportion to the gravity of the problem.',
        'A69': 'It cannot explain why a recommendation matters for the positioning.',
        'A70': 'It is factually correct and adds no intelligence, judgment or strategic value for the client.',
    },
}
CRITERIA = {key: text for block in BLOCKS.values() for key, text in block.items()}

INSTRUCTION = '''You are examining ONE internal Audit of a law-firm directory submission against the
editorial owner's reasons to reject an Audit. The payload gives the Audit, the Submission it
accompanies and the external research the tool retrieved. Rule on EVERY criterion:
- failed: the Audit does what the criterion describes. Quote the passage of the Audit, or name
  the concrete absence (what is missing and where it should be). Judge the document as it is
  written, not what it could have been with other sources.
- met: the Audit does not do it.
- not_applicable: this case gives no occasion for the criterion (for example, no promotion is
  recommended, or the main source was available).
A criterion about research fails only for what reasonable public research would have given
and the Audit lacks or leaves to the firm; a fact the research payload contains and the Audit
does not use fails A07. Do not fail a criterion for a matter of style. Be strict and literal:
this is a count, not an approval.'''


class Ruling(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Literal['met', 'failed', 'not_applicable']
    evidence: str = Field(max_length=260, description='For failed only: the quoted passage or the concrete absence, in at most 35 words. Empty string for met and not_applicable.')


def exam_schema(keys):
    return create_model('AuditExam', __config__=ConfigDict(extra='forbid'), **{key: (Ruling, ...) for key in keys})


# Two calls of thirty-odd rulings each: seventy in one answer reached the output limit.
HALVES = (('9 research', '10 competitive intelligence', '11 strategic assessment'),
          ('12 evidence', '13 questions to the client', '14 recommendations', '15 consulting product'))


def summary(result):
    failed = sorted(k for k, v in result.items() if v.get('status') == 'failed')
    blocks = {name: [k for k in block if k in failed] for name, block in BLOCKS.items()}
    return {'failed': len(failed), 'not_applicable': sum(1 for v in result.values() if v.get('status') == 'not_applicable'),
            'met': sum(1 for v in result.values() if v.get('status') == 'met'), 'failed_ids': failed, 'by_block': blocks}


def run(case):
    from core.review_graph import invoke_role
    result, usage = {}, {'input_tokens': 0, 'output_tokens': 0}
    for half in HALVES:
        blocks = {name: BLOCKS[name] for name in half}
        payload = {'criteria': blocks, 'audit': case['audit'], 'submission': case.get('submission', ''),
                   'research_retrieved_by_the_tool': case.get('research', '')}
        part, trace = invoke_role({'package': {}, 'trace': [], 'rag_disabled': True}, 'editor',
                                  exam_schema([k for b in blocks.values() for k in b]), INSTRUCTION, payload)
        result.update(part)
        spent = (trace[-1] if isinstance(trace, list) and trace else {}).get('usage') or {}
        for key in usage:
            usage[key] += spent.get(key) or 0
    return result, usage


def main(argv):
    if len(argv) < 2 or argv[1] == 'dry':
        print(len(CRITERIA), 'criteria in', len(BLOCKS), 'blocks; instruction', len(INSTRUCTION), 'chars')
        return
    case = json.load(open(argv[2], encoding='utf-8'))
    result, usage = run(case)
    report = summary(result)
    print('FAILED', report['failed'], '| met', report['met'], '| not applicable', report['not_applicable'])
    for name, ids in report['by_block'].items():
        print(' ', name, ':', ', '.join(ids) or '-')
    for key in report['failed_ids']:
        print('  ', key, CRITERIA[key][:70], '=>', result[key]['evidence'][:220])
    if '--out' in argv:
        json.dump({'summary': report, 'rulings': result, 'usage': usage}, open(argv[argv.index('--out') + 1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main(sys.argv)
