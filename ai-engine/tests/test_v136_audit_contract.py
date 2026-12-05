"""v1.0.136: the Audit as a consulting product (the editorial owner's blocks 9 to 15).

Offline contracts: the sections are defined once, the application prints the facts of the
directory and assembles the roadmap, every recommendation is written under the gap it
closes. They make no claim about the quality of a real generation.
"""
import unittest
from unittest.mock import patch
from core import audit_construction as audit, audit_contract as contract
from test_audit_construction import AuditConstructionTests, Provider

RESEARCH = {'firm_name': 'Delta Legal', 'market_context': {'status': 'table_and_universe',
    'source': {'guide': 'Guide', 'edition': '2027', 'observed_practice': 'Tax', 'observed_jurisdiction': 'Norland'},
    'firm_bands': [{'band': 'Band 1', 'firms': ['Alpha']}, {'band': 'Band 2', 'firms': ['Beta', 'Gamma']}],
    'competitors': [{'name': 'Beta', 'band': 'Band 2', 'comparison': 'entry band'}, {'name': 'Gamma', 'band': 'Band 2', 'comparison': 'entry band'},
                    {'name': 'Alpha', 'band': 'Band 1', 'comparison': 'band above'}],
    'individual_categories': ['Band 1', 'Band 2', 'Associates to watch'],
    'own_lawyers_in_table': [{'name': 'Ana Ruiz Soto', 'category': 'Band 2', 'years_ranked': 12}],
    'firm_in_table': False, 'firm_band': None},
    'firm_roster': [{'name': 'Bruno Lima', 'practice': 'Corporate/M&A', 'category': 'Band 3'},
                    {'name': 'Ana Ruiz Soto', 'practice': 'Tax', 'category': 'Band 2'}],
    'profile_research': {'profiles': [
        {'subject': {'kind': 'competitor', 'name': 'Beta'}, 'status': 'retrieved', 'commentary': 'Noted for transfer pricing disputes.'},
        {'subject': {'kind': 'competitor', 'name': 'Alpha'}, 'status': 'retrieved', 'commentary': 'Leading tax litigation team.'},
        {'subject': {'kind': 'competitor', 'name': 'Gamma'}, 'status': 'retrieved', 'commentary': ''}]}}
STEP = {'action': 'Documentar la contribución de Ana Ruiz Soto en el mandato de Omega Retail', 'horizon': 'before_filing', 'priority': 'high',
        'owner': 'firm', 'owner_detail': 'Ana Ruiz Soto', 'why': 'Beta acredita litigios de precios de transferencia'}
CONTENT = {'gaps': [
    {'gap': 'Beta acredita litigios de precios de transferencia; la cartera muestra uno.', 'basis': 'fact',
     'actions': [STEP, {**STEP, 'action': 'Comparar los comentarios oficiales de Alpha en la próxima edición', 'horizon': 'next_cycle',
                        'owner': 'rankpilot'.replace('rankpilot', 'rankings_decoded'), 'owner_detail': ''}]},
    {'gap': 'La firma no figura en la tabla aunque una de sus abogadas sí.', 'basis': 'inference',
     'actions': [{**STEP, 'action': 'Presentar tres mandatos con liderazgo acreditado', 'horizon': 'long_term', 'owner_detail': ''}]}],
    'consolidation': [{**STEP, 'action': 'Mantener la evidencia que sostiene la Band 2 de Ana Ruiz Soto'}]}


class OneDefinitionOfTheSections(unittest.TestCase):
    def test_every_consumer_reads_the_same_sections(self):
        self.assertEqual(contract.FIELDS, ('executive_assessment', 'competitive_position', 'portfolio', 'leadership',
                                           'gap_analysis', 'evidence_gaps', 'roadmap', 'next_steps'))
        self.assertEqual(set(contract.REQUIRED) | set(contract.ADDED), set(contract.FIELDS))
        import inspect
        from core import editorial_case, judge_receipts, diagnostic_repair, outcome_qualification, review_graph
        for module in (editorial_case, judge_receipts, diagnostic_repair, outcome_qualification):
            self.assertNotIn("('leadership','evidence_gaps','executive_assessment')", inspect.getsource(module).replace(' ', ''))
        self.assertEqual(review_graph.AUDIT_WORD_LIMIT, audit.WORD_LIMIT)

    def test_an_audit_written_before_the_contract_is_still_read(self):
        old = {'executive_assessment': 'Veredicto con el contraste frente a Beta.'}
        self.assertEqual(contract.field_text(old, 'competitive_position'), old['executive_assessment'])
        self.assertEqual(contract.field_text({**old, 'competitive_position': 'Contraste.'}, 'competitive_position'), 'Contraste.')
        from core.editorial_case import execution_output
        self.assertEqual(execution_output({}, {}, old, 'competitive_position')[0], old['executive_assessment'])


class TheApplicationPrintsTheDirectory(unittest.TestCase):
    STATE = {'package': {'firm_name': 'Delta Legal', 'practice_area': 'Tax'}, 'ranking_verification': RESEARCH}

    def test_table_facts_are_lines_of_the_application(self):
        text = '\n'.join(contract.table_lines(self.STATE))
        # Firm names contain commas: one sentence per band, firms separated by semicolons.
        self.assertIn('Tabla de referencia: Guide 2027 — Tax, Norland. Clasifica 3 firmas. Band 1: Alpha. Band 2: Beta; Gamma.', text)
        self.assertIn('Delta Legal no figura entre las firmas clasificadas de esta tabla.', text)
        self.assertIn('Ana Ruiz Soto (Band 2, 12 años en el directorio)', text)
        self.assertIn('Categorías individuales que usa esta tabla: Band 1, Band 2, Associates to watch.', text)
        self.assertIn('Firmas de comparación. Referencias de la candidatura, banda de entrada: Beta (Band 2); Gamma (Band 2). Referencias de la candidatura, banda inmediatamente superior: Alpha (Band 1).', text)
        self.assertIn('reconocidos por el directorio en otras prácticas: Bruno Lima (Band 3 en Corporate/M&A).', text)
        self.assertNotIn('Ana Ruiz Soto (Band 2 en Tax)', text)

    def test_the_directory_is_named_and_a_lawyer_is_listed_once(self):
        research = {**RESEARCH, 'directory': 'Kappa & Partners', 'firm_roster': [
            {'name': 'Bruno Lima', 'practice': 'Corporate/M&A', 'category': 'Band 3'},
            {'name': 'Bruno Lima', 'practice': 'Banking & Finance', 'category': 'Band 2'}]}
        text = '\n'.join(contract.table_lines({**self.STATE, 'ranking_verification': research}))
        self.assertIn('Tabla de referencia: Kappa Guide 2027', text)
        self.assertIn('Bruno Lima (Band 3 en Corporate/M&A, Band 2 en Banking & Finance).', text)
        self.assertEqual(text.count('Bruno Lima'), 1)

    def test_the_ranked_individuals_of_the_table_are_printed_by_category(self):
        research = {**RESEARCH, 'market_context': {**RESEARCH['market_context'], 'individuals': [
            {'category': 'Band 1', 'lawyers': [{'name': 'Carla Vega', 'firm': 'Alpha', 'years_ranked': 15}]},
            {'category': 'Band 2', 'lawyers': [{'name': 'Ana Ruiz Soto', 'firm': 'Delta Legal', 'years_ranked': 12}, {'name': 'Dario Mora', 'firm': 'Beta'}]}]}}
        text = '\n'.join(contract.table_lines({**self.STATE, 'ranking_verification': research}))
        self.assertIn('Abogados clasificados en esta tabla. Band 1: Carla Vega (Alpha, 15 años). Band 2: Ana Ruiz Soto (Delta Legal, 12 años); Dario Mora (Beta).', text)

    def test_the_official_commentary_of_a_lawyer_reaches_the_audit(self):
        state = {'package': {}, 'ranking_verification': {'profile_research': {'profiles': [
            {'subject': {'kind': 'competitor', 'name': 'Beta'}, 'status': 'retrieved', 'commentary': 'Firm text.'},
            {'subject': {'kind': 'individual', 'name': 'Ana Ruiz'}, 'observed_name': 'Ana Ruiz Soto', 'status': 'retrieved',
             'commentary': [{'text': 'Ana Ruiz Soto is among the key players.'}, {'text': 'Clients praise her judgement.'}]}]}}}
        self.assertEqual(audit.official_commentary(state, 'Ana Ruiz Soto'), 'Ana Ruiz Soto is among the key players. Clients praise her judgement.')
        self.assertEqual(audit.official_commentary(state, 'Bruno Lima'), '')
        self.assertIn('official_commentary', audit.TASK)
        self.assertIn('Never ask for a biography', audit.TASK)

    def test_without_a_scoped_table_nothing_is_printed(self):
        self.assertEqual(contract.table_lines({'package': {}, 'ranking_verification': {'market_context': {'status': 'unavailable'}}}), [])

    def test_one_required_contrast_per_direct_competitor_with_commentary(self):
        slots = contract.contrast_slots(self.STATE)
        self.assertEqual([s['name'] for s in slots.values()], ['Beta', 'Alpha'])
        text = contract.render_competitive(self.STATE, {'contrasts': slots}, {'competitive_position': {
            'standing': 'Lectura de la posición.', 'contrasts': {'K01': 'Contraste uno.', 'K02': 'Contraste dos.'}, 'conclusion': 'Conclusión.'}})
        self.assertIn('— Beta (Band 2, banda de entrada): Contraste uno.', text)
        self.assertIn('— Alpha (Band 1, banda inmediatamente superior): Contraste dos.', text)
        self.assertLess(text.index('Tabla de referencia'), text.index('Lectura de la posición.'))
        self.assertTrue(text.endswith('Conclusión.'))


class RecommendationsBelongToAGap(unittest.TestCase):
    def test_a_recommendation_cannot_exist_without_its_gap(self):
        self.assertNotIn('roadmap', audit.letter_schema(audit.slots(AuditConstructionTests().fixture())).model_fields)
        gap = contract.Gap.model_fields
        self.assertEqual(gap['actions'].metadata[0].min_length, 1)
        with self.assertRaises(Exception):
            contract.Gap(gap='Brecha.', basis='fact', actions=[])
        with self.assertRaises(Exception):
            contract.Step(**{**STEP, 'horizon': 'someday'})

    def test_gaps_state_their_basis(self):
        self.assertEqual(contract.render_gaps(CONTENT).splitlines(), [
            '1. Beta acredita litigios de precios de transferencia; la cartera muestra uno. Base: hecho acreditado.',
            '2. La firma no figura en la tabla aunque una de sus abogadas sí. Base: inferencia del análisis.'])

    def test_the_roadmap_is_assembled_by_horizon_with_owner_and_origin(self):
        lines = contract.render_roadmap(CONTENT).splitlines()
        self.assertEqual([l for l in lines if l.startswith('**')], ['**Antes de presentar**', '**Próximo ciclo de investigación**', '**Medio y largo plazo**'])
        self.assertNotIn(contract.ANSWER_FIRST, lines)
        self.assertEqual(lines[1], '1. Documentar la contribución de Ana Ruiz Soto en el mandato de Omega Retail. Prioridad: alta. Responsable: la firma (Ana Ruiz Soto). '
                         'Cierra la brecha 1. Por qué importa: Beta acredita litigios de precios de transferencia.')
        self.assertIn('Consolida un reconocimiento que la firma ya tiene.', lines[2])
        self.assertIn('Responsable: Rankings Decoded. Cierra la brecha 1.', lines[4])
        self.assertIn('4. Presentar tres mandatos con liderazgo acreditado. Prioridad: alta. Responsable: la firma. Cierra la brecha 2.', lines[6])

    def test_within_a_horizon_the_high_priority_comes_first(self):
        content = {'gaps': [{'gap': 'g', 'basis': 'fact', 'actions': [{**STEP, 'action': 'Segunda', 'priority': 'medium'}, {**STEP, 'action': 'Primera'}]}]}
        lines = contract.render_roadmap(content).splitlines()
        self.assertTrue(lines[1].startswith('1. Primera. Prioridad: alta.'))
        self.assertTrue(lines[2].startswith('2. Segunda. Prioridad: media.'))


    def test_the_roadmap_points_to_the_questions_instead_of_repeating_them(self):
        lines = contract.render_roadmap({**CONTENT, 'next_actions': [{'message': 'Pregunta.', 'kind': 'matters'}]}).splitlines()
        self.assertEqual(lines[:2], ['**Antes de presentar**', contract.ANSWER_FIRST])
        self.assertTrue(lines[2].startswith('1. '))
        self.assertIn('NEVER a request for information', contract.Step.model_fields['action'].description)
        self.assertIn('never a gap', contract.Gap.model_fields['gap'].description)
        self.assertIn('never two questions about the same mandate', audit.TASK)


class TheConstructedAudit(unittest.TestCase):
    def build(self, **extra):
        state = {**AuditConstructionTests().fixture(), **extra}
        provider = Provider()
        return state, provider, audit.write(state, provider)

    def test_the_letter_has_every_section_and_the_writer_gets_the_new_slots(self):
        state, provider, result = self.build(ranking_verification=RESEARCH)
        letter = result['letter']
        for key in contract.FIELDS:
            self.assertTrue(str(letter[key]).strip(), key)
        self.assertIn('Tabla de referencia', letter['competitive_position'])
        self.assertIn('Base: hecho acreditado.', letter['gap_analysis'])
        self.assertIn('Cierra la brecha 1.', letter['roadmap'])
        self.assertIn('Evidencia: sólida.', letter['portfolio'])
        payload = provider.calls[0][2]
        self.assertEqual(list(payload['contrast_slots']), ['K01', 'K02'])
        self.assertTrue(payload['table_facts_printed_by_the_application'])
        self.assertEqual(result['audit_build']['contract'], contract.VERSION)
        paths = [path for path, _, _ in audit.slot_texts(audit.slots(state), result['audit_build']['content'])]
        for wanted in ('competitive_position/standing', 'competitive_position/vertical/benchmarks/K01', 'portfolio/P01/assessment',
                       'gaps/0/gap', 'gaps/0/actions/0/action', 'gaps/1/actions/0/why'):
            self.assertIn(wanted, paths)

    def test_a_slot_inside_a_list_can_be_corrected(self):
        content = {'gaps': [{'gap': 'a', 'actions': [{'action': 'x', 'why': 'y'}]}]}
        audit._set(content, 'gaps/0/actions/0/action', 'z')
        self.assertEqual(content['gaps'][0]['actions'][0]['action'], 'z')

    def test_evidence_state_and_what_would_strengthen_the_mandate(self):
        self.assertEqual(audit._matter_line({'assessment': 'Prueba la capacidad contenciosa', 'evidence': 'under_documented',
                                             'to_document': 'quién dirigió la audiencia y su resultado'}),
                         'Prueba la capacidad contenciosa. Evidencia: insuficientemente documentada. Para reforzarlo: quién dirigió la audiencia y su resultado.')
        self.assertEqual(audit._matter_line({'assessment': 'Prueba X.', 'evidence': 'solid', 'to_document': 'nada'}), 'Prueba X. Evidencia: sólida.')
        self.assertEqual(audit._matter_line('Texto de un Audit anterior.'), 'Texto de un Audit anterior.')

    def test_the_questions_are_capped(self):
        state = AuditConstructionTests().fixture()
        schema = audit.letter_schema(audit.slots(state))
        self.assertEqual(schema.model_fields['next_actions'].metadata[0].max_length, contract.MAX_QUESTIONS)
        self.assertEqual(schema.model_fields['gaps'].metadata[0].min_length, 2)


class LeftoversOfTheRealRun(unittest.TestCase):
    def test_the_action_of_a_candidacy_to_document_is_printed_once(self):
        state = AuditConstructionTests().fixture()
        candidate = state['development']['candidates'][0]
        candidate.update(suggested_ranking='Category pending', candidacy_state='under_documented',
                         recommended_action='Obtener su rol en el mandato.', category_missing_criterion='Falta su rol.')
        plan = audit.slots(state)
        person = plan['people'][0]
        content = {'leadership': {person['key']: {'argument': 'Análisis.', 'contributions': {k: 'Línea.' for k in person['contributions']}}}}
        block = audit._person_block(state, plan, content, person)
        self.assertEqual(block.count('Obtener su rol en el mandato'), 1)

    def test_a_leader_the_directory_identifies_is_one_person(self):
        self.assertTrue(audit.IDENTITY_DOUBT.search(audit._fold('El registro lo nombra sin confirmar identidad común.')))
        self.assertTrue(audit.IDENTITY_DOUBT.search(audit._fold('Se requeriría identidad confirmada.')))
        self.assertFalse(audit.IDENTITY_DOUBT.search(audit._fold('Lidera el asunto y figura como Band 3 en otra práctica.')))
        self.assertIn('never ask the firm to confirm it', __import__('inspect').getsource(audit.letter_schema))


class RepairAndCondensationKeepTheNewSections(unittest.TestCase):
    LETTER = {**{k: 'Texto vigente.' for k in contract.FIELDS}, 'next_actions': []}

    def test_a_finding_on_a_new_section_is_corrected_there_and_nothing_is_dropped(self):
        from core.editorial_repair import repair_letter
        response = {'corrections': [{'path': 'roadmap', 'value': 'Hoja de ruta corregida.', 'reason': 'El responsable era incorrecto.'}], 'unresolved': []}
        state = {'package': {'matters': []}, 'strategy': {'matters': []}, 'letter': dict(self.LETTER),
                 'repair_feedback': [{'scope': 'letter', 'severity': 'critical', 'field_path': 'roadmap', 'message': 'Responsable incorrecto.'}]}
        with patch('core.review_graph.invoke_role', return_value=(response, [])):
            result = repair_letter(state)
        self.assertEqual(result['letter']['roadmap'], 'Hoja de ruta corregida.')
        for key in ('competitive_position', 'gap_analysis'):
            self.assertEqual(result['letter'][key], 'Texto vigente.')
        self.assertTrue(result['writer_validated'])

    def test_an_older_audit_is_not_given_sections_it_never_had(self):
        from core.editorial_repair import repair_letter
        old = {k: v for k, v in self.LETTER.items() if k not in contract.ADDED}
        response = {'corrections': [{'path': 'roadmap', 'value': 'Inventada.', 'reason': 'x'}], 'unresolved': []}
        with patch('core.review_graph.invoke_role', return_value=(response, [])):
            result = repair_letter({'package': {'matters': []}, 'strategy': {'matters': []}, 'letter': old, 'repair_feedback': []})
        self.assertFalse(result['writer_validated'])
        self.assertNotIn('roadmap', result['letter'])

    def test_condensation_keeps_what_the_application_assembled(self):
        from core.review_graph import condense_audit_letter
        long_letter = {**self.LETTER, 'portfolio': 'word ' * (audit.WORD_LIMIT + 1)}
        short = {k: 'Corto.' for k in contract.REQUIRED}
        with patch('core.review_graph.invoke_role', return_value=(short, [])):
            letter, _ = condense_audit_letter({'package': {'matters': []}, 'strategy': {}, 'development': {}}, long_letter, [])
        for key in contract.ADDED:
            self.assertEqual(letter[key], 'Texto vigente.')


if __name__ == '__main__':
    unittest.main()
