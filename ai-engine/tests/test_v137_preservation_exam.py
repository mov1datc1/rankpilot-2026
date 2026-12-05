"""The preservation exam counts informative elements, never words (v1.0.137).

Synthetic data only: invented firm, lawyers and clients.
"""
import function_tests
from evals import preservation_exam as exam


def element(kind, status, reason='none', weight='strategic'):
    return {'kind': kind, 'original': 'x', 'weight': weight, 'status': status, 'reason': reason, 'note': ''}


CASE = {'matters': [
    {'label': 'Omega Retail', 'section': 'D', 'original_narrative': 'one two three four', 'delivered_narrative': 'one two'},
    {'label': 'Delta Bank', 'section': 'E'}]}
RULINGS = {
    'M01': {'elements': [element('client', 'lost'), element('context', 'weakened'), element('legal_problem', 'kept'),
                         element('commercial', 'lost', 'confidentiality'), element('other', 'relocated'),
                         element('significance', 'lost', weight='accessory')],
            'confidentiality_conflicts': ['Value marked confidential printed in D3'], 'additions': []},
    'M02': {'elements': [element('outcome', 'altered'), element('role', 'kept')], 'confidentiality_conflicts': [], 'additions': ['a date']},
}


def test_a_failure_is_a_strategic_element_removed_without_a_reason():
    row = exam.matter_summary(RULINGS['M01'])
    assert row['strategic'] == 5 and row['held'] == 2
    assert row['failures'] == 2 and row['failed_by_kind'] == {'client': 1, 'context': 1}
    assert row['justified'] == 1 and row['rate'] == 0.4


def test_an_accessory_element_never_counts():
    only_accessory = {'elements': [element('significance', 'lost', weight='accessory')]}
    row = exam.matter_summary(only_accessory)
    assert row['strategic'] == 0 and row['failures'] == 0 and row['rate'] is None


def test_the_summary_adds_matters_kinds_and_coherence():
    coherence = {key: {'status': 'met', 'evidence': ''} for key in exam.CRITERIA}
    coherence['K01'] = {'status': 'failed', 'evidence': 'q'}
    coherence['K17'] = {'status': 'not_applicable', 'evidence': ''}
    report = exam.summary(CASE, RULINGS, coherence)
    assert report['strategic'] == 7 and report['held'] == 3 and report['failures'] == 3 and report['justified'] == 1
    assert report['by_kind']['client'] == {'strategic': 1, 'failures': 1}
    assert report['by_kind']['outcome'] == {'strategic': 1, 'failures': 1}
    assert report['matters'][0]['narrative_words'] == [4, 2] and 'narrative_words' not in report['matters'][1]
    assert report['confidentiality_conflicts'] == ['Value marked confidential printed in D3']
    assert report['coherence']['failed_ids'] == ['K01'] and report['coherence']['not_applicable'] == 1
    assert report['coherence']['by_block']['1 C2 and the Audit'] == ['K01']
    assert report['owner'] == {'stated': 0, 'agreed': 0, 'disagreed': []}


def test_the_examiner_is_measured_against_the_owner_verdicts_of_the_case():
    coherence = {key: {'status': 'met', 'evidence': ''} for key in exam.CRITERIA}
    coherence['K01'] = {'status': 'failed', 'evidence': 'q'}
    case = {**CASE, 'owner_verdicts': {'K01': 'failed', 'K09': 'failed', 'K05': 'met'}}
    assert exam.summary(case, RULINGS, coherence)['owner'] == {'stated': 3, 'agreed': 2, 'disagreed': ['K09']}


def test_one_ruling_is_required_for_every_matter_and_every_criterion():
    assert set(exam.matter_schema(['M01', 'M02']).model_fields) == {'M01', 'M02'}
    assert set(exam.coherence_schema().model_fields) == set(exam.CRITERIA)
    assert len(exam.CRITERIA) == 17 and all(text.strip() for text in exam.CRITERIA.values())


def test_the_exam_states_that_conciseness_is_not_a_reason():
    assert 'Conciseness is not a reason' in exam.MATTER_INSTRUCTION
    assert set(exam.Element.model_fields['reason'].annotation.__args__) == {'none', 'confidentiality', 'contradiction', 'promotional'}


load_tests = function_tests.loader(globals())
