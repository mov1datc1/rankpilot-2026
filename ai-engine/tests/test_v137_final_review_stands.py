"""A paid final verdict is not discarded for one finding, and a party's name is not a contested fact (v1.0.137).

Synthetic data only: invented firm, lawyers and clients.
"""
import function_tests
import copy
from types import SimpleNamespace
from unittest.mock import patch

from core import editorial_strategy, fact_check
from core.outcome_qualification import grounded_outcome_qualification, withhold_ungrounded
from core.review_graph import Verdict, calibrate_verdict, editor, invoke_role

CONCLUDED = 'Completed on 01/03/2026 with a ruling for Omega Retail'
ONGOING = 'DELTA LEGAL is acting for Omega Retail in a customs review of its imports.'
CLAIM = 'Delta Legal acts for Omega Retail in a customs review.'
PACKAGE = {'firm_name': 'Delta Legal',
           'matters': [{'id': 'm1', 'client': 'Omega Retail', 'client_name': 'Omega Retail', 'rawNotes': ONGOING,
                        'completionDate': CONCLUDED,
                        'contested_facts': [{'subject': 'status', 'quote_a': CONCLUDED, 'quote_b': ONGOING, 'kind': 'incompatible'}]}],
           'rendered_artifact': CLAIM, 'rendered_audit': 'Audit.'}
# What the reviewer returned in the real run: the narrow permission, without the separately
# attested interim result that permission requires (a status discrepancy has none).
UNGROUNDED = {'code': 'SOURCE_CONFLICT', 'severity': 'critical', 'scope': 'submission', 'matter_id': 'm1', 'field_path': 'outcome',
              'message': 'La narrativa cuenta el mandato en presente y el campo dice que concluyó a favor.',
              'conflict_basis': 'source_vs_source', 'conflict_resolution': 'qualify_disputed_outcome',
              'source_quote': CONCLUDED, 'artifact_quote': CLAIM,
              'outcome_qualification': {'disputed_alternatives': [CONCLUDED, ONGOING], 'undisputed_result_quote': '',
                                        'result_kind': 'procedural_step', 'preserves_material_work': True, 'preserves_selection_basis': True}}
OTHER = {'code': 'UNSUPPORTED_CLAIM', 'severity': 'critical', 'scope': 'submission', 'matter_id': 'm1',
         'message': 'Otra observación del mismo veredicto.', 'source_quote': ONGOING, 'artifact_quote': CLAIM}


def test_an_unsupported_permission_is_withheld_and_the_finding_stays():
    assert not grounded_outcome_qualification(UNGROUNDED, PACKAGE)
    verdict = {'passed': False, 'defects': [copy.deepcopy(OTHER), copy.deepcopy(UNGROUNDED)]}
    before = copy.deepcopy(verdict)
    kept, notes = withhold_ungrounded(verdict, PACKAGE)
    assert verdict == before
    assert kept['defects'][0] == OTHER
    finding = kept['defects'][1]
    assert finding['conflict_resolution'] == 'confirm_source' and finding['outcome_qualification'] is None
    for key in ('code', 'severity', 'scope', 'matter_id', 'message', 'source_quote', 'artifact_quote', 'conflict_basis'):
        assert finding[key] == UNGROUNDED[key]
    assert notes == [{'defect': 1, 'matter_id': 'm1', 'note': 'outcome qualification not grounded: kept as a source conflict the firm confirms'}]
    assert withhold_ungrounded(kept, PACKAGE) == (kept, [])


def test_the_reviewer_s_answer_validates_with_a_permission_that_lacks_its_assessment():
    """The schema rejects the permission without its assessment; the rule runs before the schema."""
    answer = {'passed': False, 'defects': [{**UNGROUNDED, 'outcome_qualification': None}, OTHER]}
    raw = SimpleNamespace(response_metadata={'status': 'completed', 'model_name': 'offline'}, usage_metadata={'total_tokens': 9}, id='synthetic')
    with patch('core.review_graph.create_chat_model') as model, patch('core.review_graph.RAGRouter') as router:
        router.return_value.get_rag_context.return_value = ''
        router.return_value.get_rag_manifest.return_value = []
        model.return_value.model_copy.return_value = model.return_value
        model.return_value.with_structured_output.return_value.invoke.return_value = {'raw': raw, 'parsed': answer, 'parsing_error': None}
        value, trace = invoke_role({'package': PACKAGE, 'trace': []}, 'editor', Verdict, 'Review.', {'package': PACKAGE, 'letter': {}})
    assert [d['conflict_resolution'] for d in value['defects']] == ['confirm_source', None]
    assert len(value['defects']) == 2 and value['defects'][1]['message'] == OTHER['message']
    assert trace[-1]['withheld_permissions'][0]['matter_id'] == 'm1'


def test_the_final_review_returns_its_verdict_and_asks_the_firm():
    receipt = {'role': 'editor', 'provider_request_id': 'synthetic-request', 'usage': {'total_tokens': 123}}
    with patch('core.review_graph.invoke_role', return_value=({'passed': False, 'defects': [copy.deepcopy(UNGROUNDED), copy.deepcopy(OTHER)]}, [receipt])) as invoke:
        result = editor({'package': PACKAGE, 'strategy': {}, 'letter': {}})
    assert invoke.call_count == 1
    judge = result['judge']
    assert judge['passed'] is False and len(judge['defects']) == 2
    conflict = next(d for d in judge['defects'] if d['code'] == 'SOURCE_CONFLICT')
    assert conflict['severity'] == 'critical' and conflict['owner'] == 'user' and conflict['action'] == 'confirm'
    assert 'qualification_validated' not in conflict and conflict['conflict_resolution'] == 'confirm_source'
    assert result['trace'][-1]['provider_request_id'] == 'synthetic-request'
    assert calibrate_verdict({'passed': False, 'defects': [copy.deepcopy(conflict)]}, PACKAGE)['defects'][0]['owner'] == 'user'


def test_the_name_of_the_firm_or_of_the_client_is_never_a_version_of_a_contested_fact():
    conflict, matter = PACKAGE['matters'][0]['contested_facts'][0], PACKAGE['matters'][0]
    text = 'DELTA LEGAL advises OMEGA RETAIL on the classification of its imports in a customs review.'
    assert sorted(fact_check.contested_terms(conflict, text)) == ['DELTA', 'LEGAL']  # the former reading
    parties = fact_check.party_words(PACKAGE, matter)
    assert {'delta', 'legal', 'omega', 'retail'} <= parties
    assert fact_check.contested_terms(conflict, text, parties) == []
    assert editorial_strategy.conflict_faults(PACKAGE, [{'matter_id': 'm1', 'text': text}]) == []
    found = fact_check.findings(PACKAGE, {}, {'matters': [{'matter_id': 'm1', 'text': text}], 'candidates': []})
    assert not [f for f in found if f['family'] == 'conflict']


def test_an_institution_in_capitals_is_still_a_version():
    conflict = {'subject': 'forum', 'quote_a': 'a treaty arbitration under investment agreements', 'quote_b': 'an arbitration at the ICC in Paris'}
    package = {'firm_name': 'DELTA LEGAL', 'matters': [{'id': 'm1', 'client': 'OMEGA RETAIL', 'contested_facts': [conflict]}]}
    parties = fact_check.party_words(package, package['matters'][0])
    assert fact_check.contested_terms(conflict, 'DELTA LEGAL acted for OMEGA RETAIL before the ICC.', parties) == ['ICC']
    assert editorial_strategy.conflict_faults(package, [{'matter_id': 'm1', 'text': 'The claim was heard at the ICC.'}])


load_tests = function_tests.loader(globals())
