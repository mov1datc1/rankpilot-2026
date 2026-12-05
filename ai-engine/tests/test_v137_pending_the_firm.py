"""What the firm must validate before the definitive delivery, and matters left out provisionally (v1.0.137).

Synthetic data only: invented firm, lawyers and clients.
"""
import function_tests
import copy

from core import audit_construction as audit, audit_contract as contract, fact_sheet, pending_validations as pending
from core.editorial_case import prepare_case
from core.editorial_construction import VERSION as CONSTRUCTION
from test_audit_construction import Provider
from test_biography_depth import depth_case

CONCLUDED = 'Completed on 01/03/2026 with a ruling for Omega Retail'
ONGOING = 'Delta Legal is acting for Omega Retail in a customs review of its imports.'


def case(excluded=None):
    """The shared synthetic case, with one more matter left out of the portfolio."""
    package, strategy, proposal = depth_case()
    package['matters'][0].update(client='Omega Retail', publication_route='D', resolved_publication_status='publishable',
                                 value='Confidential: USD 2,000,000 (customs duties and penalties).',
                                 contested_facts=[{'subject': 'status', 'quote_a': CONCLUDED, 'quote_b': ONGOING, 'kind': 'incompatible'}])
    package['matters'].append({'id': 'm9', 'client': 'Sigma Ports', 'name': 'Sigma Ports', 'publication_route': 'E',
                               'resolved_publication_status': 'confidential', 'value': 'Confidential',
                               'rawNotes': 'Sigma Ports bought a terminal. The record does not say what the team did.', **(excluded or {})})
    strategy = copy.deepcopy(strategy)
    strategy['matters'].append({'matter_id': 'm9', 'disposition': 'excluded', 'rationale': 'The record shows no work of this practice.'})
    state = {'package': package, 'strategy': strategy}
    state.update(prepare_case(state))
    return {**state, 'development': {**proposal, 'construction_contract': CONSTRUCTION}}


def test_a_field_that_only_says_confidential_marks_nothing():
    assert pending.marked_data({'value': 'Confidential.'}) == []
    assert pending.marked_data({'value': 'Confidential: USD 2,000,000 (customs duties).'}) == [
        ('el campo de valor', 'Confidential: USD 2,000,000 (customs duties).')]
    marked = pending.marked_data({'rawNotes': 'The parties settled. The settlement amount (confidential) was USD 3 million. The client keeps its confidential know-how.'})
    assert marked == [('la narrativa', 'The settlement amount (confidential) was USD 3 million.')]
    publishable = {'publication_route': 'D', 'value': 'Confidential: USD 2,000,000 (customs duties).'}
    assert pending.confidential_marks({}, publishable) and not pending.confidential_marks({}, {**publishable, 'publication_route': 'E'})
    assert not pending.confidential_marks({}, {**publishable, 'public_use_restricted': True})


def test_the_application_asks_each_discrepancy_with_the_evidence_to_recover():
    state = case()
    items = pending.build(state['package'], state['strategy'])
    assert [i['kind'] for i in items] == ['contested_fact', 'confidential_mark']
    status = items[0]['message']
    assert status.startswith('Omega Retail: el expediente da dos versiones incompatibles sobre el estado del asunto: «' + CONCLUDED + '»')
    for wanted in ('qué decisión o acto lo cerró', 'su fecha', 'con qué fundamentos', 'la cuantía o el alivio', 'un procedimiento distinto'):
        assert wanted in status
    assert 'Confirme si ese dato puede publicarse' in items[1]['message'] and 'USD 2,000,000' in items[1]['message']
    assert pending.summary(items) == {'version': pending.VERSION, 'pending': 2, 'by_kind': {'contested_fact': 1, 'confidential_mark': 1}, 'matters': ['Omega Retail']}
    other = pending._contested('Omega Retail', {'subject': 'lead lawyer', 'quote_a': 'Ana Ruiz Soto led it', 'quote_b': 'Bruno Lima led it'})
    assert 'sobre quién lidera el asunto' in other and 'Indique cuál es la correcta' in other and 'qué decisión' not in other
    # A matter left out of the portfolio is asked through its own exclusion, not here.
    state['package']['matters'][-1]['contested_facts'] = [{'subject': 'status', 'quote_a': 'a', 'quote_b': 'b'}]
    assert len(pending.build(state['package'], state['strategy'])) == 2
    assert pending.heading([]) == '' and pending.heading(items).startswith('Entrega provisional: quedan 2 validaciones de la firma')


def test_the_audit_prints_the_validations_first_and_says_the_delivery_is_provisional():
    state, provider = case(), Provider()
    result = audit.write(state, provider)
    letter, payload = result['letter'], provider.calls[0][2]
    assert len(payload['validations_asked_by_the_application']) == 2
    schema = audit.letter_schema(audit.slots(state))
    assert schema.model_fields['next_actions'].metadata[0].max_length == contract.MAX_QUESTIONS - 2
    lines = letter['next_steps'].splitlines()
    assert lines[0].startswith('Entrega provisional: quedan 2 validaciones de la firma antes de la versión definitiva')
    assert lines[1].startswith('1. ' + pending.PREFIX + 'Omega Retail: el expediente da dos versiones')
    assert lines[2].startswith('2. ' + pending.PREFIX + 'Omega Retail: el campo de valor lleva una marca de confidencialidad')
    assert [a['message'].startswith(pending.PREFIX) for a in letter['next_actions']] == [True, True]  # the offline writer adds none
    assert result['audit_build']['pending_validations']['pending'] == 2
    assert 'NEVER ask about them again in' in audit.TASK
    # The mandate whose record contradicts itself is printed as such, whatever the writer rated.
    assert letter['portfolio'].splitlines()[0].endswith('Evidencia: información contradictoria por aclarar. Para reforzarlo: Texto sintético de la prueba local.')
    clean = audit.write({**state, 'package': {**state['package'], 'matters': [{k: v for k, v in m.items() if k not in ('contested_facts', 'value')} for m in state['package']['matters']]}}, Provider())
    assert not clean['letter']['next_steps'].startswith('Entrega provisional') and clean['audit_build']['pending_validations']['pending'] == 0


def test_the_fact_sheet_states_the_marked_datum_for_writers_and_reviewers():
    state = case()
    sheet = fact_sheet.build(state['package'], state['strategy'], state['development'])
    entry = next(c for c in sheet['clients'] if c['matter_id'] == state['package']['matters'][0]['id'])
    assert entry['confidential_marks'] == [{'where': 'el campo de valor', 'text': 'Confidential: USD 2,000,000 (customs duties and penalties).'}]
    rule = ' '.join(fact_sheet.RULE.split())
    assert 'it is a validation the firm gives, never a defect of the generated text to rewrite' in rule


def test_a_matter_left_out_has_its_situation_and_only_one_is_a_closed_exclusion():
    state = case()
    plan = audit.slots(state)
    assert list(plan['exclusions']) == ['X01'] and plan['exclusions']['X01']['client'] == 'Sigma Ports'
    slot = audit.letter_schema(plan).model_fields['evidence_gaps'].annotation.model_fields['exclusions'].annotation.model_fields['X01'].annotation
    assert set(slot.model_fields) == {'reason', 'situation', 'question'}
    answer = lambda situation, question: {'X01': {'reason': 'El expediente no describe el trabajo aduanero del equipo.', 'situation': situation, 'question': question}}
    potential = audit._exclusion_lines(state, plan, answer('potential', '¿Qué trabajo aduanero hizo el equipo y con qué resultado?'))
    assert potential == ['— Sigma Ports: El expediente no describe el trabajo aduanero del equipo. Situación: con potencial estratégico; '
                         'evidencia por ampliar. Queda fuera de esta versión de forma provisional, pendiente de la firma. '
                         'Pregunta a la firma: ¿Qué trabajo aduanero hizo el equipo y con qué resultado?']
    closed = audit._exclusion_lines(state, plan, answer('not_relevant', ''))[0]
    assert closed.endswith('Situación: sin relevancia para esta práctica, según el propio expediente.') and 'provisional' not in closed
    disputed = case({'contested_facts': [{'subject': 'client', 'quote_a': 'a', 'quote_b': 'b'}]})
    line = audit._exclusion_lines(disputed, audit.slots(disputed), answer('not_relevant', ''))[0]
    assert 'Situación: información contradictoria por aclarar.' in line and 'provisional' in line
    assert audit._exclusion_lines(state, plan, 'Texto de un Audit anterior.') == ['Texto de un Audit anterior.']
    task = ' '.join(audit.TASK.split())
    assert 'An absence of evidence is never an absence of relevant work' in task


def test_the_written_audit_carries_the_exclusion_and_its_slots_can_be_repaired():
    state, provider = case(), Provider()
    result = audit.write(state, provider)
    assert provider.calls[0][2]['exclusion_slots'] == {'X01': {'matter_id': 'm9', 'client': 'Sigma Ports'}}
    gaps = result['letter']['evidence_gaps']
    assert audit.EXCLUDED_HEADING in gaps and '— Sigma Ports: Texto sintético de la prueba local. Situación: con potencial estratégico' in gaps
    paths = [path for path, _, _ in audit.slot_texts(audit.slots(state), result['audit_build']['content'])]
    assert 'evidence_gaps/exclusions/X01/reason' in paths and 'evidence_gaps/exclusions/X01/question' in paths


# ---- Four levels of a lawyer's role (owner's review of 4 Dec 2026, point 4) ----

def test_the_register_keeps_a_named_part_of_the_work_only_when_the_record_says_it():
    from core import case_register
    package = {'firm_name': 'Delta Legal', 'lawyers': [{'name': 'Ana Ruiz Soto', 'role': 'Partner'}, {'name': 'Bruno Lima', 'role': 'Associate'}],
               'matters': [{'id': 'm1', 'client': 'Omega Retail', 'leadPartner': 'Ana Ruiz Soto', 'teamMembers': 'Bruno Lima',
                            'rawNotes': 'Delta Legal defended Omega Retail in a customs review. Bruno Lima was responsible for the tariff classification analysis.'}]}
    said = 'Bruno Lima was responsible for the tariff classification analysis.'
    reading = {'clients': [], 'lawyers': [], 'matters': [{'matter_id': 'm1', 'leads': [], 'team': [], 'status': 'unknown', 'completion_year': 0,
               'completion_month': 0, 'completion_quote': '', 'public_use_restricted': False, 'restriction_quote': '', 'material_conflicts': [],
               'cross_border_doubt': '', 'technical': [
                   {'name': 'Bruno Lima', 'part': 'the tariff classification analysis', 'quote': said},
                   {'name': 'Bruno Lima', 'part': 'the negotiation with customs', 'quote': said},          # not in the quote
                   {'name': 'Ana Ruiz Soto', 'part': 'the tariff classification analysis', 'quote': said},   # the quote names someone else
                   {'name': 'Bruno Lima', 'part': 'the oral hearing', 'quote': 'Bruno Lima conducted the oral hearing.'}]}]}  # not in the record
    register = case_register.validate(reading, package)
    assert case_register.VERSION == 'case-register-v4' and 'case-register-v3' in case_register.READABLE
    assert register['matters']['m1']['technical'] == [{'name': 'Bruno Lima', 'roster': 'bruno lima', 'part': 'the tariff classification analysis', 'quote': said}]
    assert len([r for r in register['rejected'] if r.startswith('responsibility not found')]) == 3
    assert case_register.rules_register(package)['matters']['m1']['technical'] == []
    assert 'technical' in case_register.MatterFacts.model_fields


def roles_case():
    from core import case_register
    package = {'firm_name': 'Delta Legal', 'lawyers': [{'name': 'Ana Ruiz Soto', 'role': 'Partner'}, {'name': 'Bruno Lima', 'role': 'Associate'},
                                                       {'name': 'Carla Vega', 'role': 'Partner'}],
               'matters': [{'id': 'm1', 'client': 'Omega Retail', 'leadPartner': 'Ana Ruiz Soto', 'teamMembers': 'Bruno Lima'},
                           {'id': 'm2', 'client': 'Sigma Ports', 'leadPartner': 'Ana Ruiz Soto; Carla Vega', 'teamMembers': 'Bruno Lima'}]}
    register = case_register.rules_register(package)
    register['matters']['m1']['technical'] = [{'name': 'Bruno Lima', 'roster': 'bruno lima', 'part': 'the tariff classification analysis', 'quote': 'q'}]
    register['matters']['m2']['technical'] = [{'name': 'Carla Vega', 'roster': 'carla vega', 'part': 'the appeal brief', 'quote': 'q'}]
    package['case_register'] = register
    return case_register.apply(package)


def test_the_fact_sheet_gives_four_levels_and_never_upgrades_one():
    sheet = fact_sheet.build(roles_case())
    people = {p['name']: p for p in sheet['lawyers']}
    assert people['Ana Ruiz Soto']['leads_alone'] == ['Omega Retail'] and people['Ana Ruiz Soto']['co_leads'] == [{'client': 'Sigma Ports', 'with': ['Carla Vega']}]
    assert people['Bruno Lima']['technical_responsibility'] == [{'client': 'Omega Retail', 'part': 'the tariff classification analysis'}]
    assert people['Bruno Lima']['team_member'] == ['Sigma Ports'] and people['Bruno Lima']['leads_alone'] == []
    # A lawyer who leads keeps the level of lead; the part the record names is recorded as her own.
    assert people['Carla Vega']['technical_responsibility'] == [] and people['Carla Vega']['own_parts'] == [{'client': 'Sigma Ports', 'part': 'the appeal brief'}]
    assert 'four levels of a lawyer\'s role' in ' '.join(fact_sheet.RULE.split())
    earlier = roles_case()
    for facts in earlier['case_register']['matters'].values():
        facts.pop('technical')  # a register read before v4
    assert {p['name']: p['technical_responsibility'] for p in fact_sheet.build(earlier)['lawyers']} == {'Ana Ruiz Soto': [], 'Bruno Lima': [], 'Carla Vega': []}


def test_the_audit_prints_the_four_levels_and_b9_proofs_follow_them():
    package = roles_case()
    line = audit.role_levels({'package': package}, 'Bruno Lima')
    assert line == ('— Niveles de rol documentados: liderazgo autónomo: ninguno documentado en el expediente. Coliderazgo: ninguno documentado '
                    'en el expediente. Responsabilidad técnica especializada: 1 (Omega Retail, the tariff classification analysis). '
                    'Integrante del equipo: 1 (Sigma Ports).')
    assert audit.role_levels({'package': package}, 'Ana Ruiz Soto').startswith('— Niveles de rol documentados: liderazgo autónomo: 1 (Omega Retail). Coliderazgo: 1 (Sigma Ports).')
    assert audit.role_levels({'package': package}, 'Carla Vega').endswith(
        'Partes del trabajo que el expediente le atribuye por nombre en asuntos que lidera: Sigma Ports, the appeal brief.')
    from core import finale
    candidate = {'name': 'Bruno Lima', 'supporting_matters': [{'matter_id': 'm2', 'personal_role': 'Team member'}, {'matter_id': 'm1', 'personal_role': 'Team member'}]}
    proofs = finale.proofs_for(package, {'matters': [{'matter_id': 'm2', 'text': 'x'}, {'matter_id': 'm1', 'text': 'y'}]}, candidate, 2)
    assert [p['matter_id'] for p in proofs] == ['m1', 'm2'] and proofs[0]['own_part'] == ['the tariff classification analysis'] and 'own_part' not in proofs[1]


def test_an_inconsistency_the_audit_states_is_asked_by_the_application():
    state = case()
    plan = audit.slots(state)
    assert 'inconsistencies' in audit.letter_schema(plan).model_fields
    provider = Provider()
    content = audit.write(state, provider)['audit_build']['content']
    content['inconsistencies'] = [{'matter': 'Sigma Ports', 'versions': 'El campo nombra a Ana Ruiz Soto como líder y la narrativa a Bruno Lima',
                                   'question': '¿Quién lideró el mandato y qué hizo cada uno?'}]
    letter = audit.render(state, plan, content)
    lines = letter['next_steps'].splitlines()
    assert lines[0].startswith('Entrega provisional: quedan 3 validaciones')
    assert lines[3] == ('3. Validación pendiente. Sigma Ports: El campo nombra a Ana Ruiz Soto como líder y la narrativa a Bruno Lima. '
                        '¿Quién lideró el mandato y qué hizo cada uno?')
    assert 'inconsistencies/0/question' in [path for path, _, _ in audit.slot_texts(plan, content)]
    earlier = {k: v for k, v in content.items() if k != 'inconsistencies'}   # an Audit written before this field
    assert audit.render(state, plan, earlier)['next_steps'].splitlines()[0].startswith('Entrega provisional: quedan 2 validaciones')
    assert 'that statement has its entry here' in ' '.join(audit.TASK.split())


def test_a_question_the_selection_left_for_the_firm_is_printed_unless_something_else_asks_it():
    state = case()
    state['strategy']['pending_questions'] = [
        'For Omega Retail, please confirm whether the customs review concluded.',          # the application asks it (a validation)
        'For Sigma Ports, please identify the customs work of the team.',                   # its exclusion slot asks it
        'For Norland Foods, please confirm the lead-partner allocation: the narrative names two leaders and the field one.']
    state['package']['matters'][1].update(client='Norland Foods')
    plan = audit.slots(state)
    assert list(plan['selection_questions']) == ['S01'] and plan['selection_questions']['S01']['question'].startswith('For Norland Foods')
    assert audit.question_limit(plan) == contract.MAX_QUESTIONS - 2 - 1
    schema = audit.letter_schema(plan)
    assert 'Selection\'s question: For Norland Foods' in schema.model_fields['selection_questions'].annotation.model_fields['S01'].description
    provider = Provider()
    result = audit.write(state, provider)
    assert provider.calls[0][2]['selection_question_slots'] == {'S01': plan['selection_questions']['S01']['question']}
    lines = result['letter']['next_steps'].splitlines()
    assert lines[3] == '3. Texto sintético de la prueba local.' and len(lines) == 4   # after the two validations
    assert 'selection_questions/S01' in [path for path, _, _ in audit.slot_texts(plan, result['audit_build']['content'])]
    assert 'selection_questions' not in audit.letter_schema(audit.slots(case())).model_fields


load_tests = function_tests.loader(globals())
