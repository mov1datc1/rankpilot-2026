"""C2 is written after the Audit, from its conclusions (v1.0.137).

Synthetic data only: invented firm, lawyers and clients.
"""
import function_tests
import copy
import time
from unittest import mock

from core import finale, review_graph
from test_v131_finale import DEVELOPMENT, PACKAGE, fake

STRATEGY = {'hero_matter_id': 'm3', 'matters': [{'matter_id': m, 'disposition': 'core'} for m in ('m1', 'm2', 'm3', 'm4')]}
AUDIT = {'version': 'audit-construction-v1',
         'slots': {'portfolio': {'P01': {'matter_id': 'm1', 'client': 'Delta Bank'}, 'P02': {'matter_id': 'm2', 'client': 'Carla Vega Foods'},
                                 'P03': {'matter_id': 'm3', 'client': 'Omega Retail'}, 'P04': {'matter_id': 'm4', 'client': 'Sigma Ports'}},
                   'contrasts': {'K01': {'name': 'Alpha Abogados'}}},
         'content': {'executive_assessment': 'Objetivo recomendado: Band 1. La fortaleza principal es la controversia tributaria.',
                     'competitive_position': {'standing': 'La firma figura en Band 2 con dos abogados reconocidos.',
                                              'conclusion': 'La diferenciación es unir controversia y estructuración.',
                                              'contrasts': {'K01': 'Alpha Abogados destaca en operaciones; esta cartera muestra controversia.'}},
                     'portfolio': {'P01': {'assessment': 'Auditoría cerrada para Delta Bank.', 'evidence': 'under_documented', 'to_document': 'El mecanismo.'},
                                   'P02': {'assessment': 'Reorganización del grupo.', 'evidence': 'solid', 'to_document': ''},
                                   'P03': {'assessment': 'Devolución obtenida: prueba el caso.', 'evidence': 'solid', 'to_document': ''},
                                   'P04': {'assessment': 'Apelación ganada.', 'evidence': 'weak', 'to_document': ''}},
                     'gaps': [{'gap': 'Falta actividad fechada en el periodo.', 'basis': 'fact', 'actions': []}]}}
LETTER = {'executive_assessment': 'x', 'portfolio': 'x', 'leadership': 'x', 'evidence_gaps': 'x', 'next_steps': 'x'}


def state(**extra):
    package = copy.deepcopy(PACKAGE)
    package.update(current_band='Band 2', objectives={'primary': 'Move up one band/tier'}, c2_source='We consider the coverage broadly accurate.')
    return {'package': package, 'strategy': copy.deepcopy(STRATEGY), 'development': copy.deepcopy(DEVELOPMENT),
            'trace': [], **extra}


def test_the_diagnosis_is_read_from_the_audit_s_own_content():
    found = finale.diagnosis(state(audit_build=AUDIT, letter=LETTER))
    assert found['verdict'].startswith('Objetivo recomendado: Band 1')
    assert found['competitive_conclusion'] == 'La diferenciación es unir controversia y estructuración.'
    assert found['contrasts'] == [{'competitor': 'Alpha Abogados', 'contrast': 'Alpha Abogados destaca en operaciones; esta cartera muestra controversia.'}]
    assert found['weaknesses_found'] == ['Falta actividad fechada en el periodo.']
    assert [(m['matter_id'], m['hero'], m['audit_evidence']) for m in found['mandates']] == [
        ('m1', False, 'under_documented'), ('m2', False, 'solid'), ('m3', True, 'solid'), ('m4', False, 'weak')]
    assert finale.diagnosis(state()) == {}
    disputed = state(audit_build=AUDIT, letter=LETTER)
    disputed['package']['matters'][1]['contested_facts'] = [{'subject': 'status', 'quote_a': 'a', 'quote_b': 'b'}]
    assert finale.diagnosis(disputed)['mandates'][1]['record_disagrees_on'] == ['status']


def test_c2_receives_the_conclusions_and_the_mandates_strongest_first():
    current = state(audit_build=AUDIT, letter=LETTER)
    log = []
    development, report = finale.build_c2(current, fake(log))
    payload = next(p for n, p in log if n == 'FinaleC2')
    assert [e['matter_id'] for e in payload['evidence']] == ['m3', 'm2', 'm1', 'm4']  # hero, solid, under documented, weak
    assert payload['evidence'][0]['hero'] is True and payload['evidence'][0]['audit_assessment'].startswith('Devolución obtenida')
    assert set(payload['audit']) == {'verdict', 'position_in_the_table', 'competitive_conclusion', 'contrasts', 'weaknesses_found'}
    assert payload['objectives'] == {'primary': 'Move up one band/tier'} and payload['current_band'] == 'Band 2'
    assert 'previous_draft' not in payload
    # A confidential client named by the internal Audit never reaches the public section's writer.
    assert 'Delta Bank' not in str(payload) and 'a confidential client' in str(payload['evidence'])
    assert development['c2'] == 'The coverage does not reflect our controversy work.'
    assert development['c2_basis'] == finale.basis(finale.diagnosis(current))
    assert report['c2_from_audit']['rated_mandates'] == 4 and report['calls'] == ['C2']


def test_c2_is_written_once_per_diagnosis_and_follows_a_changed_audit():
    current = state(audit_build=AUDIT)
    current['development']['finale_version'] = finale.VERSION
    assert not finale.c2_due(current)                       # no Audit yet
    current['letter'] = LETTER
    assert finale.c2_due(current)
    current['development'], _ = finale.build_c2(current, fake([]))
    assert not finale.c2_due(current)                       # same conclusions: not written again
    changed = copy.deepcopy(AUDIT)
    changed['content']['portfolio']['P02']['evidence'] = 'under_documented'
    current['audit_build'] = changed
    assert finale.c2_due(current)
    log = []
    development, report = finale.build_c2(current, fake(log))
    payload = next(p for n, p in log if n == 'FinaleC2')
    assert payload['previous_draft'] == 'The coverage does not reflect our controversy work.'
    assert payload['correct_this'] == finale.C2_FOLLOWS
    assert report['calls'] == ['C2 (follows the changed Audit)']
    assert not finale.c2_due({**current, 'development': development})


def test_the_stage_s_own_repair_of_c2_keeps_the_diagnosis():
    current = state(audit_build=AUDIT, letter=LETTER)
    log = []
    development, done = finale.rewrite(current, fake(log), copy.deepcopy(current['development']), {'C2': ['Remove the petition.']}, [])
    payload = next(p for n, p in log if n == 'FinaleC2')
    assert done == ['C2'] and payload['correct_this'] == 'Remove the petition.'
    assert payload['audit']['verdict'].startswith('Objetivo recomendado') and payload['evidence'][0]['matter_id'] == 'm3'
    assert development['c2_basis'] == finale.basis(finale.diagnosis(current))


def graph(writer, invoke, **extra):
    current = state(**extra)
    with mock.patch.object(review_graph, 'writer', writer), mock.patch.object(finale, 'graph_invoke', invoke):
        return review_graph.create_review_graph().invoke({**current, 'operation': 'writer'})


def test_the_audit_leaves_the_seconds_c2_needs():
    seen = {}

    def writer(current):
        seen['audit_deadline'] = current['stage_deadline']
        return {'letter': LETTER, 'audit_build': AUDIT, 'trace': list(current['trace']) + [{'role': 'writer'}], 'errors': [], 'writer_validated': True}

    def invoke(current, role, schema, task, payload):
        if issubclass(schema, finale.FinaleC2):
            seen['c2_deadline'] = current['stage_deadline']
        return fake([])(current, role, schema, task, payload)[0], list(current.get('trace', []))
    deadline = time.monotonic() + 225
    result = graph(writer, invoke, stage_deadline=deadline)
    assert seen['audit_deadline'] == deadline - finale.C2_SECONDS and seen['c2_deadline'] == deadline
    assert result['writer_validated'] and result['development']['c2_basis']['version'] == finale.C2_VERSION


def test_a_failed_c2_call_never_loses_the_paid_audit():
    def writer(current):
        return {'letter': LETTER, 'audit_build': AUDIT, 'trace': list(current['trace']) + [{'role': 'writer', 'usage': {'total_tokens': 5}}],
                'errors': [], 'writer_validated': True}

    def invoke(current, role, schema, task, payload):
        if issubclass(schema, finale.FinaleC2):
            raise TimeoutError('Editorial stage budget exhausted before next call')
        return fake([])(current, role, schema, task, payload)[0], list(current.get('trace', []))
    result = graph(writer, invoke)
    assert result['letter'] == LETTER and result['audit_build'] == AUDIT
    assert result['development']['c2'] == 'old c2' and 'c2_basis' not in result['development']
    assert result['writer_delivery_ready'] and not result['writer_validated']
    assert any('C2 no pudo escribirse' in text for text in result['writer_observations'])
    assert result['finale_report']['c2_from_audit']['status'] == 'not_written'
    assert finale.c2_due(result)  # the next pass through the stage writes it


def test_the_contract_is_the_owner_s_rule():
    task = ' '.join(finale.C2_TASK.split())
    assert 'never says that the firm\'s own band or position is accurate' in task
    assert 'Recognising the guide\'s coverage of the market is one thing; accepting the firm\'s place in it is another.' in task
    assert 'The hero is always part of the argument.' in task
    assert 'never carries a point' in task and 'never name another firm' in task
    assert 'Carry the thesis, not the sentence' in task and 'C2 is not original_c2 reworded' in task
    # The two rules that produced the delivered C2 of the real case are gone.
    assert 'Start from the current coverage as the firm reads it' not in task
    assert 'must not repeat their sentences or their proofs' not in task
    review = ' '.join(finale.FINALE_C2_REVIEW.split())
    assert 'starts from the current coverage' not in review and 'nowhere accepts the firm\'s own band or position as accurate' in review


def test_every_thesis_of_the_firm_s_own_c2_is_carried_or_withheld_with_its_reason():
    package = {'c2_source': 'We consider the coverage of the market broadly accurate. Ana Ruiz Soto has become the reference '
                            'of our clients for their hardest audits. The team has grown a stronger bench.'}
    theses = finale.original_theses(package)
    assert list(theses) == ['T01', 'T02', 'T03'] and theses['T02'].startswith('Ana Ruiz Soto has become the reference')
    model = finale.c2_schema(theses)
    assert issubclass(model, finale.FinaleC2) and model.__name__ == 'FinaleC2'
    assert finale.c2_schema({}) is finale.FinaleC2
    text = 'We consider that the current position understates the practice. Clients turn to Ana Ruiz Soto for their hardest audits.'
    answer = {'reconsideration': 'x', 'c2': text, 'original_execution': {
        'T01': {'passage': '', 'withheld': 'accepts_position', 'contradicted_by': ''},
        'T02': {'passage': 'Clients turn to Ana Ruiz Soto for their hardest audits.', 'withheld': '', 'contradicted_by': ''},
        'T03': {'passage': '', 'withheld': '', 'contradicted_by': ''}}}
    model.model_validate(answer)
    from pydantic import ValidationError
    with function_tests.raises(ValidationError):
        model.model_validate({**answer, 'original_execution': {k: v for k, v in answer['original_execution'].items() if k != 'T03'}})
    with function_tests.raises(ValidationError):
        model.model_validate({**answer, 'original_execution': {**answer['original_execution'], 'T03': {'passage': '', 'withheld': 'brevity', 'contradicted_by': ''}}})
    rows = finale.thesis_receipts(theses, answer, text)
    assert [(r['ref'], r['carried'], r['withheld']) for r in rows] == [('T01', False, 'accepts_position'), ('T02', True, ''), ('T03', False, '')]
    assert finale.thesis_summary(rows) == {'units': 3, 'carried': 1, 'withheld': {'accepts_position': 1}, 'unaccounted': 1}
    # A contradiction names the statement that says the opposite; otherwise it is not a reason.
    bare = {**answer, 'original_execution': {**answer['original_execution'], 'T03': {'passage': '', 'withheld': 'contradicted', 'contradicted_by': ''}}}
    assert finale.thesis_summary(finale.thesis_receipts(theses, bare, text))['unaccounted'] == 1
    named = {**answer, 'original_execution': {**answer['original_execution'], 'T03': {'passage': '', 'withheld': 'contradicted', 'contradicted_by': 'The team lost two partners.'}}}
    assert finale.thesis_summary(finale.thesis_receipts(theses, named, text)) == {'units': 3, 'carried': 1, 'withheld': {'accepts_position': 1, 'contradicted': 1}, 'unaccounted': 0}
    task = ' '.join(finale.C2_TASK.split())
    assert 'is NOT contradicted' in task and 'never treat one as a reason to drop a thesis of the firm' in task


def test_the_c2_writer_is_asked_for_each_thesis_and_the_stage_reports_them():
    current = state(audit_build=AUDIT, letter=LETTER)
    seen = {}

    def invoke(current_state, role, schema, task, payload):
        seen.update(schema=schema, payload=payload)
        text = 'We consider that the current Band 2 position understates our controversy work.'
        return {'reconsideration': 'x', 'c2': text, 'original_execution': {'T01': {'passage': '', 'withheld': 'accepts_position'}}}, []
    development, report = finale.build_c2(current, invoke)
    assert seen['payload']['original_theses'] == {'T01': 'We consider the coverage broadly accurate.'}
    assert 'original_execution' in seen['schema'].model_fields and 'original_theses lists the sentences of original_c2' in ' '.join(finale.C2_TASK.split())
    assert development['c2_original_theses'][0]['withheld'] == 'accepts_position'
    assert report['c2_from_audit']['original_theses'] == {'units': 1, 'carried': 0, 'withheld': {'accepts_position': 1}, 'unaccounted': 0}


load_tests = function_tests.loader(globals())
