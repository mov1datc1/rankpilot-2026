"""Render individual decisions once; the Audit writer supplies analysis only."""
import re
from pydantic import ConfigDict, Field, create_model

WRITING_TASK = '''Write a concise internal executive Audit in Spanish from the
CURRENT shared_decisions, development and original sources, in the schema fields.
Use approximately 1800–2600 words total, proportionate to evidence, without filler.
executive_assessment: filing recommendation, objective versus verified position,
main strength/limitation and comparative hero rationale. Where actual retrieved
peer commentary exists, contrast concrete capabilities with the source-backed
portfolio; table-only or absent research permits a scoped limitation, not invented
market calibration or ranking forecasts. Suggested budget 220 words, plus about 60
words for each retrieved peer profile with commentary (one concrete contrast each).
portfolio: EXACTLY the complete ordered core, hero first, one concise source-backed
contribution per matter. Suggested budget 420 words; preserve numbers WITH their
concepts and qualifiers, actors, achieved results and actual pending stages. Never
label an associate or unconfirmed lawyer as "socio líder" or "partner" solely from
a D5/E5 Lead partner heading; use "líder del asunto" unless partner status is
confirmed in B10/filing_details.
leadership: supply ONE analytical paragraph for each keyed person. Explain ALL
distinct substantive contributions and career credentials consistently with their
CURRENT B9 (never omit a core/reserve mandate cited in that lawyer's B9), safe
public generalisation and personally attributed original work. The application
renders the nomination/category and precise pending criterion from
shared_decisions. Do not select, change or restate those decisions in the
paragraph. Do not turn team membership into personal results or infer partner
seniority from Lead partner form headings ("líder del asunto" for non-partner
matter leads). Additional source-attributed matter leaders remain internal
assessments explaining why they are not nominated (e.g. missing biography/track
record), not invented public roster profiles. Suggested combined budget 650 words
INCLUDING the canonical headings/actions the application will insert.
evidence_gaps: concrete audit_required selected-versus-reserve comparisons and
actual exclusion reasons. Use neutral headings Asuntos en reserva / Asuntos
excluidos del portafolio. Distinguish practice relevance, represented client side,
selection value and genuine missing evidence. Never invent scale hierarchies or
ask for evidence already supplied. Suggested budget 230 words.
next_actions and next_steps: the SAME short genuine remaining actions with their
Studio destination. Explain what the answer would change. Include actual missing
period/filing data and optional evidence limitations, never tasks to fix generated
wording already corrected. Reference planning is user-supplied, not an endorsement;
do not reproduce private contact details or ask for answers already recorded.
Suggested budget 130 words. Missing optional information does not block delivery.
Use names, never internal IDs. Do not declare delivery approval, modify selection,
or introduce a strategy the Submission does not execute. Preserve documented
source uncertainty instead of inventing a result, category, title or permission.'''
# v1.0.127 (Public Law review): candidacy advice and contested facts in the Audit.
from core import editorial_strategy as _strategy
WRITING_TASK += '\n' + _strategy.CANDIDACY + '\n' + _strategy.MATERIAL_CONFLICTS + '''
For each lawyer the Audit is consulting advice, not a verdict on sufficiency: for a
candidacy that is under_documented, name the specific information to obtain and how it
would build the candidacy; for development_potential, what would develop it; inviable
only with its reason. Every contested fact is listed as pending confirmation by the firm.'''


def active(state):
    development=state.get('development') or {}
    return development.get('construction_contract')=='editorial-construction-v1' and bool(development.get('candidates'))


def _leaders(state):
    """Further matter leaders outside the roster (v1.0.131: the schema had no slot for them,
    so this Audit could not assess them and the final judge failed leader:{i})."""
    from core.editorial_case import additional_leaders
    try:
        return additional_leaders(state.get('package') or {}, state.get('strategy') or {})
    except (KeyError, TypeError):
        return []


def letter_contract(state, base):
    if not active(state):return base
    candidates=state['development']['candidates']
    register={m.get('id'):m for m in (state.get('package') or {}).get('matters',[])}
    slots={f'L{i+1:02d}':(str,Field(description='Source-grounded internal analysis for '+c['name']+
            '. Explain their distinctive own work, career credentials and evidence limits. '
            'Do not choose, restate or change their current/proposed category or nomination; '
            'the application inserts those from the shared decision. Do not duplicate its pending criterion/action.'))
        for i,c in enumerate(candidates)}
    for i,leader in enumerate(_leaders(state)):
        clients=', '.join(str(register.get(m,{}).get('client') or '') for m in leader['matter_ids'])
        slots[f'A{i+1:02d}']=(str,Field(description='Internal Spanish assessment (25-60 words) of '+leader['name']+
            ', matter leader of '+clients+' outside the presented roster: their documented leadership, the explicit '
            'internal decision not to nominate them now and the specific information that would change it. Never a public profile.'))
    leadership=create_model('IndividualAuditArguments',__config__=ConfigDict(extra='forbid'),**slots)
    return create_model('SharedDecisionAudit',__base__=base,leadership=(leadership,...))


VERIFIED=('verified_match','verified_observation','verified_mismatch')
# v1.0.127 (Ángela, Public Law): the Audit wrote "the scoped query found no exact
# match" when the official table was unavailable. The check sentence now follows
# the real status of that lawyer's query.
_CHECK={'not_found':'la consulta acotada no encontró una coincidencia exacta de persona y firma, lo que no confirma ni descarta esa posición',
        'unavailable':'la verificación oficial no estuvo disponible, lo que no confirma ni descarta esa posición'}
_BAND=re.compile(r'\bBand\s*\d|\bSenior\s+Statesp\w*|\bUp\s+and\s+Coming|\bAssociates?\s+to\s+watch|\bStar\s+Associates?|\bEminent\s+Practitioner',re.I)


def _check(status):
    if status in _CHECK:return _CHECK[status]
    return ('la posición no se pudo contrastar con la tabla oficial, lo que no la confirma ni la descarta' if status
            else 'sin verificación oficial, lo que no confirma ni descarta esa posición')


def verification_status(state,name):
    """Status of the official query for this lawyer, as the research recorded it."""
    from core.role_evidence import identity
    research=((state or {}).get('package') or {}).get('ranking_verification') or {}
    for row in research.get('individuals') or []:
        if isinstance(row,dict) and identity(row.get('lawyer_name'))==identity(name):
            return str(row.get('status') or '') or None
    return None


def _current_position(text,status=None):
    """Spanish wording of the current-ranking field; never asserts a ranking.

    The firm's declaration is a fact of the case (Ángela, Public Law 27-11): it is
    stated as the firm's declaration, and the official check only confirms it."""
    value=' '.join(str(text or '').split()).rstrip('.')
    if not value:return 'sin verificación disponible' if not status else 'sin posición declarada; '+_check(status)
    if status in VERIFIED:return value
    if re.search(r'\b(?:not ranked|unranked|no rankead\w*)\b',value,re.I):
        return 'la firma lo declara sin ranking; '+_check(status)
    band=_BAND.search(value)
    if band and status:
        return 'la firma lo declara en '+band.group(0)+'; '+_check(status)
    if re.match(r'\s*(?:declared\s+as\s+)?ranked\b',value,re.I) or (
            re.search(r'\bdeclar\w*',value,re.I) and re.search(r'\branked\b',value,re.I)):
        return 'la firma lo declara rankeado, sin indicar categoría; '+_check(status)
    # v1.0.109: an English generated "no ... ranking ... verified" sentence is
    # printed in Spanish inside the Spanish Audit.
    if re.search(r'\b(?:no current ranking|sin ranking)\b',value,re.I) or (
            re.search(r'\b(?:no|not|none)\b',value,re.I) and re.search(r'\b(?:ranking|ranked|rank)\b',value,re.I)
            and re.search(r'\b(?:is|are|was|the|current|verified|supplied|found|individual)\b',value,re.I)
            and not re.search(r'\b(?:se|una|la|el|de|en|que)\b',value,re.I)):
        return 'sin ranking declarado; '+_check(status)
    return value


def _category(value):
    value=str(value or '').strip()
    return 'categoría pendiente' if not value or value.casefold()=='category pending' else value


def decision_heading(candidate,state=None):
    from core.editorial_strategy import STATE_LABEL
    # v1.0.127 (Public Law review): inviable, insufficiently documented and with
    # development potential are different advice; the state names which one.
    label=STATE_LABEL.get(candidate.get('candidacy_state')) or {'present':'proponer candidatura','develop':'desarrollar candidatura',
            'do_not_present':'no proponer candidatura'}.get(candidate.get('recommendation'),'por confirmar')
    needed=''
    if candidate.get('candidacy_state') in ('under_documented','development_potential') and str(candidate.get('recommended_action') or '').strip():
        needed=('. Información a conseguir: ' if candidate.get('candidacy_state')=='under_documented' else '. Para desarrollarla: ')+str(candidate['recommended_action']).strip().rstrip('.')
    return (candidate['name']+' — Decisión: '+label+needed+
            '. Situación actual: '+_current_position(candidate.get('current_ranking'),verification_status(state,candidate.get('name')))+
            '. Categoría propuesta: '+_category(candidate.get('suggested_ranking'))+'.')


def project_letter(state, letter):
    if not active(state) or not isinstance(letter.get('leadership'),dict):return letter
    paragraphs=[]
    for i,c in enumerate(state['development']['candidates']):
        argument=letter['leadership'][f'L{i+1:02d}'].strip()
        detail=decision_heading(c,state)+' '+argument
        if c.get('suggested_ranking')=='Category pending':
            detail+=' Criterio pendiente: '+c['category_missing_criterion']+' Acción: '+c['recommended_action']
        paragraphs.append(detail)
    register={m.get('id'):m for m in (state.get('package') or {}).get('matters',[])}
    leaders=[]
    for i,leader in enumerate(_leaders(state)):
        text=str(letter['leadership'].get(f'A{i+1:02d}') or '').strip()
        if text:
            clients=', '.join(str(register.get(m,{}).get('client') or '') for m in leader['matter_ids'])
            leaders.append('— '+leader['name']+' ('+clients+'): '+text)
    if leaders:
        paragraphs.append('Otros líderes de asunto evaluados internamente:\n'+'\n'.join(leaders))
    return {**letter,'leadership':'\n\n'.join(paragraphs)}


def preserve_decisions(state, original, shortened):
    if not active(state):return shortened
    headings=[decision_heading(c,state) for c in state['development']['candidates']]
    old=str(original.get('leadership',''));new=str(shortened.get('leadership',''))
    if any(h in old and h not in new for h in headings):return {**shortened,'leadership':old}
    return shortened
