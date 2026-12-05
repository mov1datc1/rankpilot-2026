"""The firm's own record is the inventory of a work highlight, not the plan's selection (v1.0.137).

Synthetic data only: invented firm, lawyers and clients.
"""
import function_tests
import copy

from pydantic import ValidationError

from core import construction_bindings as bindings, record_inventory
from core.editorial_case import prepare_case
from core.editorial_construction import advance, schemas
from construction_fixture import answer
from test_biography_depth import depth_case

MATTER = {
    'id': 'm1', 'client': 'Omega Retail - one of the largest grocery chains in Norland', 'client_name': 'Omega Retail',
    'rawNotes': ('Delta Legal represents Omega Retail in an appeal against a tax assessment. '
                 'The dispute turns on whether exchange losses are deductible on an accrual basis.\n'
                 'Omega Retail operates four hundred stores and its margins depend on imported goods. '
                 'The matter may set a precedent for importers in Norland. Ok.'),
    'otherInfo': 'The appeal was reported in the national business press.'}
ANCHORS = ['The dispute turns on whether exchange losses are deductible on an accrual basis.',
           'Delta Legal represents Omega Retail in an appeal against a tax assessment']


def test_the_units_are_the_sentences_of_the_record_and_the_client_description():
    units = record_inventory.units(MATTER)
    assert units == ['Delta Legal represents Omega Retail in an appeal against a tax assessment.',
                     'The dispute turns on whether exchange losses are deductible on an accrual basis.',
                     'Omega Retail operates four hundred stores and its margins depend on imported goods.',
                     'The matter may set a precedent for importers in Norland.',
                     'The appeal was reported in the national business press.',
                     'one of the largest grocery chains in Norland']


def test_a_unit_the_anchors_already_hold_is_not_asked_twice():
    assert record_inventory.missing(MATTER, ANCHORS) == [
        'Omega Retail operates four hundred stores and its margins depend on imported goods.',
        'The matter may set a precedent for importers in Norland.',
        'The appeal was reported in the national business press.',
        'one of the largest grocery chains in Norland']
    assert record_inventory.missing(MATTER, record_inventory.units(MATTER)) == []


def test_the_client_description_is_read_without_a_register_name_and_never_from_a_bare_name():
    assert record_inventory.client_description({'client': 'Omega Retail – a family-owned grocery chain'}) == ['a family-owned grocery chain']
    assert record_inventory.client_description({'client': 'Omega Retail', 'client_name': 'Omega Retail'}) == []
    assert record_inventory.client_description({'client': 'Omega Retail', 'clientDescription': 'A grocery chain with four hundred stores'}) == ['A grocery chain with four hundred stores']


def plan_entry():
    return {'matter_id': 'm1', 'legal_issue_source_quote': ANCHORS[0], 'decisive_source_quotes': [ANCHORS[1]]}


def test_the_answer_is_bound_to_every_unit_of_the_record():
    _, _, matter_model, _ = schemas(*depth_case()[:2])
    records = record_inventory.for_plan({'matters': [MATTER]}, [plan_entry()])
    owned = bindings.matter_bindings([plan_entry()], records)
    assert list(owned['M01']['record']) == ['record_01', 'record_02', 'record_03', 'record_04']
    model = bindings.matter_schema(matter_model, owned)
    text = 'Omega Retail, one of the largest grocery chains in Norland, operates four hundred stores.'
    value = {'matters': {'M01': {'text': text, 'completion_status': 'Ongoing.',
             'anchor_execution': {ref: text for ref in owned['M01']['anchors']},
             'record_execution': {'record_01': {'passage': 'operates four hundred stores', 'withheld': ''},
                                  'record_02': {'passage': '', 'withheld': 'no_fact'},
                                  'record_03': {'passage': '', 'withheld': ''},
                                  'record_04': {'passage': 'one of the largest grocery chains in Norland', 'withheld': ''}}}}}
    model.model_validate(value)
    dropped = copy.deepcopy(value)
    del dropped['matters']['M01']['record_execution']['record_02']
    with function_tests.raises(ValidationError):
        model.model_validate(dropped)
    shorter = copy.deepcopy(value)
    shorter['matters']['M01']['record_execution']['record_02']['withheld'] = 'brevity'
    with function_tests.raises(ValidationError):
        model.model_validate(shorter)
    projected, receipts = bindings.expand_matters(value, owned)
    assert projected['matters'] == [{'matter_id': 'm1', 'text': text, 'completion_status': 'Ongoing.'}]
    record = {r['anchor']: r for r in receipts if r.get('kind') == 'record'}
    assert record['record_01']['binding_verified'] and record['record_04']['binding_verified']
    assert record['record_02']['withheld'] == 'no_fact' and not record['record_02']['binding_verified']
    assert record_inventory.report(receipts) == {'version': record_inventory.VERSION, 'units': 4, 'carried': 2,
                                                 'withheld': {'no_fact': 1}, 'unaccounted': 1}


def test_a_matter_whose_record_the_anchors_hold_keeps_the_previous_contract():
    owned = bindings.matter_bindings([plan_entry()], {'m1': []})
    assert 'record' not in owned['M01']
    assert bindings.matter_bindings([plan_entry()]) == owned


def test_the_matter_writer_receives_the_record_units_and_the_build_reports_them():
    package, strategy, proposal = depth_case()
    state = {'package': package, 'strategy': strategy, 'selection_validated': True, 'selection_review_validated': True}
    state.update(prepare_case(state))
    core = next(d['matter_id'] for d in strategy['matters'] if d.get('disposition') == 'core')
    source = next(m for m in package['matters'] if m['id'] == core)
    source['rawNotes'] = str(source.get('rawNotes') or '') + '\nThe client operates four hundred stores across three regions of the country.'
    calls = []

    def invoke(current, role, schema, instruction, payload):
        calls.append((schema.__name__, instruction, payload))
        return answer(schema, payload, proposal), current.get('trace', []) + [{'role': role, 'usage': {'total_tokens': 1}}]
    result = advance(state, invoke)
    assert result['development_validated'], result['errors']
    writer = [(instruction, payload) for name, instruction, payload in calls if name == 'MatterNarratives']
    owned = next(binding for _, payload in writer for binding in payload['source_bindings'].values() if binding['matter_id'] == core)
    assert 'The client operates four hundred stores across three regions of the country.' in owned['record'].values()
    assert any(record_inventory.TASK in instruction for instruction, _ in writer)
    inventory = result['development_build_report']['record_inventory']
    assert inventory['units'] >= 1 and inventory['unaccounted'] == 0
    assert all('record_execution' not in m and 'anchor_execution' not in m for m in result['development']['matters'])


load_tests = function_tests.loader(globals())
