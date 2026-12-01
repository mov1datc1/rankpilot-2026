"""v1.0.132: the current ranking is recovered before anything is written about it.

Three faults kept it from arriving: the application's practice label had no table name, a
lawyer was matched only when the full name was identical, and "Ranked" against an observed
category was reported as a discrepancy. With no starting point the strategy proposed a band
of its own. Synthetic names only.
"""
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from core import editorial_strategy
from utils import benchmark_scraper
from utils.benchmark_scraper import table_practice, _get_url_config
from utils.ranking_profiles import VERSION
from utils.ranking_verifier import compare_individual_claim, research_scope, same_person, verify_ranking_claim


def table(practice='Public Law', country='Norland', **changes):
    return {'source': 'chambers', 'source_url': 'https://chambers.com/legal-rankings/example', 'content_sha256': 'a' * 64,
            'parser_version': 'ranking-evidence-v1', 'scraped_at': datetime.now(timezone.utc).isoformat(), 'edition': '2027',
            'observed_practice': practice, 'observed_jurisdiction': country,
            'firms': [{'name': 'Other Legal', 'band': 'Band 1', 'profile_path': '/department/other-9:1'}],
            'individuals': [{'name': 'Ana Ruiz Soto', 'firm': 'Delta Legal', 'band': 'Band 2', 'edition': '2027'},
                            {'name': 'Bruno Lima', 'firm': 'Delta Legal', 'band': 'Senior Statespeople', 'edition': '2027'},
                            {'name': 'Carla Vega', 'firm': 'Other Legal', 'band': 'Band 1', 'edition': '2027'}], **changes}


def individual(name, declared=None, benchmark=None, firm='Delta Legal', practice='Public Law'):
    lawyer = {'name': name, **({'current_ranking': declared} if declared else {})}
    return compare_individual_claim(lawyer, firm, 'Chambers & Partners', practice, 'Norland', 'current', benchmark or table())


class PracticeTable(unittest.TestCase):
    def test_application_labels_have_the_directory_table_name(self):
        self.assertEqual(table_practice('Chambers & Partners', 'Regulatory / Public Law'), 'Public Law')
        self.assertEqual(table_practice('Chambers & Partners', 'Corporate / M&A'), 'Corporate/M&A')
        self.assertEqual(table_practice('Chambers & Partners', 'regulatory /  public law'), 'Public Law')
        self.assertEqual(table_practice('Chambers & Partners', 'Tax'), 'Tax')

    def test_table_names_are_per_directory(self):
        # The Legal 500 keeps "Projects & Infrastructure"; Chambers calls that table "Projects".
        self.assertEqual(table_practice('Chambers & Partners', 'Projects & Infrastructure'), 'Projects')
        self.assertEqual(table_practice('The Legal 500', 'Projects & Infrastructure'), 'Projects & Infrastructure')
        self.assertEqual(table_practice('The Legal 500', 'Technology, Media & Telecommunications'), 'TMT')

    def test_shared_aliases_still_apply(self):
        self.assertEqual(table_practice('Chambers & Partners', 'Labour'), 'Labour & Employment')
        self.assertEqual(table_practice('Chambers & Partners', 'Data Protection & Privacy'), 'Data Protection')

    def test_every_application_label_resolves_or_is_known_to_have_no_table(self):
        labels = ['Banking & Finance', 'Capital Markets', 'Competition / Antitrust', 'Construction', 'Corporate / M&A',
                  'Data Protection & Privacy', 'Dispute Resolution', 'Labour & Employment', 'Energy & Natural Resources',
                  'Environment', 'FinTech', 'Insurance', 'Intellectual Property', 'International Arbitration',
                  'International Trade', 'Investment Funds', 'Life Sciences / Healthcare', 'Private Equity',
                  'Projects & Infrastructure', 'Real Estate', 'Regulatory / Public Law', 'Restructuring & Insolvency',
                  'Shipping & Maritime', 'Tax', 'Technology, Media & Telecommunications', 'White Collar Crime']
        catalogued = {key.split('|')[0].casefold() for key in benchmark_scraper._load_url_map()['chambers'] if '|' in key}
        without = [label for label in labels if table_practice('Chambers & Partners', label).casefold() not in catalogued]
        # Chambers Latin America has no table of its own for these four.
        self.assertEqual(without, ['Construction', 'FinTech', 'Investment Funds', 'Private Equity'])

    def test_the_address_is_found_for_the_application_label(self):
        self.assertIn('public-law-mexico', _get_url_config('Chambers & Partners', 'Regulatory / Public Law', 'Mexico')['url'])

    def test_the_scope_check_accepts_the_table_name(self):
        self.assertEqual(individual('Ana Ruiz Soto', practice='Regulatory / Public Law')['observed_band'], 'Band 2')
        self.assertEqual(individual('Ana Ruiz Soto', practice='Tax')['status'], 'scope_mismatch')


class SamePerson(unittest.TestCase):
    def test_one_surname_more_or_less(self):
        self.assertTrue(same_person('Ana Ruiz', 'Ana Ruiz Soto'))
        self.assertTrue(same_person('Ana Ruiz Soto', 'Ana Ruiz'))
        self.assertTrue(same_person('María José Peña', 'Maria Jose Peña Gil'))
        self.assertTrue(same_person('Pablo T Ruiz Soto', 'Pablo Ruiz Soto'))

    def test_different_people_are_not_joined(self):
        self.assertFalse(same_person('Ana Ruiz', 'Ana Lima'))
        self.assertFalse(same_person('Ana Ruiz Soto', 'Ana Ruiz Vega'))
        self.assertFalse(same_person('Ruiz', 'Ana Ruiz'))
        self.assertFalse(same_person('Luis Ruiz Soto', 'Ana Ruiz Soto'))
        self.assertFalse(same_person('', 'Ana Ruiz'))

    def test_a_shorter_name_is_found_in_its_own_firm(self):
        found = individual('Ana Ruiz', 'Ranked')
        self.assertEqual((found['status'], found['observed_band'], found['observed_name']), ('verified_match', 'Band 2', 'Ana Ruiz Soto'))
        self.assertEqual(found['identity_basis'], 'official_table_same_firm')
        self.assertEqual(found['lawyer_name'], 'Ana Ruiz')

    def test_an_exact_name_needs_no_variant(self):
        found = individual('Ana Ruiz Soto', 'Band 2')
        self.assertEqual(found['status'], 'verified_match')
        self.assertNotIn('identity_basis', found)

    def test_never_across_firms(self):
        self.assertEqual(individual('Carla Vega', 'Ranked')['status'], 'not_found')
        self.assertEqual(individual('Ana Ruiz', 'Ranked', firm='Other Legal')['status'], 'not_found')

    def test_two_possible_colleagues_are_ambiguous(self):
        both = table()
        both['individuals'].append({'name': 'Ana Ruiz Vega', 'firm': 'Delta Legal', 'band': 'Band 3', 'edition': '2027'})
        found = individual('Ana Ruiz', 'Ranked', benchmark=both)
        self.assertEqual(found['status'], 'ambiguous')
        self.assertIsNone(found['observed_band'])
        # The exact name still resolves when a namesake exists.
        self.assertEqual(individual('Ana Ruiz Vega', 'Ranked', benchmark=both)['observed_band'], 'Band 3')

    def test_a_lawyer_declared_unranked_and_absent_stays_not_found(self):
        self.assertEqual(individual('Dario Mora', 'Not ranked')['status'], 'not_found')


class DeclaredRanked(unittest.TestCase):
    def test_ranked_and_an_observed_category_is_a_confirmation(self):
        found = individual('Bruno Lima', 'Ranked')
        self.assertEqual((found['status'], found['observed_band']), ('verified_match', 'Senior Statespeople'))

    def test_a_different_declared_band_is_still_a_discrepancy(self):
        self.assertEqual(individual('Ana Ruiz Soto', 'Band 1')['status'], 'verified_mismatch')

    def test_declared_unranked_and_listed_is_still_a_discrepancy(self):
        self.assertEqual(individual('Ana Ruiz Soto', 'Not ranked')['status'], 'verified_mismatch')


class Research(unittest.TestCase):
    package = {'firm_name': 'Delta Legal', 'directory': 'Chambers & Partners', 'practice_area': 'Regulatory / Public Law',
               'jurisdiction': 'Mexico', 'current_band': 'Unranked', 'ranking_edition': 'current',
               'lawyers': [{'name': 'Ana Ruiz', 'current_ranking': 'Ranked'}, {'name': 'Dario Mora', 'current_ranking': 'Not ranked'}]}

    def verify(self, benchmark, package=None):
        with patch('utils.ranking_verifier.scrape_rankings', return_value=benchmark), \
                patch('utils.ranking_profiles.research_profiles', return_value={'version': VERSION, 'profiles': []}) as profiles:
            return verify_ranking_claim(package or self.package), profiles

    def test_the_lawyer_is_recovered_although_the_firm_is_not_in_the_table(self):
        result, profiles = self.verify(table(country='Mexico'))
        self.assertEqual(result['status'], 'not_found')
        self.assertTrue(result['table_scope_verified'])
        people = {p['lawyer_name']: (p['status'], p['observed_band']) for p in result['individuals']}
        self.assertEqual(people, {'Ana Ruiz': ('verified_match', 'Band 2'), 'Dario Mora': ('not_found', None)})
        self.assertNotIn('unavailable_reason', result)

    def test_no_table_is_told_apart_from_a_source_that_did_not_answer(self):
        result, _ = self.verify(None)
        self.assertEqual((result['status'], result['unavailable_reason']), ('unavailable', 'source_unreachable'))
        result, _ = self.verify(None, {**self.package, 'practice_area': 'FinTech'})
        self.assertEqual((result['status'], result['unavailable_reason']), ('unavailable', 'no_catalogued_table'))

    def test_a_snapshot_of_the_earlier_matching_is_not_reused(self):
        import hashlib, json
        fields = {k: self.package.get(k) for k in ('firm_name', 'directory', 'practice_area', 'ranking_jurisdiction', 'jurisdiction', 'current_band', 'ranking_edition')}
        fields['lawyers'] = [{k: l.get(k) for k in ('name', 'fullName', 'current_ranking', 'currentRanking', 'url')} for l in self.package['lawyers']]
        earlier = hashlib.sha256(json.dumps(fields, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertNotEqual(earlier, research_scope(self.package))


class StartingPoint(unittest.TestCase):
    def plan(self, category, name='Ana Ruiz'):
        return {'candidates': [{'name': name, 'recommendation': 'present', 'suggested_ranking': category, 'category_rationale': 'Leads the mandates.'}]}

    def package(self, declared='Ranked', observed=None, status='verified_match'):
        rows = [{'lawyer_name': 'Ana Ruiz', 'status': status, 'observed_band': observed}] if observed or status != 'verified_match' else []
        return {'lawyers': [{'name': 'Ana Ruiz', **({'current_ranking': declared} if declared else {})}], 'ranking_verification': {'individuals': rows}}

    def decide(self, category, **facts):
        return editorial_strategy.apply_candidacy(self.plan(category), self.package(**facts))['candidates'][0]

    def test_never_below_the_position_read_in_the_table(self):
        decided = self.decide('Band 4', observed='Band 2')
        self.assertEqual(decided['suggested_ranking'], 'Band 2')
        self.assertIn('official table', decided['category_rationale'])
        self.assertIn('Leads the mandates.', decided['category_rationale'])

    def test_a_promotion_above_the_current_position_is_kept(self):
        self.assertEqual(self.decide('Band 1', observed='Band 2')['suggested_ranking'], 'Band 1')
        self.assertEqual(self.decide('Band 2', observed='Band 2')['suggested_ranking'], 'Band 2')

    def test_the_table_prevails_over_a_generic_declaration_and_over_none(self):
        self.assertEqual(self.decide('Entry-band candidate', observed='Senior Statespeople')['suggested_ranking'], 'Senior Statespeople')
        self.assertEqual(self.decide('Band 4', declared=None, observed='Band 3')['suggested_ranking'], 'Band 3')
        self.assertEqual(self.decide('Band 4', declared='Not ranked', observed='Band 3')['suggested_ranking'], 'Band 3')

    def test_declared_ranked_without_a_recovered_category_gets_no_concrete_band(self):
        for status in ('not_found', 'unavailable'):
            with self.subTest(status=status):
                decided = self.decide('Band 4', status=status)
                self.assertEqual(decided['suggested_ranking'], 'Category pending')
                self.assertIn('no se pudo recuperar', decided['category_missing_criterion'])
                # Recovering a public ranking is the tool's research, never a question for the firm.
                self.assertIn('investigación de Rankings Decoded', decided['recommended_action'])
                self.assertNotIn('Confirmar con la firma', decided['recommended_action'])
        self.assertEqual(self.decide('Band 1', status='not_found')['suggested_ranking'], 'Category pending')

    def test_a_generic_ranked_becomes_the_category_read_in_the_table(self):
        decided = self.decide('Ranked', observed='Band 2')
        self.assertEqual(decided['suggested_ranking'], 'Band 2')
        self.assertIn('official table', decided['category_rationale'])

    def test_declared_ranked_and_a_declared_position_is_left_alone(self):
        self.assertEqual(self.decide('Ranked', status='unavailable')['suggested_ranking'], 'Ranked')
        self.assertEqual(self.decide('Senior Statespeople', status='not_found')['suggested_ranking'], 'Senior Statespeople')

    def test_a_declared_band_is_the_starting_point_when_nothing_was_read(self):
        self.assertEqual(self.decide('Band 4', declared='Band 2', status='not_found')['suggested_ranking'], 'Band 2')

    def test_a_lawyer_not_ranked_keeps_the_proposed_category(self):
        self.assertEqual(self.decide('Band 4', declared='Not ranked', status='not_found')['suggested_ranking'], 'Band 4')
        self.assertEqual(self.decide('Entry-band candidate', declared=None, status='not_found')['suggested_ranking'], 'Entry-band candidate')


if __name__ == '__main__':
    unittest.main()
