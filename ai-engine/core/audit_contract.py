"""The Audit as a consulting product: its sections, stated once (v1.0.136).

Until v1.0.135 the Audit was specified as an internal letter that justifies the
selection: five fixed sections whose keys were repeated in ten places of the
engine and the application, with no place for the competitive position, the gaps
against the objective or a roadmap. The editorial owner's criteria (blocks 9 to
15 of her inventory) define it as research, competitive intelligence, strategic
assessment, evidence assessment, questions and recommendations.

This module is the one definition of that document. Every consumer reads the
sections from here; `src/lib/audit/letter-sections.ts` mirrors the list for the
Word file and a contract test keeps both equal.

What the application owns and what the model writes:
- the facts of the directory (table, bands, ranked lawyers, direct competitors)
  are printed by the application from the research, never written by the model;
- every recommendation is written under the gap it closes, so a recommendation
  without a diagnosis and a gap without an action cannot be produced;
- each gap states whether it is an accredited fact, an inference or a hypothesis;
- the roadmap is assembled by the application from those actions, by horizon,
  with the person responsible.
"""
import re
import unicodedata
from typing import List, Literal
from pydantic import BaseModel, ConfigDict, Field

VERSION = 'audit-contract-v2'

# (key, heading of the Word file). The order is the order of the document.
SECTIONS = (
    ('executive_assessment', 'Executive Verdict'),
    ('competitive_position', 'Competitive Position'),
    ('portfolio', 'Recommended Portfolio'),
    ('leadership', 'Individual Ranking Strategy'),
    ('gap_analysis', 'Gap Analysis'),
    ('evidence_gaps', 'Key Exclusions / Reserves'),
    ('roadmap', 'Strategic Roadmap'),
    ('next_steps', 'Questions for the Firm'),
)
FIELDS = tuple(key for key, _ in SECTIONS)
# Sections every Audit has, including those written before this contract.
REQUIRED = ('executive_assessment', 'portfolio', 'leadership', 'evidence_gaps', 'next_steps')
ADDED = tuple(key for key in FIELDS if key not in REQUIRED)
# Sections a case obligation of the final review can be bound to.
REVIEWED = ('leadership', 'evidence_gaps', 'executive_assessment', 'competitive_position')
MAX_QUESTIONS = 8

BASIS = {'fact': 'hecho acreditado', 'inference': 'inferencia del análisis', 'hypothesis': 'hipótesis por confirmar'}
EVIDENCE = {'solid': 'sólida', 'under_documented': 'insuficientemente documentada', 'weak': 'débil',
            # v1.0.137: decided by the application when the record gives two versions of one fact.
            'contradictory': 'información contradictoria por aclarar'}
# v1.0.137 (owner's review of 4 Dec 2026, point 3): a matter left out is in one of three
# situations, and only the last is a definitive exclusion. An absence of evidence is not an
# absence of relevant work.
SITUATION = {'potential': 'con potencial estratégico; evidencia por ampliar',
             'contradictory': 'información contradictoria por aclarar',
             'not_relevant': 'sin relevancia para esta práctica, según el propio expediente'}
PROVISIONAL = 'Queda fuera de esta versión de forma provisional, pendiente de la firma.'
HORIZONS = (('before_filing', 'Antes de presentar'), ('next_cycle', 'Próximo ciclo de investigación'),
            ('long_term', 'Medio y largo plazo'))
PRIORITY = {'high': 'alta', 'medium': 'media'}
COMPARISON = {'same band': 'misma banda', 'entry band': 'banda de entrada', 'band above': 'banda inmediatamente superior'}
# v1.0.137 (the owner's review of 4 Dec 2026, point 7). Two analyses with two questions. The
# firms of the firm's own band are its direct competitors: what differentiates the practice
# from them (horizontal). The firms of the band the firm is a candidate for are benchmarks:
# whether the evidence supports that candidacy (vertical), assessed as equivalence in four
# dimensions and never as identity of the services offered. Until now one question was asked
# of every competitor ("a capability its commentary names and what this portfolio shows or
# lacks on it"), which turned each specialisation of a higher-band firm into a weakness.
ANALYSIS = {'same band': 'horizontal', 'entry band': 'vertical', 'band above': 'vertical'}
DIMENSIONS = (('sophistication', 'Sofisticación'), ('complexity', 'Complejidad'),
              ('commercial_relevance', 'Relevancia comercial'), ('institutional_depth', 'Profundidad institucional'))
SUPPORT = {'supported': 'la evidencia la sostiene', 'partly_supported': 'la evidencia la sostiene en parte',
           'not_yet_documented': 'aún no documentada en el expediente'}
LINE = '— '
HORIZONTAL_HEADING = 'Análisis horizontal'
VERTICAL_HEADING = 'Análisis vertical'
BAND_HISTORY = ('Los años indicados son de reconocimiento en el directorio, en cualquier banda o categoría: la fuente oficial '
                'publica los años en que cada firma y cada abogado figuran, no la banda de cada año. La permanencia en una '
                'banda concreta no consta y no se afirma.')


def field_text(letter, field):
    """Text of a section. An Audit written before this contract carries the competitor
    contrasts in its executive verdict."""
    value = (letter or {}).get(field)
    if field == 'competitive_position' and not str(value or '').strip():
        return (letter or {}).get('executive_assessment', '')
    return value if value is not None else ''


class Step(BaseModel):
    model_config = ConfigDict(extra='forbid')
    action: str = Field(min_length=1, max_length=420, description='One concrete action in Spanish (maximum 40 words) that only this firm, with these mandates and these lawyers, would be told: name the mandate, the lawyer or the capability it concerns. An action is a decision or a piece of work (which mandates to present, reorder or build, who leads, which client referees to line up, what Rankings Decoded will research, compare or redraft); it is NEVER a request for information, which is a question of next_actions and is not repeated here. Never a promise of a ranking result, and never an action that asks the firm for what the tool must research.')
    horizon: Literal['before_filing', 'next_cycle', 'long_term'] = Field(description='before_filing: it can be done before this submission is sent; next_cycle: for the next research cycle of the directory; long_term: beyond it.')
    priority: Literal['high', 'medium'] = Field(description='high: without it the objective of this filing is not reached, and it is feasible in its horizon. medium: it strengthens the case. Weigh impact on the objective, urgency and feasibility.')
    owner: Literal['firm', 'rankings_decoded'] = Field(description='Who carries it out. Research, benchmarking, drafting and reordering or rewriting the portfolio are of Rankings Decoded; facts, documents, client referees and decisions about which mandates and people to present are of the firm.')
    owner_detail: str = Field(default='', max_length=90, description='For the firm: the lawyer by name or the role who would do it, when the record shows who. Empty string otherwise.')
    why: str = Field(min_length=1, max_length=300, description='Why it matters for the positioning, in one Spanish sentence (maximum 28 words): what the directory or the target band shows, as a level, that this action answers. Never that a competitor offers a service this practice does not.')


class Gap(BaseModel):
    model_config = ConfigDict(extra='forbid')
    gap: str = Field(min_length=1, max_length=560, description='One gap between the objective and what this filing shows today, in Spanish (maximum 55 words): what the target band or the table shows as a LEVEL (sophistication, complexity, commercial relevance, institutional depth, individual recognition), against what this portfolio and these lawyers show. A service or specialisation that a competitor offers and this practice does not is not by itself a gap: it is one only when the portfolio shows no work of an equivalent level, and then the gap is that level, never the service. Concrete and of this firm only. A date, a status or another fact the firm has not supplied is a question of next_actions, never a gap; a limitation of the tool is never a gap.')
    basis: Literal['fact', 'inference', 'hypothesis'] = Field(description='fact: both sides are stated by the record or the research; inference: a conclusion this analysis draws from them; hypothesis: plausible and still to be confirmed. An absence of public evidence is never a fact about the capability.')
    actions: List[Step] = Field(min_length=1, max_length=3, description='The actions that close THIS gap, most important first.')


class Inconsistency(BaseModel):
    """v1.0.137: an inconsistency of the record that the Audit itself states has its question.
    An instruction to ask about it was not enough on a real case: the Audit said that the
    leadership of a reserve mandate needed clarification and asked nothing."""
    model_config = ConfigDict(extra='forbid')
    matter: str = Field(min_length=1, max_length=120, description='The mandate (client name) or the lawyer the inconsistency concerns.')
    versions: str = Field(min_length=1, max_length=420, description='The competing versions exactly as the record gives them, in Spanish (maximum 40 words): what one passage or field says and what the other says.')
    question: str = Field(min_length=1, max_length=420, description='The question to the firm that would settle it and recover what it is worth, in Spanish (maximum 40 words): which version is right and the fact or document that shows it.')


def recognised(recognition):
    """«clasificada desde 2009, 19 ediciones consecutivas»: years of recognition, never of a band."""
    if not isinstance(recognition, dict) or not recognition.get('years_ranked'):
        return ''
    count = int(recognition['years_ranked'])
    editions = str(count) + (' ediciones' if count != 1 else ' edición')
    if recognition.get('continuous') and count > 1:
        editions += ' consecutivas'
    return 'en el directorio' + (' desde ' + str(recognition['first_year']) if recognition.get('first_year') else '') + ', ' + editions


def _same_firm(a, b):
    fold = lambda v: ' '.join(re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFKD', str(v or '')).encode('ascii', 'ignore').decode().casefold()).split())
    a, b = sorted((fold(a), fold(b)), key=len)
    # The table writes a firm with or without its corporate form ("Beta" and "Beta SC").
    return bool(a) and (a == b or (b.startswith(a + ' ') and b[len(a):].strip() in ('sc', 's c', 'llp', 'lp', 'sa', 's a', 'srl', 'ltd', 'scp', 'abogados')))


def bench(context, firm):
    """«3 abogados clasificados en la tabla: Band 1, Band 3»: what the table itself shows of
    the bench of a firm. One fact among others, never the comparison by itself."""
    held = [str(group.get('category')) for group in context.get('individuals') or [] if isinstance(group, dict)
            for person in group.get('lawyers') or [] if isinstance(person, dict) and _same_firm(person.get('firm'), firm)]
    if not held:
        return ''
    return str(len(held)) + (' abogados clasificados' if len(held) != 1 else ' abogado clasificado') + ': ' + ', '.join(held)


def register_words(state):
    """Words of the facts about years of recognition and ranked benches that the application
    prints since v1.0.137. They are a register of the directory, not prose of the Audit: the
    executive limit, set before they were printed, grows by exactly these words."""
    package = (state or {}).get('package') or {}
    research = (state or {}).get('ranking_verification') or package.get('ranking_verification') or {}
    context = research.get('market_context') or {}
    if context.get('status') != 'table_and_universe':
        return 0
    firm = str(research.get('firm_name') or package.get('firm_name') or 'La firma').strip()
    parts = [recognised(context.get('firm_recognition')) if context.get('firm_in_table') and context.get('firm_band') else '']
    compared = [peer for peer in context.get('competitors') or [] if isinstance(peer, dict) and peer.get('comparison') in COMPARISON]
    for peer in compared:
        parts += [recognised(peer.get('recognition')), bench(context, peer.get('name'))]
    if compared and bench(context, firm):
        parts.append(firm + ': ' + bench(context, firm))
    if context.get('band_history') == 'not_published' or context.get('own_lawyers_in_table') or context.get('individuals'):
        parts.append(BAND_HISTORY)
    return sum(len(re.findall(r'\w+', part, re.UNICODE)) for part in parts if part)


def table_lines(state):
    """Spanish lines with what the official table and profiles state, printed by the
    application. Empty when the research holds no scoped table."""
    package = (state or {}).get('package') or {}
    research = (state or {}).get('ranking_verification') or package.get('ranking_verification') or {}
    context = research.get('market_context') or {}
    if context.get('status') != 'table_and_universe':
        return []
    source = context.get('source') or {}
    table = ' '.join(str(source.get(k) or '').strip() for k in ('guide', 'edition')).strip()
    brand = str(research.get('directory') or package.get('directory') or '').split('&')[0].strip()
    if table and brand and brand.casefold() not in table.casefold():
        table = brand + ' ' + table
    scope = ', '.join(str(source.get(k) or '').strip() for k in ('observed_practice', 'observed_jurisdiction') if str(source.get(k) or '').strip())
    lines = []
    bands = [b for b in context.get('firm_bands') or [] if isinstance(b, dict) and b.get('firms')]
    if bands:
        total = sum(len(b['firms']) for b in bands)
        lines.append('Tabla de referencia' + (': ' + table if table else '') + (' — ' + scope if scope else '') + '. Clasifica '
                     + str(total) + (' firmas' if total != 1 else ' firma') + '. '
                     + ' '.join(str(b.get('band')) + ': ' + '; '.join(str(f) for f in b['firms']) + '.' for b in bands))
    firm = str(research.get('firm_name') or package.get('firm_name') or 'La firma').strip()
    if context.get('firm_in_table') and context.get('firm_band'):
        lines.append(firm + ' figura en ' + str(context['firm_band']) + ' de esta tabla'
                     + (' (' + recognised(context['firm_recognition']) + ')' if recognised(context.get('firm_recognition')) else '') + '.')
    else:
        lines.append(firm + ' no figura entre las firmas clasificadas de esta tabla.')
    own = [p for p in context.get('own_lawyers_in_table') or [] if isinstance(p, dict) and p.get('name')]
    if own:
        lines.append('Abogados de la firma clasificados en esta tabla: ' + '; '.join(
            str(p['name']) + ' (' + str(p.get('category') or p.get('band') or '')
            + (', ' + str(p['years_ranked']) + ' años en el directorio' if p.get('years_ranked') else '') + ')' for p in own) + '.')
    else:
        lines.append('Ningún abogado de la firma figura en la clasificación individual de esta tabla.')
    categories = [str(c) for c in context.get('individual_categories') or [] if str(c).strip()]
    if categories:
        lines.append('Categorías individuales que usa esta tabla: ' + ', '.join(categories) + '.')
    ranked = [g for g in context.get('individuals') or [] if isinstance(g, dict) and g.get('lawyers')]
    if ranked:
        lines.append('Abogados clasificados en esta tabla. ' + ' '.join(
            str(g.get('category')) + ': ' + '; '.join(
                str(p.get('name')) + ' (' + str(p.get('firm') or '') + (', ' + str(p['years_ranked']) + ' años' if p.get('years_ranked') else '') + ')'
                for p in g['lawyers'][:12]) + ('; y ' + str(len(g['lawyers']) - 12) + ' más' if len(g['lawyers']) > 12 else '') + '.'
            for g in ranked))
    groups = {}
    for peer in context.get('competitors') or []:
        if isinstance(peer, dict) and peer.get('comparison') in COMPARISON:
            groups.setdefault(peer['comparison'], []).append(
                str(peer.get('name')) + ' (' + ', '.join(x for x in (str(peer.get('band')), recognised(peer.get('recognition')), bench(context, peer.get('name'))) if x) + ')')
    if groups:
        order = sorted(groups, key=lambda reason: ANALYSIS[reason] != 'horizontal')
        lines.append('Firmas de comparación. ' + ' '.join(
            ('Competidores directos, ' if ANALYSIS[reason] == 'horizontal' else 'Referencias de la candidatura, ') + COMPARISON[reason]
            + ': ' + '; '.join(groups[reason]) + '.' for reason in order))
        own_bench = bench(context, firm)
        if own_bench:
            lines.append(firm + ': ' + own_bench + '.')
    if context.get('band_history') == 'not_published' or own or ranked:
        lines.append(BAND_HISTORY)
    scope_practice = str(source.get('observed_practice') or package.get('practice_area') or '').casefold()
    elsewhere = [r for r in research.get('firm_roster') or [] if isinstance(r, dict) and r.get('name')
                 and str(r.get('practice') or '').casefold() != scope_practice]
    if elsewhere:
        people = {}
        for r in elsewhere:
            people.setdefault(str(r['name']), []).append(str(r.get('category') or '') + ' en ' + str(r.get('practice') or ''))
        shown = list(people.items())[:12]
        lines.append('Abogados de la firma reconocidos por el directorio en otras prácticas: ' + '; '.join(
            name + ' (' + ', '.join(dict.fromkeys(rankings)) + ')' for name, rankings in shown)
            + ('; y ' + str(len(people) - len(shown)) + ' más' if len(people) > len(shown) else '') + '.')
    return lines


def contrast_slots(state):
    """One required contrast per direct competitor whose official commentary was retrieved."""
    research = (state or {}).get('ranking_verification') or ((state or {}).get('package') or {}).get('ranking_verification') or {}
    direct = {str(c.get('name')): c for c in (research.get('market_context') or {}).get('competitors') or [] if isinstance(c, dict)}
    slots = {}
    for profile in (research.get('profile_research') or {}).get('profiles') or []:
        subject = profile.get('subject') or {}
        if subject.get('kind') != 'competitor' or profile.get('status') != 'retrieved' or not str(profile.get('commentary') or '').strip():
            continue
        name = str(subject.get('name'))
        peer = direct.get(name) or {}
        slots[f'K{len(slots)+1:02d}'] = {'name': name, 'band': peer.get('band') or subject.get('band'),
                                         'comparison': COMPARISON.get(peer.get('comparison'), ''),
                                         'analysis': ANALYSIS.get(peer.get('comparison'), 'horizontal')}
        if len(slots) == 8:
            break
    return slots


def analysis_slots(plan, kind):
    """The comparison firms of one analysis. A slot written before v1.0.137 has no analysis:
    it is read from its comparison label."""
    legacy = {label: ANALYSIS[reason] for reason, label in COMPARISON.items()}
    return {key: item for key, item in (plan.get('contrasts') or {}).items()
            if (item.get('analysis') or legacy.get(item.get('comparison'), 'horizontal')) == kind}


def _bands(items):
    seen = []
    for item in items.values():
        label = ' '.join(str(x) for x in (item.get('comparison'), '(' + str(item['band']) + ')' if item.get('band') else '') if x)
        if label and label not in seen:
            seen.append(label)
    return ' y '.join(seen)


def analysis_headings(plan):
    """What each analysis asks, printed by the application."""
    horizontal, vertical = analysis_slots(plan, 'horizontal'), analysis_slots(plan, 'vertical')
    return {'horizontal': (HORIZONTAL_HEADING + ' — firmas de la ' + _bands(horizontal) + ': qué diferencia a la práctica de sus '
                           'competidores directos.') if horizontal else '',
            'vertical': (VERTICAL_HEADING + ' — firmas de la ' + _bands(vertical) + ': si la evidencia de este expediente sostiene una '
                         + ('candidatura a entrar en la tabla' if any(i.get('comparison') == COMPARISON['entry band'] for i in vertical.values())
                            else 'candidatura a esa banda') + '. Se evalúa la equivalencia en sofisticación, complejidad, relevancia comercial y '
                         'profundidad institucional, no la identidad de los servicios prestados.') if vertical else ''}


def render_competitive(state, plan, content):
    block = content.get('competitive_position') or {}
    lines = list(table_lines(state))
    if str(block.get('standing') or '').strip():
        lines.append(block['standing'].strip())

    def named(key, item, text):
        label = item['name'] + (' (' + ', '.join(str(x) for x in (item.get('band'), item.get('comparison')) if x) + ')'
                                if item.get('band') or item.get('comparison') else '')
        return LINE + label + ': ' + text
    if isinstance(block.get('horizontal'), dict) or isinstance(block.get('vertical'), dict):
        headings = analysis_headings(plan)
        horizontal, vertical = block.get('horizontal') or {}, block.get('vertical') or {}
        if horizontal:
            lines.append(LINE + headings['horizontal'])
            for key, item in analysis_slots(plan, 'horizontal').items():
                text = str((horizontal.get('peers') or {}).get(key) or '').strip()
                if text:
                    lines.append(named(key, item, text))
            if str(horizontal.get('differentiation') or '').strip():
                lines.append(horizontal['differentiation'].strip())
        if vertical:
            lines.append(LINE + headings['vertical'])
            for key, item in analysis_slots(plan, 'vertical').items():
                text = str((vertical.get('benchmarks') or {}).get(key) or '').strip()
                if text:
                    lines.append(named(key, item, text))
            for key, label in DIMENSIONS:
                held = (vertical.get('equivalence') or {}).get(key) or {}
                if str(held.get('assessment') or '').strip():
                    lines.append(LINE + label + ' (' + SUPPORT.get(held.get('support'), '') + '): ' + held['assessment'].strip())
            if str(vertical.get('candidacy') or '').strip():
                lines.append(vertical['candidacy'].strip())
    else:  # an Audit written before v1.0.137: one question for every competitor
        for key, item in (plan.get('contrasts') or {}).items():
            text = str((block.get('contrasts') or {}).get(key) or '').strip()
            if text:
                lines.append(named(key, item, text))
    if str(block.get('conclusion') or '').strip():
        lines.append(block['conclusion'].strip())
    return '\n'.join(lines)


def render_gaps(content):
    return '\n'.join(f"{i+1}. {gap['gap'].strip()} Base: {BASIS[gap['basis']]}."
                     for i, gap in enumerate(content.get('gaps') or []))


# The questions are the firm's immediate task; the roadmap points to them instead of repeating them.
ANSWER_FIRST = 'Primero, responder las preguntas a la firma del último apartado: de ellas dependen las validaciones pendientes antes del envío definitivo.'


def _step_line(number, step, origin):
    owner = 'Rankings Decoded' if step['owner'] == 'rankings_decoded' else (
        'la firma' + (' (' + step['owner_detail'].strip() + ')' if str(step.get('owner_detail') or '').strip() else ''))
    return (f"{number}. {step['action'].strip().rstrip('.')}. Prioridad: {PRIORITY[step.get('priority') or 'medium']}. Responsable: {owner}. {origin} "
            f"Por qué importa: {step['why'].strip().rstrip('.')}.")


def render_roadmap(content):
    """The roadmap is assembled from the actions written under each gap."""
    steps = [(step, f'Cierra la brecha {i+1}.') for i, gap in enumerate(content.get('gaps') or []) for step in gap.get('actions') or []]
    steps += [(step, 'Consolida un reconocimiento que la firma ya tiene.') for step in content.get('consolidation') or []]
    lines, number = [], 0
    questions = len(content.get('next_actions') or [])
    for horizon, heading in HORIZONS:
        chosen = sorted(((s, o) for s, o in steps if s['horizon'] == horizon), key=lambda item: item[0].get('priority') != 'high')
        if not chosen:
            continue
        lines.append('**' + heading + '**')
        if horizon == 'before_filing' and questions:
            lines.append(ANSWER_FIRST)
        for step, origin in chosen:
            number += 1
            lines.append(_step_line(number, step, origin))
    return '\n'.join(lines)
