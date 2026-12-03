"""v1.0.134: the editorial owner's criteria are the one executable specification (core/norm.py).

Synthetic people, firm, clients and countries only.
"""
import inspect
import unittest

from core import case_register, editorial_strategy, fact_check, fact_sheet, finale, norm


class OneText(unittest.TestCase):
    def test_writers_and_reviewers_read_the_same_paragraphs(self):
        self.assertIn(norm.DISCREPANCIES, editorial_strategy.SPEC)
        self.assertIn(norm.ATTRIBUTION, editorial_strategy.SPEC)
        self.assertIn(norm.CONFIDENTIALITY, editorial_strategy.SPEC)
        self.assertIs(editorial_strategy.MATERIAL_CONFLICTS, norm.DISCREPANCIES)
        from core.review_graph import BASE
        for paragraph in (norm.PURPOSE, norm.ATTRIBUTION, norm.DISCREPANCIES, norm.CONFIDENTIALITY, norm.RANKINGS,
                          norm.TEMPORAL, norm.INTELLIGENCE, norm.DELIVERABLES, norm.OBSERVATIONS):
            self.assertEqual(BASE.count(paragraph), 1)

    def test_the_retired_doctrine_is_stated_nowhere(self):
        import core.editorial_construction as ec, core.editorial_development as ed, core.prose_rules as pr, core.public_privacy as pp, core.review_graph as rg
        for module in (ec, ed, pr, pp, rg, fact_check, fact_sheet, finale, editorial_strategy, case_register):
            source = inspect.getsource(module)
            for retired in ('states neither version: it describes', 'never a\ntreaty, investment or institutional arbitration',
                            'no size at all', 'never give a size', 'Report it even when an expert could reconcile'):
                self.assertNotIn(retired, source, module.__name__)

    def test_no_real_case_in_the_norm(self):
        for word in ('Paris', 'ICC', 'Venezuel', 'Chambers'):
            self.assertNotIn(word, norm.REVIEW)


class Register(unittest.TestCase):
    def test_a_legacy_reading_of_nature_against_institution_is_a_point_to_clarify(self):
        self.assertEqual(case_register.conflict_kind({'subject': 'arbitral forum'}), 'to_clarify')
        self.assertEqual(case_register.conflict_kind({'subject': 'legal basis'}), 'to_clarify')
        self.assertEqual(case_register.conflict_kind({'subject': 'outcome'}), 'incompatible')
        self.assertEqual(case_register.conflict_kind({'subject': 'lead lawyer'}), 'incompatible')
        self.assertEqual(case_register.conflict_kind({'subject': 'arbitral forum', 'kind': 'incompatible'}), 'incompatible')

    def test_the_schema_asks_which_kind(self):
        self.assertIn('kind', case_register.Conflict.model_fields)
        self.assertIn('DIFFERENT facts', case_register.Conflict.model_fields['kind'].description)

    def test_only_an_incompatibility_forbids_a_version(self):
        package = {'matters': [{'id': 'm1'}, {'id': 'm2'}], 'case_register': {'version': 'case-register-v3', 'method': 'model', 'clients': {}, 'lawyers': {}, 'matters': {
            'm1': {'leads': [], 'team': [], 'material_conflicts': [{'subject': 'arbitral forum', 'quote_a': 'an investment arbitration under the treaty', 'quote_b': 'filed at the SCC in Stockholm', 'kind': 'to_clarify'}]},
            'm2': {'leads': [], 'team': [], 'material_conflicts': [{'subject': 'outcome', 'quote_a': 'the claim was upheld', 'quote_b': 'the claim was dismissed', 'kind': 'incompatible'}]}}}}
        applied = {m['id']: m for m in case_register.apply(package)['matters']}
        self.assertNotIn('contested_facts', applied['m1'])
        self.assertEqual(applied['m1']['points_to_clarify'][0]['subject'], 'arbitral forum')
        self.assertEqual(applied['m2']['contested_facts'][0]['subject'], 'outcome')
        self.assertNotIn('points_to_clarify', applied['m2'])

    def test_a_supported_characterisation_is_not_a_fault(self):
        package = {'matters': [{'id': 'm1', 'client': 'Omega Retail', 'points_to_clarify': [{'subject': 'arbitral forum', 'quote_a': 'an investment arbitration under the applicable bilateral treaty', 'quote_b': 'Arbitration filed at the SCC in Stockholm', 'kind': 'to_clarify'}]}]}
        text = 'Delta Legal acted as Norland public law counsel in an international investment arbitration under the applicable treaty.'
        self.assertEqual(editorial_strategy.conflict_faults(package, [{'matter_id': 'm1', 'text': text}]), [])


class Profiles(unittest.TestCase):
    def test_a_team_member_profile_states_the_work_of_the_team(self):
        flat = ' '.join(finale.TEAM_TASK.split())
        self.assertIn('never generic', flat)
        self.assertIn('Experience stated from an accredited participation is permitted', flat)
        self.assertNotIn('at most two participations stated in one sentence', flat)
        self.assertIn('never a bare membership', ' '.join(editorial_strategy.PROOF_CLAUSES.split()))


if __name__ == '__main__':
    unittest.main()


class Audit(unittest.TestCase):
    def test_the_audit_writer_reads_the_norm_and_asks_only_what_the_firm_holds(self):
        from core import audit_construction as ac, audit_decisions as ad
        for task in (ac.TASK, ad.WRITING_TASK):
            self.assertIn(norm.RANKINGS, task)
            self.assertIn(norm.DELIVERABLES, task)
            self.assertIn(norm.TEMPORAL, task)
        flat = ' '.join(ac.TASK.split())
        self.assertIn('what legal work was done in the period, which milestones were reached', flat)
        self.assertIn('Never ask the firm for what the tool must research', flat)
        self.assertNotIn('permits a precise scoped limitation', flat)

    def test_the_action_is_printed_once(self):
        from core import audit_decisions as ad
        state = {'package': {'lawyers': [], 'matters': []}, 'strategy': {}, 'development': {'construction_contract': 'editorial-construction-v1', 'candidates': [
            {'name': 'Dario Mora', 'recommendation': 'develop', 'candidacy_state': 'under_documented', 'current_ranking': 'Not ranked',
             'suggested_ranking': 'Category pending', 'category_missing_criterion': 'Falta su contribución individual.', 'recommended_action': 'Obtener ejemplos de su rol técnico.'}]}}
        text = ad.project_letter(state, {'leadership': {'L01': 'Participó en un mandato.'}})['leadership']
        self.assertEqual(text.count('Obtener ejemplos de su rol técnico'), 1)
        self.assertIn('Criterio pendiente: Falta su contribución individual.', text)

    def test_one_leader_written_two_ways_is_one_person(self):
        from core.editorial_case import additional_leaders
        package = {'lawyers': [{'name': 'Ana Ruiz Soto'}], 'matters': [
            {'id': 'm1', 'leadPartner': 'Bruno Lima (Senior Partner)', 'summary': 'Led by Bruno Lima.'},
            {'id': 'm2', 'leadPartner': 'Bruno Lima Vega (Senior Partner, member of the Executive Committee)', 'summary': 'Led by Bruno Lima Vega.'},
            {'id': 'm3', 'leadPartner': 'Carla Vega', 'summary': 'Led by Carla Vega.'}]}
        strategy = {'matters': [{'matter_id': m, 'disposition': 'core'} for m in ('m1', 'm2', 'm3')]}
        leaders = additional_leaders(package, strategy)
        self.assertEqual([(l['name'], l['matter_ids']) for l in leaders], [('Bruno Lima Vega', ['m1', 'm2']), ('Carla Vega', ['m3'])])


class Routing(unittest.TestCase):
    def test_only_what_rewriting_resolves_goes_to_rewriting(self):
        from core.review_graph import observation_route
        self.assertEqual(observation_route({'action_required': 'rewrite', 'resolver': 'drafting'}), 'drafting')
        self.assertEqual(observation_route({'action_required': 'request_information', 'resolver': 'client'}), 'client')
        self.assertEqual(observation_route({'action_required': 'validate', 'resolver': 'client'}), 'client')
        self.assertEqual(observation_route({'action_required': 'research', 'resolver': 'research'}), 'tool')
        self.assertEqual(observation_route({'action_required': 'recalculate', 'resolver': 'analysis'}), 'tool')
        self.assertEqual(observation_route({}), 'drafting')  # a verdict saved before v1.0.134


class CurrentPosition(unittest.TestCase):
    def test_a_verified_lawyer_is_stated_with_the_category_of_the_table(self):
        from core.audit_decisions import decision_heading
        state = {'package': {'lawyers': [{'name': 'Ana Ruiz Soto', 'current_ranking': 'Ranked'}], 'ranking_verification': {'individuals': [
            {'lawyer_name': 'Ana Ruiz Soto', 'status': 'verified_match', 'declared_band': 'Ranked', 'observed_band': 'Band 2'}]}}}
        heading = decision_heading({'name': 'Ana Ruiz Soto', 'recommendation': 'present', 'current_ranking': 'Ranked', 'suggested_ranking': 'Band 2'}, state)
        self.assertIn('Situación actual: Band 2, en la tabla vigente del directorio.', heading)
