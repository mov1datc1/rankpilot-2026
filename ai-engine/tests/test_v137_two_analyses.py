"""v1.0.137, step 5: horizontal and vertical benchmarking, and years of recognition.

The editorial owner's review of a real delivery (4 Dec 2026, point 7):
- the competitive analysis distinguishes the firms of the firm's own band (what differentiates
  the practice from its direct competitors) from the firms of the band it is a candidate for
  (whether the evidence supports that candidacy);
- a specialisation that a higher-band firm offers and the practice does not is not by itself a
  weakness: equivalence in sophistication, complexity, commercial relevance and institutional
  depth is assessed, never identity of services;
- total years of recognition in the directory are not years in a specific band, which can be
  stated only with historical evidence.

Offline contracts with synthetic firms and people. They make no claim about the quality of a
real generation.
"""
import json
import unittest

from core import audit_construction as audit, audit_contract as contract, fact_check, fact_sheet, finale
from core.ranking_wording import directory_record
from test_audit_construction import AuditConstructionTests, Provider
from utils import ranking_profiles
from utils.ranking_verifier import recognition_years

RECOGNITION = {'years_ranked': 12, 'first_year': 2016, 'last_year': 2027, 'continuous': True, 'band_of_each_year': 'not_published'}
RESEARCH = {'firm_name': 'Delta Legal', 'market_context': {'status': 'table_and_universe',
    'source': {'guide': 'Guide', 'edition': '2027', 'observed_practice': 'Tax', 'observed_jurisdiction': 'Norland'},
    'firm_bands': [{'band': 'Band 1', 'firms': ['Alpha']}, {'band': 'Band 2', 'firms': ['Delta Legal', 'Beta', 'Gamma']}],
    'competitors': [{'name': 'Beta', 'band': 'Band 2', 'comparison': 'same band', 'recognition': RECOGNITION},
                    {'name': 'Gamma', 'band': 'Band 2', 'comparison': 'same band'},
                    {'name': 'Alpha', 'band': 'Band 1', 'comparison': 'band above', 'recognition': {**RECOGNITION, 'years_ranked': 5, 'first_year': 2020, 'continuous': False}}],
    'individual_categories': ['Band 1', 'Band 2'],
    'individuals': [{'category': 'Band 1', 'lawyers': [{'name': 'Carla Vega', 'firm': 'Alpha', 'years_ranked': 15}, {'name': 'Dario Mora', 'firm': 'Beta SC'}]},
                    {'category': 'Band 2', 'lawyers': [{'name': 'Ana Ruiz Soto', 'firm': 'Delta Legal', 'years_ranked': 12}, {'name': 'Eva Sol', 'firm': 'Alpha'}]}],
    'own_lawyers_in_table': [{'name': 'Ana Ruiz Soto', 'category': 'Band 2', 'years_ranked': 12}],
    'firm_in_table': True, 'firm_band': 'Band 2', 'firm_recognition': RECOGNITION, 'band_history': 'not_published'},
    'profile_research': {'profiles': [
        {'subject': {'kind': 'competitor', 'name': 'Beta'}, 'status': 'retrieved', 'commentary': 'Noted for transfer pricing disputes.'},
        {'subject': {'kind': 'competitor', 'name': 'Alpha'}, 'status': 'retrieved', 'commentary': 'Leading constitutional tax litigation team.'},
        {'subject': {'kind': 'competitor', 'name': 'Gamma'}, 'status': 'retrieved', 'commentary': 'Municipal taxation.'}]}}
STATE = {'package': {'firm_name': 'Delta Legal', 'practice_area': 'Tax'}, 'ranking_verification': RESEARCH}


def document(*bodies):
    return '<script type="application/json">' + json.dumps({str(i): {'b': body} for i, body in enumerate(bodies)}) + '</script>'


class TheResearchReadsTheYearsItDownloads(unittest.TestCase):
    DEPARTMENT = {'organisationParentName': 'Alpha', 'departmentProfileUrl': '/department/a', 'practiceAreaName': 'Tax', 'locationName': 'Norland',
                  'latestPublication': {'id': 3, 'year': 2027}, 'ranks': [{'rankName': 'Band 1'}],
                  'rankedYears': [{'year': year} for year in (2020, 2021, 2023, 2026, 2027)]}

    def test_a_department_profile_keeps_its_years_of_recognition(self):
        self.assertEqual(ranking_profiles.VERSION, 'official-profile-evidence-v3')
        result = ranking_profiles.parse_profile(document(self.DEPARTMENT), 'https://chambers.com/department/a',
                                                {'kind': 'competitor', 'name': 'Alpha'}, 'Tax', 'Norland', 'current')
        self.assertEqual(result['observed_band'], 'Band 1')
        self.assertEqual(result['recognition'], {'years_ranked': 5, 'first_year': 2020, 'last_year': 2027, 'continuous': False,
                                                 'band_of_each_year': 'not_published'})

    def test_a_profile_without_years_states_none(self):
        result = ranking_profiles.parse_profile(document({**self.DEPARTMENT, 'rankedYears': []}), 'https://chambers.com/department/a',
                                                {'kind': 'competitor', 'name': 'Alpha'}, 'Tax', 'Norland', 'current')
        self.assertNotIn('recognition', result)

    def test_the_years_of_a_lawyer_are_continuous_only_within_one_guide(self):
        person = {'fullName': 'Ana Ruiz Soto', 'organisationName': 'Delta Legal', 'rankedYearsCount': 3,
                  'rankedHistory': [{'year': year, 'groupId': 9} for year in (2025, 2026, 2027)], 'rankings': []}
        self.assertTrue(ranking_profiles.person_record(person)['continuous'])
        self.assertFalse(ranking_profiles.person_record({**person, 'rankedHistory': [{'year': 2024, 'groupId': 9}, {'year': 2027, 'groupId': 9}]})['continuous'])
        mixed = ranking_profiles.person_record({**person, 'rankedHistory': [{'year': 2026, 'groupId': 9}, {'year': 2027, 'groupId': 2}]})
        self.assertNotIn('continuous', mixed)
        self.assertEqual(mixed['band_of_each_year'], 'not_published')

    def test_the_years_reach_the_market_context(self):
        result = {'firm_name': 'Delta Legal', 'individuals': [], 'market_context': {'competitors': [{'name': 'Alpha', 'band': 'Band 1'}, {'name': 'Beta', 'band': 'Band 2'}]},
                  'profile_research': {'profiles': [{'subject': {'kind': 'competitor', 'name': 'Alpha'}, 'recognition': RECOGNITION},
                                                    {'subject': {'kind': 'firm', 'name': 'Delta Legal'}, 'recognition': {**RECOGNITION, 'years_ranked': 3}},
                                                    {'subject': {'kind': 'individual', 'name': 'Alpha'}, 'person': {}}]}}
        context = recognition_years(result)['market_context']
        self.assertEqual(context['competitors'][0]['recognition'], RECOGNITION)
        self.assertNotIn('recognition', context['competitors'][1])
        self.assertEqual(context['firm_recognition']['years_ranked'], 3)
        self.assertEqual(context['band_history'], 'not_published')


class TheApplicationPrintsYearsOfRecognition(unittest.TestCase):
    def test_years_are_printed_as_years_in_the_directory(self):
        text = '\n'.join(contract.table_lines(STATE))
        self.assertIn('Delta Legal figura en Band 2 de esta tabla (en el directorio desde 2016, 12 ediciones consecutivas).', text)
        self.assertIn('Beta (Band 2, en el directorio desde 2016, 12 ediciones consecutivas, 1 abogado clasificado: Band 1)', text)
        self.assertIn('Alpha (Band 1, en el directorio desde 2020, 5 ediciones, 2 abogados clasificados: Band 1, Band 2)', text)
        self.assertIn('Delta Legal: 1 abogado clasificado: Band 2.', text)
        self.assertIn(contract.BAND_HISTORY, text)
        self.assertIn('no la banda de cada año', contract.BAND_HISTORY)

    def test_the_register_is_not_counted_as_prose_of_the_audit(self):
        """The executive limit was set before these facts were printed: it grows by their words."""
        added = contract.register_words(STATE)
        self.assertGreater(added, 60)
        self.assertEqual(audit.word_limit(STATE), audit.WORD_LIMIT + 60 * 3 + added)
        self.assertEqual(contract.register_words({'package': {}}), 0)
        bare = {**STATE, 'ranking_verification': {**RESEARCH, 'market_context': {'status': 'unavailable'}}}
        self.assertEqual(contract.register_words(bare), 0)

    def test_the_direct_competitors_come_before_the_benchmarks(self):
        line = next(l for l in contract.table_lines(STATE) if l.startswith('Firmas de comparación.'))
        self.assertLess(line.index('Competidores directos, misma banda: Beta'), line.index('Referencias de la candidatura, banda inmediatamente superior: Alpha'))

    def test_a_lawyer_s_years_say_whether_they_are_uninterrupted(self):
        state = {'package': {'ranking_verification': {'individuals': [
            {'lawyer_name': 'Ana Ruiz Soto', 'status': 'verified_match', 'years_ranked': 12, 'ranked_since': 2016, 'ranked_continuously': True}]}}}
        self.assertEqual(directory_record(state, 'Ana Ruiz Soto'), '12 años en el directorio, desde 2016, sin interrupción')

    def test_the_fact_sheet_labels_the_years_and_the_analysis(self):
        market = fact_sheet.market_facts({'ranking_verification': RESEARCH})['market']
        self.assertEqual(market['direct_competitors'][0], {'name': 'Beta', 'band': 'Band 2', 'comparison': 'same band', 'analysis': 'horizontal',
                                                           'years_ranked': 12, 'ranked_since': 2016})
        self.assertEqual(market['direct_competitors'][2]['analysis'], 'vertical')
        self.assertEqual((market['band_history'], market['firm_years_ranked'], market['firm_ranked_since']), ('not_published', 12, 2016))
        self.assertIn('band_history: not_published', fact_sheet.RULE)
        self.assertIn('never for identity of services', fact_sheet.RULE)


class EveryCheckReadsEverySlot(unittest.TestCase):
    def test_the_slots_arrive_as_a_generator_and_every_check_still_runs(self):
        """A regression of v1.0.134: the first check exhausted the generator of slots and the
        others (here, internal vocabulary and a tenure in a band) never ran on a real Audit."""
        slots = (item for item in [('competitive_position/standing', 'Mantiene Band 2 desde hace 12 años.', None),
                                   ('gaps/0/gap', 'Tras una consulta acotada no hay más datos.', None)])
        found = fact_check.audit_findings({'matters': []}, {}, slots)
        self.assertEqual(sorted((f['family'], f['path']) for f in found), [('log', 'gaps/0/gap'), ('ranking', 'competitive_position/standing')])


class ATenureInABandIsNotStated(unittest.TestCase):
    STATED = ('Mantiene Senior Statespeople desde hace 15 años.', 'Figura en Band 3 desde 2018 (9 años).', 'Lleva 7 años en Band 1.',
              'Clasificada en Band 3 durante más de 10 años.', 'Está en la categoría Up and Coming (3 años).', 'Reconocida desde 2018 en Band 1.')
    NOT_STATED = ('Suma 9 años en el directorio y figura en Band 3.', 'Band 3 en la tabla vigente; en el directorio desde 2018.',
                  'Figura en Band 3 y el directorio la reconoce desde 2018.', 'Según la firma, está en Band 3 desde 2019.',
                  'El asunto concluyó en 2025 tras 3 años de litigio.', 'Tres abogados clasificados: Band 1, Band 2 y Band 4.')

    def test_a_band_tied_to_a_duration_is_found(self):
        for text in self.STATED:
            self.assertTrue(fact_check.band_tenure(text), text)

    def test_years_in_the_directory_are_not(self):
        for text in self.NOT_STATED:
            self.assertEqual(fact_check.band_tenure(text), [], text)

    def test_the_audit_finding_names_the_slot_and_the_rule(self):
        found = fact_check.audit_findings({'matters': []}, {}, [('leadership/L01/argument', 'Ana Ruiz Soto mantiene Band 2 desde hace 12 años.', 'Ana Ruiz Soto'),
                                                                ('competitive_position/standing', 'Doce años en el directorio.', None)])
        self.assertEqual([(f['family'], f['path']) for f in found], [('ranking', 'leadership/L01/argument')])
        self.assertIn('no la banda de cada año', found[0]['fault'])


class TwoAnalysesTwoQuestions(unittest.TestCase):
    def build(self, research=RESEARCH, **provider):
        state = {**AuditConstructionTests().fixture(), 'ranking_verification': research}
        calls = Provider(**provider)
        return state, calls, audit.write(state, calls)

    def test_each_comparison_firm_has_its_analysis(self):
        slots = contract.contrast_slots(STATE)
        self.assertEqual([(s['name'], s['analysis']) for s in slots.values()], [('Beta', 'horizontal'), ('Alpha', 'vertical'), ('Gamma', 'horizontal')])
        self.assertEqual(list(contract.analysis_slots({'contrasts': slots}, 'vertical')), ['K02'])
        # A slot saved before the two analyses is read from its comparison label.
        legacy = {'K01': {'name': 'Alpha', 'band': 'Band 1', 'comparison': 'banda inmediatamente superior'}, 'K02': {'name': 'Beta', 'band': 'Band 2', 'comparison': 'misma banda'}}
        self.assertEqual(list(contract.analysis_slots({'contrasts': legacy}, 'vertical')), ['K01'])
        self.assertEqual(contract.ANALYSIS['entry band'], 'vertical')

    def test_the_writer_answers_a_different_question_for_each_analysis(self):
        state, provider, result = self.build()
        schema = audit.letter_schema(audit.slots(state)).model_json_schema()
        text = json.dumps(schema)
        block = result['audit_build']['content']['competitive_position']
        self.assertEqual(set(block), {'standing', 'horizontal', 'vertical'})
        self.assertEqual(set(block['horizontal']), {'peers', 'differentiation'})
        self.assertEqual(set(block['horizontal']['peers']), {'K01', 'K03'})
        self.assertEqual(set(block['vertical']), {'benchmarks', 'equivalence', 'candidacy'})
        self.assertEqual(set(block['vertical']['benchmarks']), {'K02'})
        self.assertEqual(list(block['vertical']['equivalence']), [key for key, _ in contract.DIMENSIONS])
        self.assertIn('what differentiates THIS practice from it', text)
        self.assertIn('an equivalent level, even in a different service', text)
        self.assertIn('A service this practice does not offer is not a weakness', text)
        self.assertNotIn('shows or lacks on it', text + audit.TASK)
        self.assertIn('never identity of the services offered', audit.TASK)
        self.assertEqual(provider.calls[0][2]['analyses_printed_by_the_application'].keys(), {'horizontal', 'vertical'})

    def test_the_application_prints_what_each_analysis_asks(self):
        _, _, result = self.build(slot_text={'competitive_position/vertical/equivalence/complexity/assessment': 'Dos foros y tres regímenes en el mandato de Omega Retail.',
                                             'competitive_position/vertical/candidacy': 'La evidencia sostiene la candidatura en tres dimensiones.'})
        text = result['letter']['competitive_position']
        horizontal = text.index('— Análisis horizontal — firmas de la misma banda (Band 2): qué diferencia a la práctica de sus competidores directos.')
        vertical = text.index('— Análisis vertical — firmas de la banda inmediatamente superior (Band 1): si la evidencia de este expediente sostiene una candidatura a esa banda.')
        self.assertLess(horizontal, text.index('— Beta (Band 2, misma banda): '))
        self.assertLess(text.index('— Gamma (Band 2, misma banda): '), vertical)
        self.assertLess(vertical, text.index('— Alpha (Band 1, banda inmediatamente superior): '))
        self.assertIn('no la identidad de los servicios prestados', text)
        self.assertIn('— Complejidad (la evidencia la sostiene): Dos foros y tres regímenes en el mandato de Omega Retail.', text)
        self.assertTrue(text.rstrip().endswith('La evidencia sostiene la candidatura en tres dimensiones.'))
        # What the application prints is a register, not executive prose.
        self.assertEqual(audit.analytical_words({'x': '— ' + contract.analysis_headings(audit.slots(self.build()[0]))['vertical']}), 0)

    def test_a_firm_outside_the_table_has_benchmarks_and_no_direct_competitors(self):
        context = {**RESEARCH['market_context'], 'firm_in_table': False, 'firm_band': None,
                   'competitors': [{'name': 'Beta', 'band': 'Band 2', 'comparison': 'entry band'}, {'name': 'Alpha', 'band': 'Band 1', 'comparison': 'band above'}]}
        profiles = {'profiles': [p for p in RESEARCH['profile_research']['profiles'] if p['subject']['name'] != 'Gamma']}
        _, _, result = self.build(research={**RESEARCH, 'market_context': context, 'profile_research': profiles})
        block = result['audit_build']['content']['competitive_position']
        self.assertNotIn('horizontal', block)
        self.assertEqual(set(block['vertical']['benchmarks']), {'K01', 'K02'})
        self.assertIn('sostiene una candidatura a entrar en la tabla', result['letter']['competitive_position'])

    def test_without_retrieved_commentary_there_is_one_conclusion(self):
        _, _, result = self.build(research={**RESEARCH, 'profile_research': {'profiles': []}})
        self.assertEqual(set(result['audit_build']['content']['competitive_position']), {'standing', 'conclusion'})

    def test_an_audit_written_before_is_still_printed(self):
        state = {**AuditConstructionTests().fixture(), 'ranking_verification': RESEARCH}
        plan = audit.slots(state)
        old = {'competitive_position': {'standing': 'Posición.', 'contrasts': {'K01': 'Contraste con Beta.'}, 'conclusion': 'Conclusión.'}}
        text = contract.render_competitive(state, plan, old)
        self.assertIn('— Beta (Band 2, misma banda): Contraste con Beta.', text)
        self.assertNotIn('Análisis horizontal', text)
        self.assertTrue(text.endswith('Conclusión.'))

    def test_every_new_text_is_a_slot_that_can_be_corrected(self):
        state, _, result = self.build()
        content = result['audit_build']['content']
        paths = [path for path, _, _ in audit.slot_texts(audit.slots(state), content)]
        for wanted in ('competitive_position/horizontal/peers/K01', 'competitive_position/horizontal/differentiation',
                       'competitive_position/vertical/benchmarks/K02', 'competitive_position/vertical/equivalence/institutional_depth/assessment',
                       'competitive_position/vertical/candidacy'):
            self.assertIn(wanted, paths)
        audit._set(content, 'competitive_position/vertical/equivalence/institutional_depth/assessment', 'Corregido.')
        self.assertEqual(content['competitive_position']['vertical']['equivalence']['institutional_depth']['assessment'], 'Corregido.')

    def test_a_tenure_in_a_band_written_by_the_audit_is_corrected(self):
        state, provider, result = self.build(slot_text={'competitive_position/standing': 'Ana Ruiz Soto mantiene Band 2 desde hace 12 años.'})
        self.assertIn('competitive_position/standing', result['audit_review']['repaired_slots'])
        self.assertNotIn('desde hace 12 años', result['letter']['competitive_position'])

    def test_a_gap_is_a_level_never_a_missing_service(self):
        description = contract.Gap.model_fields['gap'].description
        self.assertIn('is not by itself a gap', description)
        self.assertIn('the gap is that level, never the service', description)
        self.assertIn('no action\nrecommends seeking a kind of work because a competitor has it', audit.TASK)


class C2ArguesFromTheTwoAnalyses(unittest.TestCase):
    def test_the_diagnosis_carries_differentiation_and_equivalence(self):
        content = {'executive_assessment': 'Veredicto.', 'competitive_position': {'standing': 'Posición.',
            'horizontal': {'peers': {'K01': 'Frente a Beta.'}, 'differentiation': 'Se diferencia por X.'},
            'vertical': {'benchmarks': {'K02': 'Nivel equivalente a Alpha.'}, 'candidacy': 'La evidencia la sostiene.',
                         'equivalence': {'sophistication': {'support': 'supported', 'assessment': 'Mecanismo novedoso.'},
                                         'complexity': {'support': 'not_yet_documented', 'assessment': 'Falta documentar las etapas.'}}}}}
        state = {'package': {'matters': []}, 'strategy': {}, 'letter': {'executive_assessment': 'Veredicto.'},
                 'audit_build': {'content': content, 'slots': {'contrasts': {'K01': {'name': 'Beta'}, 'K02': {'name': 'Alpha'}}}}}
        found = finale.diagnosis(state)
        self.assertEqual(found['differentiation_from_the_firms_of_the_same_band'], 'Se diferencia por X.')
        self.assertEqual(found['candidacy_for_the_band_above'], 'La evidencia la sostiene.')
        self.assertEqual(found['equivalence_with_the_band_above'][0], {'dimension': 'sophistication', 'support': 'supported', 'assessment': 'Mecanismo novedoso.'})
        self.assertEqual([c['competitor'] for c in found['contrasts']], ['Beta', 'Alpha'])
        self.assertNotIn('competitive_conclusion', found)
        self.assertIn('a dimension not_yet_documented carries no point', finale.C2_TASK)


if __name__ == '__main__':
    unittest.main()
