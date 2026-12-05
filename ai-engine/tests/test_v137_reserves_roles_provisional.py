"""Three loose ends of «pending the firm» (v1.0.137).

- Two versions of who leads a mandate are a fact the extraction already records; the
  application asks the firm about them itself, with both versions and what would settle them.
- Every reserve matter has the state of its record, as selected and excluded matters do.
- The document says it is provisional wherever its questions are rebuilt, and a correction of
  the Audit keeps the validations the application asked.

Synthetic data only: invented firm, lawyers and clients.
"""
import function_tests
import copy

from core import audit_construction as audit, audit_contract as contract, pending_validations as pending
from core.review_graph import reconcile_next_actions
from test_audit_construction import Provider
from test_v137_pending_the_firm import case

NARRATIVE = 'The engagement was led by Ana Ruiz Soto, Bruno Lima and Carla Vega.'
CELL = 'Ana Ruiz Soto (Partner) and Bruno Lima (Partner)'
ISSUE = {'kind': 'conflicting', 'field': 'leadPartner', 'alternatives': [NARRATIVE, CELL]}


def reserve_case(issues=(ISSUE,), question=None):
    state = case()
    state['package']['matters'][1].update(client='Sigma Ports Holding', extraction_issues=list(issues))  # m2, the reserve
    if question:
        state['strategy']['pending_questions'] = [question]
    return state


def test_two_versions_of_who_leads_are_a_validation_the_application_writes():
    matter = {'client': 'Omega Retail', 'extraction_issues': [ISSUE]}
    assert pending.role_conflicts(matter) == [('el campo de socio líder', [NARRATIVE, CELL])]
    assert pending.contradictory(matter)
    items = [i for i in pending.build({'matters': [{'id': 'm1', **matter}]}) if i['kind'] == 'role_conflict']
    assert len(items) == 1
    message = items[0]['message']
    assert '«' + NARRATIVE + '»' in message and '«' + CELL + '»' in message
    for level in ('liderazgo autónomo', 'coliderazgo', 'responsabilidad técnica sobre una parte definida', 'integrante del equipo'):
        assert level in message
    assert 'la parte del trabajo que dirigió o ejecutó' in message and 'se reconoce como líderes a todos los nombrados' in message


def test_only_a_recorded_conflict_of_roles_counts():
    one = {**ISSUE, 'alternatives': [NARRATIVE]}
    same = {**ISSUE, 'alternatives': [NARRATIVE, '  ' + NARRATIVE + ' ']}
    for issues in ([], [one], [same], [{**ISSUE, 'kind': 'missing'}], [{**ISSUE, 'field': 'value'}]):
        assert pending.role_conflicts({'extraction_issues': issues}) == []
        assert not pending.contradictory({'extraction_issues': issues})
    both = [ISSUE, {**ISSUE, 'field': 'lead_partner'}]  # the same field under its two names: asked once
    assert len(pending.role_conflicts({'extraction_issues': both})) == 1


def test_a_reserve_is_asked_about_and_an_excluded_matter_is_not():
    state = reserve_case()
    kinds = {(i['matter_id'], i['kind']) for i in pending.build(state['package'], state['strategy'])}
    assert ('m2', 'role_conflict') in kinds
    state['package']['matters'][-1]['extraction_issues'] = [ISSUE]  # m9 is excluded: its own slot asks
    assert not any(i['matter_id'] == 'm9' for i in pending.build(state['package'], state['strategy']))


def test_the_question_of_the_selection_is_not_asked_twice():
    state = reserve_case(question='For Sigma Ports Holding, please confirm the lead-partner allocation.')
    plan = audit.slots(state)
    assert plan['selection_questions'] == {}
    letter = audit.write(state, Provider())['letter']
    first = letter['next_actions'][0]['message']
    assert first.startswith(pending.PREFIX + 'Omega Retail') or any(a['message'].startswith(pending.PREFIX + 'Sigma Ports Holding') for a in letter['next_actions'])
    asked = [a['message'] for a in letter['next_actions'] if 'Sigma Ports Holding' in a['message']]
    assert len(asked) == 1 and NARRATIVE in asked[0]


def test_every_reserve_has_the_state_of_its_record():
    state = case()
    plan = audit.slots(state)
    assert plan['reserves'] == {'R01': {'matter_id': 'm2', 'client': plan['reserves']['R01']['client']}}
    schema = audit.letter_schema(plan).model_json_schema()
    reserve = schema['$defs']['AuditReserve_R01']
    assert set(reserve['required']) == {'evidence', 'to_document'}
    assert reserve['properties']['evidence']['enum'] == ['solid', 'under_documented', 'weak']
    provider = Provider(slot_text={'evidence_gaps/reserve_evidence/R01/to_document': 'el trabajo jurídico del equipo y su resultado'})
    result = audit.write(state, provider)
    assert provider.calls[0][2]['reserve_slots'] == plan['reserves']
    text = result['letter']['evidence_gaps']
    assert contract.LINE + audit.RESERVE_EVIDENCE_LABEL in text
    assert 'Evidencia: sólida.' in text.split(audit.RESERVE_EVIDENCE_LABEL)[1] and 'Para reforzarlo' not in text.split(audit.RESERVE_EVIDENCE_LABEL)[1].split('**')[0]
    content = copy.deepcopy(result['audit_build']['content'])
    content['evidence_gaps']['reserve_evidence']['R01']['evidence'] = 'under_documented'
    line = audit.render(state, plan, content)['evidence_gaps']
    assert 'Evidencia: insuficientemente documentada. Para reforzarlo: el trabajo jurídico del equipo y su resultado.' in line
    assert 'evidence_gaps/reserve_evidence/R01/to_document' in [path for path, _, _ in audit.slot_texts(plan, content)]
    assert 'reserve_evidence has one required slot per\nreserve matter' in audit.TASK
    # The state lines are a register printed by the application, not prose of the Audit.
    assert audit.analytical_words({'x': '\n'.join(audit._reserve_lines(state, plan, content['evidence_gaps']['reserve_evidence']))}) == 0


def test_a_reserve_with_two_versions_is_contradictory_whatever_the_writer_rated():
    state = reserve_case()
    plan = audit.slots(state)
    result = audit.write(state, Provider())
    assert result['audit_build']['content']['evidence_gaps']['reserve_evidence']['R01']['evidence'] == 'solid'
    line = next(l for l in result['letter']['evidence_gaps'].splitlines() if l.startswith(contract.LINE + 'Sigma Ports Holding.'))
    assert line == contract.LINE + 'Sigma Ports Holding. Evidencia: información contradictoria por aclarar. La aclaración se pide en las preguntas a la firma.'
    assert plan['reserves']['R01']['matter_id'] == 'm2'


def test_an_audit_written_before_the_reserves_had_a_state_is_still_printed():
    state = case()
    plan = audit.slots(state)
    content = copy.deepcopy(audit.write(state, Provider())['audit_build']['content'])
    del content['evidence_gaps']['reserve_evidence']
    text = audit.render(state, plan, content)['evidence_gaps']
    assert audit.RESERVE_EVIDENCE_LABEL not in text and audit.RESERVE_HEADING in text
    assert list(audit.slot_texts(plan, content))


def test_the_document_is_provisional_wherever_its_questions_are_rebuilt():
    actions = [{'message': pending.PREFIX + 'Omega Retail: confirme el estado.', 'kind': 'matters'},
               {'message': pending.PREFIX + 'Sigma Ports: confirme quién lidera.', 'kind': 'matters'},
               {'message': 'Indiquen clientes de referencia.', 'kind': 'references'}]
    letter = reconcile_next_actions({'next_actions': copy.deepcopy(actions), 'next_steps': ''}, {'matters': []})
    assert letter['next_steps'].startswith('Entrega provisional: quedan 2 validaciones de la firma antes de la versión definitiva (las 2 primeras preguntas).')
    assert '\n1. ' + actions[0]['message'] in letter['next_steps']
    again = reconcile_next_actions(letter, {'matters': []})  # a second pass does not repeat the heading
    assert again['next_steps'].count('Entrega provisional') == 1
    plain = reconcile_next_actions({'next_actions': actions[2:], 'next_steps': ''}, {'matters': []})
    assert plain['next_steps'] == '1. Indiquen clientes de referencia.'
    assert pending.count(actions) == 2 and pending.heading(1).startswith('Entrega provisional: queda 1 validación') and pending.heading(0) == ''


def test_a_correction_of_the_audit_keeps_the_validations_word_for_word():
    owned = {'message': pending.PREFIX + 'Omega Retail: confirme el estado.', 'kind': 'matters'}
    previous = [owned, {'message': 'Pregunta anterior del redactor.', 'kind': 'matters'}]
    rewritten = [{'message': pending.PREFIX + 'Omega Retail: ¿cuál es el estado?', 'kind': 'matters'},  # reworded by a writer
                 {'message': pending.PREFIX + 'Una validación que nadie derivó.', 'kind': 'matters'},
                 {'message': 'Pregunta nueva del redactor.', 'kind': 'lawyers'}]
    assert pending.keep(previous, rewritten) == [owned, rewritten[2]]
    assert pending.keep(previous, []) == [owned]
    assert pending.keep([], rewritten[2:]) == rewritten[2:]
    import inspect
    from core import editorial_repair
    source = inspect.getsource(editorial_repair.repair_letter)
    assert source.index('pending_validations.keep(') < source.index('fixed=reconcile_next_actions(')


load_tests = function_tests.loader(globals())
