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
    why: str = Field(min_length=1, max_length=300, description='Why it matters for the positioning, in one Spanish sentence (maximum 28 words): what the directory or a direct competitor shows that this action answers.')


class Gap(BaseModel):
    model_config = ConfigDict(extra='forbid')
    gap: str = Field(min_length=1, max_length=560, description='One gap between the objective and what this filing shows today, in Spanish (maximum 55 words): what the target band, the table or a named direct competitor shows, against what this portfolio and these lawyers show. Concrete and of this firm only. A date, a status or another fact the firm has not supplied is a question of next_actions, never a gap; a limitation of the tool is never a gap.')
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
        lines.append(firm + ' figura en ' + str(context['firm_band']) + ' de esta tabla.')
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
            groups.setdefault(peer['comparison'], []).append(str(peer.get('name')) + ' (' + str(peer.get('band')) + ')')
    if groups:
        lines.append('Competidores directos. ' + ' '.join('Por ' + COMPARISON[reason] + ': ' + '; '.join(names) + '.'
                                                           for reason, names in groups.items()))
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
                                         'comparison': COMPARISON.get(peer.get('comparison'), '')}
        if len(slots) == 8:
            break
    return slots


def render_competitive(state, plan, content):
    block = content.get('competitive_position') or {}
    lines = list(table_lines(state))
    if str(block.get('standing') or '').strip():
        lines.append(block['standing'].strip())
    for key, item in (plan.get('contrasts') or {}).items():
        text = str((block.get('contrasts') or {}).get(key) or '').strip()
        if text:
            label = item['name'] + (' (' + ', '.join(str(x) for x in (item.get('band'), item.get('comparison')) if x) + ')'
                                    if item.get('band') or item.get('comparison') else '')
            lines.append('— ' + label + ': ' + text)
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
