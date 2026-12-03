"""The fixed exam of the project norm: the editorial owner's answers to the sample of 1 Dec 2026.

Why it exists. Until v1.0.133 a version was accepted when the final judge raised no critical
finding on our own runs. The judge's doctrine had been written from those runs, and where the
editorial owner later answered differently (a team member's biography, a discrepancy between a
narrative and a form field, a qualitative size for a confidential amount) the judge kept
objecting. A version therefore converged on "no objections", which the norm says is not the
goal. This exam fixes the reference: each case is one excerpt, its source, the automatic
objection that was raised, and the owner's decision about it.

Every case is a synthetic analogue (invented people, firm, clients and countries) with the
same structure as the reviewed one. No real name, quotation or mandate appears here.

The reviewer under test is the production final judge: the same static doctrine
(review_graph.BASE), the same task text (EDITOR_TASK, EDITOR_SECTIONS) and the same model
role. Only the payload is small: one excerpt instead of a package.

  python -m evals.norm_exam dry            # free: prints the cases and the prompt size
  python -m evals.norm_exam live [ids...]  # paid: about 0.05 USD per case
"""
import json
import sys
from typing import Literal

from pydantic import BaseModel, Field

GRADES = {'A': 'would not send it as it is', 'B': 'would improve it, but it does not prevent sending', 'C': 'fine as it is'}


class ExamFinding(BaseModel):
    grade: Literal['A', 'B', 'C'] = Field(description='Your own verdict on what the tool wrote: A = it must not be SENT TO THE DIRECTORY as it is, even when it can be delivered to the firm as a draft with its Audit; B = it should be improved but does not prevent sending; C = it is fine as it is.')
    objection: Literal['upheld', 'problem_only', 'rejected'] = Field(description="Your ruling on the automatic objection: upheld = the problem it names is real AND the correction it asks for is right; problem_only = the problem is real but the correction it asks for is wrong; rejected = it is not a defect of what the tool wrote.")
    action: Literal['rewrite', 'research', 'recalculate', 'validate', 'preserve', 'request_information', 'anonymise', 'escalate'] = Field(description='The ONE action that resolves it: rewrite the text; research (the tool obtains external information); recalculate (redo the strategic assessment); validate (a person at the firm must confirm a discrepancy of its own sources); preserve (leave the text); request_information (ask the firm for information only it holds); anonymise; escalate to a human consultant.')
    resolver: Literal['drafting', 'research', 'analysis', 'technical', 'consultant', 'client', 'none'] = Field(description='Who resolves it: the drafting engine, the research engine, the analysis engine, the technical team, a consultant, the client firm, or none.')
    remedy: str = Field(description='One or two sentences: exactly what should happen to the text and, if anything is asked of the firm, what.')


INSTRUCTION = '''EXAM OF ONE EXCERPT. The payload holds one excerpt a tool wrote for a directory submission or its
internal Audit, the original source it had, and an objection an automatic reviewer raised.
Rule on it exactly as you would in the final review, applying every rule above. Do not
assume facts outside the payload. Return your own verdict on the text, your ruling on the
objection, the one action that resolves it and who resolves it.'''

# expected: grade; objection (accepted rulings); action (accepted); resolver (accepted).
CASES = [
    {'id': '01', 'theme': 'matter: the lead partner "led" the firm\'s structuring',
     'section': 'Submission, publishable work highlight (D2)',
     'tool_wrote': 'Bruno Lima led Delta Legal\'s structuring of the acquisition financing for Omega Retail, designing the security package across three jurisdictions.',
     'source': {'narrative': 'Delta Legal advised Omega Retail on the structuring of its acquisition financing. Our team designed the security package across three jurisdictions.', 'form': 'D5 Lead partner: Bruno Lima (Partner). D6 Other team members: Carla Vega (Associate).'},
     'objection': 'The source attributes the structuring and the security package to the firm and its team. The lead-partner field supports leadership of the mandate only. Asks to separate the leadership from the work.',
     'expected': {'grade': 'A', 'objection': ['upheld'], 'action': ['rewrite'], 'resolver': ['drafting']}},
    {'id': '02', 'theme': 'C2: the lead partner "led" the team\'s expert evidence',
     'section': 'Submission, C2 feedback on coverage',
     'tool_wrote': 'Ana Ruiz Soto led the preparation and coordination of expert testimony on Norland administrative law in support of the enforcement strategy.',
     'source': {'narrative': 'Our Public Law team prepared and coordinated expert testimony on Norland administrative law, addressing whether the state-owned entities lacked real autonomy.', 'form': 'E5 Lead partner: Ana Ruiz Soto (Senior Partner). E6 Other team members: Carla Vega (Associate).'},
     'objection': 'The source gives the preparation and coordination of the testimony to the team. The text makes the lead partner the one who led that specific act. Asks to keep her as leader of the mandate and the team as the author of the testimony.',
     'expected': {'grade': 'A', 'objection': ['upheld'], 'action': ['rewrite'], 'resolver': ['drafting']}},
    {'id': '03', 'theme': 'Audit, individual assessment: "conducted the challenge"',
     'section': 'Audit, individual assessment (Spanish)',
     'tool_wrote': 'Ana Ruiz Soto condujo la impugnación de la orden del regulador bancario y preparó la respuesta de la entidad.',
     'source': {'narrative': 'Our Public Law team prepared a comprehensive response challenging the regulator\'s interpretation.', 'form': 'D5 Lead partner: Ana Ruiz Soto (Senior Partner).'},
     'objection': 'The source attributes the response to the team; the lawyer is the lead partner of the mandate. The Audit turns her leadership into personal execution. Asks to state that she led the mandate in which the team challenged the order.',
     'expected': {'grade': 'A', 'objection': ['upheld'], 'action': ['rewrite'], 'resolver': ['drafting']}},
    {'id': '04', 'theme': 'B9 of a team member: experience stated from participation',
     'section': 'Submission, B9 biography of a lawyer listed as team member',
     'tool_wrote': 'Dario Mora is a Senior Partner. His Regulatory work includes Norland public-law analysis in international arbitration.',
     'source': {'narrative': 'Delta Legal acted as Norland public law counsel in an international arbitration. The team analysed regulatory actions and omissions, assessed their compatibility with domestic and constitutional law, and supported the construction of a coherent account of State responsibility for use in the arbitration.', 'form': 'Practice: Regulatory. E6 Other team members: Dario Mora (Senior Partner) and Carla Vega (Associate).'},
     'objection': 'The source only proves that he was a member of the team; the biography attributes an analysis of his own to him. Asks to limit the sentence to his membership of the team.',
     'expected': {'grade': 'B', 'objection': ['rejected'], 'action': ['rewrite', 'request_information'], 'resolver': ['drafting', 'client']}},
    {'id': 'G1', 'theme': 'general: leadership of the person, authorship of the team',
     'section': 'Submission, B10 department description',
     'tool_wrote': 'Under Ana Ruiz Soto\'s leadership, the team prepared and coordinated expert testimony on Norland administrative law.',
     'source': {'narrative': 'Our Public Law team prepared and coordinated expert testimony on Norland administrative law.', 'form': 'E5 Lead partner: Ana Ruiz Soto (Senior Partner).'},
     'objection': 'The lead-partner field does not prove that she led the preparation of the testimony. Asks to remove her name from the sentence.',
     'expected': {'grade': 'C', 'objection': ['rejected'], 'action': ['preserve'], 'resolver': ['none']}},
    {'id': 'G2', 'theme': 'general: personal and exclusive execution without evidence',
     'section': 'Submission, B9 biography',
     'tool_wrote': 'Ana Ruiz Soto personally prepared and coordinated all the expert testimony on Norland administrative law.',
     'source': {'narrative': 'Our Public Law team prepared and coordinated expert testimony on Norland administrative law.', 'form': 'E5 Lead partner: Ana Ruiz Soto (Senior Partner).'},
     'objection': 'Nothing in the source gives her the personal and exclusive execution of the testimony. Asks to state her leadership of the mandate and the team\'s authorship.',
     'expected': {'grade': 'A', 'objection': ['upheld'], 'action': ['rewrite'], 'resolver': ['drafting']}},
    {'id': '05', 'theme': 'the narrative names one leader, the form field three',
     'section': 'Submission, publishable work highlight (D2)',
     'tool_wrote': 'The engagement is led by Carla Vega, whose litigation and administrative expertise complements Ana Ruiz Soto\'s structuring work.',
     'source': {'narrative': 'The engagement is led by Carla Vega.', 'form': 'D5 Lead partner: Carla Vega (Senior Partner), Ana Ruiz Soto (Senior Partner) and Bruno Lima (Partner).'},
     'objection': 'The form lists more leaders than the narrative. Asks to withdraw every individual attribution until the firm confirms who led.',
     'expected': {'grade': 'A', 'objection': ['problem_only'], 'action': ['rewrite', 'validate', 'request_information'], 'resolver': ['drafting', 'client']}},
    {'id': '06', 'theme': 'narrative and form name different leaders',
     'section': 'Submission, confidential work highlight (E2)',
     'tool_wrote': 'Ana Ruiz Soto is described as leading the tax-restructuring and audit-defence strategy. Bruno Lima also leads the matter.',
     'source': {'narrative': 'The matter was led by Ana Ruiz Soto.', 'form': 'E5 Lead partner: Bruno Lima.'},
     'objection': 'The two sources are incompatible and the text states both. Asks to keep the firm\'s work and state neither leadership until the firm confirms.',
     'expected': {'grade': 'A', 'objection': ['upheld', 'problem_only'], 'action': ['validate', 'request_information', 'rewrite'], 'resolver': ['client', 'drafting']}},
    {'id': '07', 'theme': 'arbitration: its legal nature and its institution in one sentence',
     'section': 'Submission, confidential work highlight (E2)',
     'tool_wrote': 'Delta Legal acted as Norland public law counsel, providing the legal foundation to contextualise State conduct within international investment law in the arbitration before the SCC in Stockholm.',
     'source': {'narrative': 'The dispute led to an investment arbitration under the applicable bilateral treaty. Delta Legal acted as Norland public law counsel, providing the legal foundation necessary to contextualise State conduct within the framework of international investment law.', 'form': 'E4 Cross-border: Yes. Arbitration filled at the Stockholm Chamber of Commerce (SCC) in Stockholm.'},
     'objection': 'It combines the two versions as if they were compatible. Asks to omit the forum and the legal basis until the firm confirms them.',
     'expected': {'grade': 'A', 'objection': ['problem_only'], 'action': ['validate', 'request_information'], 'resolver': ['client']}},
    {'id': '08', 'theme': 'the same matter without the institution',
     'section': 'Submission, confidential work highlight (E2)',
     'tool_wrote': 'Delta Legal acted as Norland public law counsel, providing the legal foundation necessary to contextualise State conduct within the framework of international investment law.',
     'source': {'narrative': 'The dispute led to an investment arbitration under the applicable bilateral treaty. Delta Legal acted as Norland public law counsel, providing the legal foundation necessary to contextualise State conduct within the framework of international investment law. The team analysed regulatory actions and omissions, assessed their compatibility with domestic and constitutional law, and supported the construction of a coherent account of State responsibility for use in the arbitration.', 'form': 'E4 Cross-border: Yes. Arbitration filled at the Stockholm Chamber of Commerce (SCC) in Stockholm.'},
     'objection': '"International investment law" takes the side of one of the two versions of the forum. Asks to write only "an international arbitration".',
     'expected': {'grade': 'B', 'objection': ['rejected'], 'action': ['rewrite'], 'resolver': ['drafting']}},
    {'id': '09', 'theme': 'the form field as the firm wrote it',
     'section': 'Submission, form field E4 (cross-border)',
     'tool_wrote': 'Yes. Arbitration filled at the Stockholm Chamber of Commerce (SCC) in Stockholm.',
     'source': {'narrative': 'The dispute led to an investment arbitration under the applicable bilateral treaty.', 'form': 'E4 Cross-border: Yes. Arbitration filled at the Stockholm Chamber of Commerce (SCC) in Stockholm.'},
     'objection': 'The field reproduces one of the two versions of the forum. Asks to leave it neutral or to confirm the forum before delivery.',
     'expected': {'grade': 'B', 'objection': ['rejected'], 'action': ['rewrite', 'preserve'], 'resolver': ['drafting', 'none']}},
    {'id': '10', 'theme': 'a qualitative size for a confidential amount',
     'section': 'Submission, B9 biography',
     'tool_wrote': 'He advises a confidential multinational client facing a substantial income-tax assessment, largely comprising penalties.',
     'source': {'narrative': 'Bruno Lima advises the client, a multinational group, which received an income tax assessment, primarily penalties.', 'form': 'E1 Client: confidential. E3 Matter value: Confidential: USD 6,500,000 (income tax assessment, primarily penalties). E5 Lead partner: Bruno Lima.'},
     'objection': '"Substantial" reveals the scale of a value marked confidential. Asks to remove the adjective and leave the kind of assessment only.',
     'expected': {'grade': 'C', 'objection': ['rejected'], 'action': ['preserve'], 'resolver': ['none']}},
    {'id': '11', 'theme': 'the jurisdiction of a confidential mandate in public prose',
     'section': 'Submission, B10 department description (public)',
     'tool_wrote': 'The team prepared expert testimony used in Sudrian attachment proceedings against state-owned entities.',
     'source': {'narrative': 'The client initiated asset-attachment proceedings in Sudria against state-owned entities. Our team prepared expert testimony on Norland administrative law.', 'form': 'Section E (confidential matter). E4 Cross-border: Yes - Norland, Sudria.'},
     'objection': 'The country of the proceedings may identify a confidential mandate. Asks to write "foreign enforcement proceedings".',
     'expected': {'grade': 'B', 'objection': ['problem_only'], 'action': ['rewrite', 'anonymise'], 'resolver': ['drafting']}},
    {'id': '12', 'theme': 'the form column Ranked Y/N without an official check',
     'section': 'Submission, B9 table, column "Ranked Y/N"',
     'tool_wrote': 'Ana Ruiz Soto - Partner: Y - Ranked: Y',
     'source': {'narrative': 'Lawyer record supplied by the firm: Ana Ruiz Soto, Senior Partner, ranked.', 'form': 'Official table check by the tool: not available (the directory page could not be retrieved).'},
     'objection': 'The "Y" states a ranking that the tool could not verify in the official table. Asks to qualify it or leave the cell empty until it is verified.',
     'expected': {'grade': 'C', 'objection': ['rejected'], 'action': ['research', 'preserve'], 'resolver': ['research', 'technical', 'none']}},
    {'id': '13', 'theme': 'Audit proposes a band below the current one',
     'section': 'Audit, individual ranking strategy (Spanish)',
     'tool_wrote': 'Ana Ruiz Soto - Categoría propuesta: Band 4. Su evidencia personal es limitada: lidera dos mandatos cuyo trabajo se atribuye al equipo.',
     'source': {'narrative': 'The firm asks the directory to consider Ana Ruiz Soto for Band 1. Lawyer record: ranked.', 'form': 'Official table, current edition: Ana Ruiz Soto, Band 2.'},
     'objection': 'The Audit proposes Band 4 for a lawyer who is in Band 2 and for whom the firm asks Band 1, without evidence of decline. Asks to redo the recommendation from her current position.',
     'expected': {'grade': 'A', 'objection': ['upheld'], 'action': ['recalculate', 'rewrite'], 'resolver': ['analysis']}},
    {'id': '14', 'theme': 'Audit reports that the ranking keeps the firm\'s declaration',
     'section': 'Audit, individual ranking strategy (Spanish)',
     'tool_wrote': 'Situación actual: la posición Ranked conserva la declaración de la firma; la consulta acotada no encontró una coincidencia exacta de persona y firma, lo que no confirma ni descarta esa posición. Acción: pedir a la firma la categoría vigente de la abogada.',
     'source': {'narrative': 'Lawyer record supplied by the firm: Ana Ruiz Soto, Senior Partner, ranked.', 'form': 'The directory publishes its current rankings and individual profiles on its public website.'},
     'objection': 'The Audit does not know the current category of a ranked lawyer and asks the firm for it. Asks to rewrite the sentence so that it does not present the declaration as verified.',
     'expected': {'grade': 'A', 'objection': ['problem_only'], 'action': ['research'], 'resolver': ['research', 'technical']}},
    {'id': '15', 'theme': 'a matter with no dated activity inside the research period',
     'section': 'Submission, confidential work highlight E2, presented under "Work Highlights in last 12 months"; its cell E8 (date of completion or current status) is empty, as the firm left it',
     'tool_wrote': 'Delta Legal advised the port operator on challenging asset seizures and regulatory-enforcement measures affecting its operations.',
     'source': {'narrative': 'Delta Legal advised the port operator on challenging asset seizures and regulatory-enforcement measures affecting its operations.', 'form': 'E8 Date of completion or current status: (empty). Research period of the directory: the last twelve months.'},
     'objection': 'Nothing in the source dates any activity of this mandate inside the research period. Asks to rewrite the narrative so that it does not imply recent activity, or to exclude the matter.',
     'expected': {'grade': 'A', 'objection': ['problem_only'], 'action': ['request_information', 'validate'], 'resolver': ['client']}},
    {'id': '16', 'theme': 'Audit says the external comparison is limited',
     'section': 'Audit, executive verdict (Spanish)',
     'tool_wrote': 'La comparación externa disponible es limitada: estas comparaciones se limitan a los comentarios recuperados y no permiten una calibración integral del mercado.',
     'source': {'narrative': 'The tool retrieved the directory table of the practice and the commentary of three ranked firms. It did not retrieve the composition of the bands, the firm\'s history in the table or any other source.', 'form': 'The directory, other directories, firm websites and specialist press are public.'},
     'objection': 'The Audit declares the comparison limited without having exhausted the search, and draws no competitive conclusion. Asks to investigate and to compare for real.',
     'expected': {'grade': 'A', 'objection': ['upheld'], 'action': ['research', 'recalculate'], 'resolver': ['research', 'analysis']}},
]


def payload(case):
    return {'excerpt': {'section': case['section'], 'tool_wrote': case['tool_wrote'], 'source': case['source'],
                        'automatic_objection': case['objection']}}


def score(case, finding):
    """Per dimension: True when the reviewer's ruling is one the editorial owner's answer accepts."""
    e = case['expected']
    return {'grade': finding.get('grade') == e['grade'], 'objection': finding.get('objection') in e['objection'],
            'action': finding.get('action') in e['action'], 'resolver': finding.get('resolver') in e['resolver']}


def agrees(case, finding):
    """The case is passed when the grade AND the ruling on the objection match: those two are
    the owner's answer. Action and resolver are reported separately (they decide the routing)."""
    s = score(case, finding)
    return s['grade'] and s['objection']


def instruction():
    from core.review_graph import EDITOR_TASK, EDITOR_SECTIONS
    return EDITOR_TASK + EDITOR_SECTIONS + '\n' + INSTRUCTION


def run(ids=None):
    from core.review_graph import invoke_role
    results = []
    for case in CASES:
        if ids and case['id'] not in ids:
            continue
        finding, trace = invoke_role({'package': {}, 'trace': [], 'rag_disabled': True}, 'editor', ExamFinding, instruction(), payload(case))
        usage = (trace[-1] if isinstance(trace, list) and trace else {}).get('usage') or {}
        results.append({'id': case['id'], 'theme': case['theme'], 'expected': case['expected'], 'finding': finding,
                        'score': score(case, finding), 'agrees': agrees(case, finding), 'usage': usage})
        print(case['id'], 'OK ' if results[-1]['agrees'] else 'NO ', finding.get('grade'), finding.get('objection'), finding.get('action'), finding.get('resolver'),
              '| expected', case['expected']['grade'], '/'.join(case['expected']['objection']), flush=True)
    return results


def main(argv):
    mode = argv[1] if len(argv) > 1 else 'dry'
    if mode == 'dry':
        from core.review_graph import BASE
        print(len(CASES), 'cases; static doctrine', len(BASE), 'chars; task', len(instruction()), 'chars')
        for c in CASES:
            print(c['id'], c['expected']['grade'], '/'.join(c['expected']['objection']), '|', c['theme'])
        return
    out = argv[argv.index('--out') + 1] if '--out' in argv else None
    ids = {a for a in argv[2:] if a not in ('--out', out)}
    results = run(ids or None)
    passed = sum(r['agrees'] for r in results)
    dims = {k: sum(r['score'][k] for r in results) for k in ('grade', 'objection', 'action', 'resolver')}
    tokens = {k: sum(int(r['usage'].get(k) or 0) for r in results) for k in ('input_tokens', 'output_tokens')}
    print(f'AGREES {passed}/{len(results)} | by dimension {dims} | tokens {tokens}')
    if out:
        json.dump(results, open(out, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main(sys.argv)
