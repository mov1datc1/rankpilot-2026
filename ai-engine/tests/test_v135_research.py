"""v1.0.135: the research uses what it retrieves (norm: research before asking; information
retrieved and not used is a critical error). Synthetic people, firms and countries only."""
import json
import unittest

from utils.ranking_profiles import firm_roster, parse_profile, person_record
from utils.ranking_verifier import direct_competitors, market_context


def document(person, colleagues=()):
    state = {'a': {'b': person}, 'b': {'b': list(colleagues)}}
    return '<script type="application/json">' + json.dumps(state) + '</script>'


PERSON = {'fullName': 'Dario Mora Rey', 'organisationName': 'Delta Legal', 'personOrganisationId': 9, 'latestPublication': {'id': 3, 'year': 2027},
          'rankedYearsCount': 12, 'rankedHistory': [{'year': y, 'groupName': 'Latin America'} for y in range(2016, 2028)],
          'rankings': [{'practiceAreaName': 'Tax', 'locationName': 'Norland', 'rankDescription': 'Senior Statespeople', 'rankedYearsCount': 12,
                        'isDepartmentRanked': True, 'publicationTypeName': 'Latin America'}]}
COLLEAGUES = [{'displayName': 'Ana Ruiz Soto', 'practiceAreaName': 'Public Law', 'locationName': 'Norland', 'isRanked': True, 'isDepartmentHead': False, 'ranks': [{'rankDescription': 'Band 2'}]},
              {'displayName': 'Bruno Lima Vega', 'practiceAreaName': 'Dispute Resolution', 'locationName': 'Norland', 'isRanked': True, 'isDepartmentHead': True, 'ranks': [{'rankName': 'Band 1'}]},
              {'displayName': 'Carla Vega', 'practiceAreaName': 'Tax', 'locationName': 'Norland', 'isRanked': False, 'ranks': []}]


class Profiles(unittest.TestCase):
    def test_the_profile_keeps_every_ranking_and_the_years(self):
        record = person_record(PERSON)
        self.assertEqual((record['years_ranked'], record['first_year'], record['last_year']), (12, 2016, 2027))
        self.assertEqual(record['rankings'], [{'practice': 'Tax', 'jurisdiction': 'Norland', 'category': 'Senior Statespeople', 'years_ranked': 12, 'department_ranked': True, 'guide': 'Latin America'}])

    def test_the_roster_lists_only_ranked_colleagues(self):
        roster = firm_roster([PERSON, COLLEAGUES, None])
        self.assertEqual([(r['name'], r['practice'], r['category'], r['department_head']) for r in roster],
                         [('Ana Ruiz Soto', 'Public Law', 'Band 2', False), ('Bruno Lima Vega', 'Dispute Resolution', 'Band 1', True)])

    def test_a_senior_lawyer_ranked_elsewhere_is_not_unresolved(self):
        subject = {'kind': 'individual', 'name': 'Dario Mora', 'firm': 'Delta Legal', 'identity_basis': 'source_supplied_official_profile'}
        result = parse_profile(document(PERSON, COLLEAGUES), 'https://chambers.com/lawyer/x', subject, 'Public Law', 'Norland', 'current')
        self.assertEqual(result['status'], 'ranked_in_other_practice')
        self.assertEqual(result['person']['rankings'][0]['category'], 'Senior Statespeople')
        self.assertEqual(len(result['firm_roster']), 2)
        self.assertEqual(result['observed_name'], 'Dario Mora Rey')


class Market(unittest.TestCase):
    FIRMS = [{'name': 'Alpha', 'band': 'Band 1', 'profile_path': '/department/a'}, {'name': 'Beta', 'band': 'Band 2', 'profile_path': '/department/b'},
             {'name': 'Gamma', 'band': 'Band 3', 'profile_path': '/department/c'}, {'name': 'Kappa', 'band': 'Band 3', 'profile_path': '/department/k'}]

    def test_a_newcomer_is_compared_with_the_entry_band_and_the_band_above(self):
        chosen = direct_competitors(None, self.FIRMS)
        self.assertEqual([(f['name'], f['comparison']) for f in chosen], [('Gamma', 'entry band'), ('Kappa', 'entry band'), ('Beta', 'band above')])

    def test_a_ranked_firm_is_compared_with_its_band_and_the_band_above(self):
        own = {'name': 'Kappa', 'band': 'Band 3'}
        chosen = direct_competitors(own, [f for f in self.FIRMS if f['name'] != 'Kappa'])
        self.assertEqual([(f['name'], f['comparison']) for f in chosen], [('Gamma', 'same band'), ('Beta', 'band above')])

    def test_the_whole_table_reaches_the_analysis(self):
        benchmark = {'firms': self.FIRMS, 'structure': {'individual_categories': ['Band 1', 'Band 2', 'Associates to watch']}, 'editorial_summary': 'A market overview.',
                     'individuals': [{'name': 'Ana Ruiz Soto', 'firm': 'Delta Legal', 'band': 'Band 2', 'years_ranked': 19},
                                     {'name': 'Eva Sol', 'firm': 'Alpha', 'band': 'Associates to watch', 'years_ranked': 1}]}
        context = market_context({'status': 'not_found', 'firm_name': 'Delta Legal', 'table_scope_verified': True}, benchmark)
        self.assertEqual(context['status'], 'table_and_universe')
        self.assertFalse(context['firm_in_table'])
        self.assertEqual(context['individual_categories'], ['Band 1', 'Band 2', 'Associates to watch'])
        self.assertEqual(context['own_lawyers_in_table'], [{'name': 'Ana Ruiz Soto', 'years_ranked': 19, 'category': 'Band 2'}])
        self.assertEqual(context['market_overview'], 'A market overview.')
        self.assertEqual(context['limitations'], [])
        self.assertEqual([c.get('comparison') for c in context['competitors']], [None, 'band above', 'entry band', 'entry band'])


if __name__ == '__main__':
    unittest.main()


class Consumers(unittest.TestCase):
    RESEARCH = {'individuals': [
        {'lawyer_name': 'Ana Ruiz Soto', 'status': 'verified_match', 'observed_band': 'Band 2', 'years_ranked': 19, 'ranked_since': 2009},
        {'lawyer_name': 'Dario Mora', 'status': 'not_found', 'other_rankings': [{'practice': 'Tax', 'jurisdiction': 'Norland', 'category': 'Senior Statespeople', 'years_ranked': 12}]}],
        'firm_roster': [{'name': 'Bruno Lima Vega', 'practice': 'Dispute Resolution', 'jurisdiction': 'Norland', 'category': 'Band 1', 'department_head': False}],
        'market_context': {'status': 'table_and_universe', 'firm_in_table': False, 'firm_bands': [{'band': 'Band 1', 'firms': ['Alpha']}],
                           'competitors': [{'name': 'Alpha', 'band': 'Band 1', 'comparison': 'entry band', 'analysis': 'vertical'}], 'individual_categories': ['Band 1', 'Associates to watch'],
                           'individuals': [{'category': 'Band 1', 'lawyers': [{'name': 'X'}, {'name': 'Y'}]}], 'own_lawyers_in_table': [{'name': 'Ana Ruiz Soto', 'category': 'Band 2', 'years_ranked': 19}],
                           'source': {'guide': 'Latin America', 'edition': '2027', 'observed_practice': 'Public Law', 'observed_jurisdiction': 'Norland'}}}
    PACKAGE = {'firm_name': 'Delta Legal', 'matters': [{'id': 'm1', 'client': 'Omega Retail', 'leadPartner': 'Bruno Lima (Partner)', 'summary': 'Led by Bruno Lima.'},
                                                       {'id': 'm2', 'client': 'Delta Bank', 'leadPartner': 'Bruno Vega Lima', 'summary': 'Bruno Vega Lima led.'}],
               'lawyers': [{'name': 'Ana Ruiz Soto', 'current_ranking': 'Ranked'}, {'name': 'Dario Mora', 'current_ranking': 'Not ranked'}], 'ranking_verification': RESEARCH}

    def test_the_fact_sheet_carries_the_research(self):
        from core import fact_sheet
        sheet = fact_sheet.build(self.PACKAGE)
        lawyers = {l['name']: l for l in sheet['lawyers']}
        self.assertEqual((lawyers['Ana Ruiz Soto']['years_ranked'], lawyers['Ana Ruiz Soto']['ranked_since']), (19, 2009))
        self.assertEqual(lawyers['Dario Mora']['other_rankings'][0]['category'], 'Senior Statespeople')
        market = sheet['case']['market']
        self.assertEqual(market['individual_categories'], ['Band 1', 'Associates to watch'])
        self.assertEqual(market['ranked_lawyers'], [{'category': 'Band 1', 'count': 2}])
        self.assertEqual(market['direct_competitors'], [{'name': 'Alpha', 'band': 'Band 1', 'comparison': 'entry band', 'analysis': 'vertical'}])
        self.assertEqual(market['table'], 'Latin America 2027 Public Law Norland')
        self.assertEqual(sheet['case']['firm_roster_official'], [{'name': 'Bruno Lima Vega', 'practice': 'Dispute Resolution', 'category': 'Band 1'}])
        self.assertIn('none of\nthem is ever asked of the firm', fact_sheet.RULE)

    def test_the_position_states_years_and_other_practices(self):
        from core.audit_decisions import decision_heading
        state = {'package': self.PACKAGE}
        ranked = decision_heading({'name': 'Ana Ruiz Soto', 'recommendation': 'present', 'suggested_ranking': 'Band 2'}, state)
        self.assertIn('Situación actual: Band 2, en la tabla vigente del directorio (19 años en el directorio, desde 2009).', ranked)
        other = decision_heading({'name': 'Dario Mora', 'recommendation': 'develop', 'suggested_ranking': 'Category pending'}, state)
        self.assertIn('sin ranking en esta práctica', other)
        self.assertIn('en el directorio figura como Senior Statespeople en Tax (Norland), 12 años en el directorio', other)

    def test_the_official_roster_identifies_a_leader_written_two_ways(self):
        from core.editorial_case import additional_leaders
        strategy = {'matters': [{'matter_id': 'm1', 'disposition': 'core'}, {'matter_id': 'm2', 'disposition': 'core'}]}
        leaders = additional_leaders(self.PACKAGE, strategy)
        self.assertEqual(len(leaders), 1)
        self.assertEqual(leaders[0]['matter_ids'], ['m1', 'm2'])
        self.assertEqual(leaders[0]['official_rankings'], [{'practice': 'Dispute Resolution', 'jurisdiction': 'Norland', 'category': 'Band 1'}])


class Checks(unittest.TestCase):
    def test_a_list_after_the_team_is_the_team_s_work(self):
        from core.fact_check import team_acts
        matter = {'summary': 'Delta Legal acted as counsel.\n\nThe team:\n\nAnalysed regulatory actions and omissions,\nAssessed their compatibility with constitutional law,\nAnd supported the account of State responsibility.'}
        acts = team_acts(matter)
        self.assertEqual(len(acts), 1)
        self.assertIn('The team: Analysed regulatory actions and omissions, Assessed their compatibility', acts[0])

    def test_the_category_of_a_table_is_never_asked_of_the_firm(self):
        from core.fact_check import CATEGORY_QUESTION
        self.assertTrue(CATEGORY_QUESTION.search('confirmar además la categoría individual aplicable a asociados en esta tabla'))
        self.assertTrue(CATEGORY_QUESTION.search('Confirm which individual category applies to associates'))
        self.assertFalse(CATEGORY_QUESTION.search('Obtener ejemplos de su rol técnico autónomo y contacto con clientes'))
        from core import fact_check
        package = {'matters': [], 'lawyers': [], 'ranking_verification': {'market_context': {'individual_categories': ['Band 1', 'Associates to watch']}}}
        found = fact_check.audit_findings(package, {'candidates': []}, [('next_actions/N01', 'Confirmar la categoría individual aplicable a asociados en esta tabla.', None)])
        self.assertEqual([f['family'] for f in found], ['ranking'])
        self.assertIn('Associates to watch', found[0]['fault'])

    def test_form_voice_is_not_submission_prose(self):
        from core.editorial_development import submission_voice_paths
        self.assertEqual(submission_voice_paths({'matters': [{'text': 'The matter was recorded as cross-border, with an arbitration filed at the SCC.'}]}), ['matters/0/text'])
        self.assertEqual(submission_voice_paths({'matters': [{'text': 'Delta Legal advised on a cross-border arbitration.'}]}), [])
