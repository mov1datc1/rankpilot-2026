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
market calibration or ranking forecasts; never write that the comparison is limited and never describe a search. Suggested budget 220 words, plus about 60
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
from core import norm as _norm
WRITING_TASK = _norm.AUDIT + '\n' + WRITING_TASK + '\n' + _strategy.CANDIDACY + '''
For each lawyer the Audit is consulting advice, not a verdict on sufficiency: for a
candidacy that is under_documented, name the specific information to obtain and how it
would build the candidacy; for development_potential, what would develop it; inviable
only with its reason. Every contested fact and every point to clarify is asked of the firm once.'''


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


from core.ranking_wording import VERIFIED, _CHECK, _BAND, check as _check, current_position as _current_position, declared as _declared, verification_status, observed_band as _observed_band, directory_record as _directory_record


def _category(value):
    value=str(value or '').strip()
    # v1.0.136: "categoría pendiente" read as a category; it is the decision not to propose one yet.
    return 'ninguna en este ciclo' if not value or value.casefold()=='category pending' else value


def decision_heading(candidate,state=None):
    from core.editorial_strategy import STATE_LABEL
    # v1.0.127 (Public Law review): inviable, insufficiently documented and with
    # development potential are different advice; the state names which one.
    label=STATE_LABEL.get(candidate.get('candidacy_state')) or {'present':'proponer candidatura','develop':'desarrollar candidatura',
            'do_not_present':'no proponer candidatura'}.get(candidate.get('recommendation'),'por confirmar')
    needed=''
    if candidate.get('candidacy_state') in ('under_documented','development_potential') and str(candidate.get('recommended_action') or '').strip():
        needed=('. Información a conseguir: ' if candidate.get('candidacy_state')=='under_documented' else '. Para desarrollarla: ')+str(candidate['recommended_action']).strip().rstrip('.')
    # v1.0.134 (norm: the current ranking is the starting point): a position the research
    # verified is stated with its category, not as the firm's bare "Ranked".
    observed=_observed_band(state,candidate.get('name'))
    position=(observed+', en la tabla vigente del directorio') if observed else _current_position(
        _declared((state or {}).get('package'),candidate.get('name')) or candidate.get('current_ranking'),verification_status(state,candidate.get('name')))
    # v1.0.135: the years ranked and a ranking in another practice are part of the position.
    record=_directory_record(state,candidate.get('name'))
    if record:
        position=(position+' ('+record+')') if observed else (position.replace('sin ranking','sin ranking en esta práctica',1)+'; en el directorio figura como '+record)
    return (candidate['name']+' — Decisión: '+label+needed+
            '. Situación actual: '+position+
            '. Categoría propuesta: '+_category(candidate.get('suggested_ranking'))+'.')


def project_letter(state, letter):
    if not active(state) or not isinstance(letter.get('leadership'),dict):return letter
    paragraphs=[]
    for i,c in enumerate(state['development']['candidates']):
        argument=letter['leadership'][f'L{i+1:02d}'].strip()
        detail=decision_heading(c,state)+' '+argument
        if c.get('suggested_ranking')=='Category pending':
            # v1.0.134: the heading already prints the action for a candidacy to document or to
            # develop; printing it again doubled the paragraph.
            repeated=c.get('candidacy_state') in ('under_documented','development_potential') and str(c.get('recommended_action') or '').strip()
            detail+=' Criterio pendiente: '+c['category_missing_criterion']+('' if repeated else ' Acción: '+c['recommended_action'])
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
