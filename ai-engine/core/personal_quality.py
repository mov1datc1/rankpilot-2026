"""Source-sized personal arguments shared by B9, Audit and their validators."""
import re
from pydantic import BaseModel, Field
from typing import Literal

PERSONAL_QUALITY_CONTRACT = 'complete-personal-case-v1'


class CategoryAssessment(BaseModel):
    decision: Literal['supported', 'pending', 'not_proposed']
    criterion: Literal['up_and_coming_growth', 'associate_distinction', 'established_individual', 'pending', 'not_proposed']
    career_stage_evidence: list[str] = Field(description='Exact original profile or personally attributed mandate passages supporting career stage. Missing ranking-search results are not career-stage evidence.')
    growth_evidence: list[str] = Field(description='For Up and Coming, exact own-source evidence of contribution to practice growth/developing reputation, not merely absence from a ranking table. Empty where that criterion is not established.')
    career_stage_assessment: str
    alternative_category: str = Field(description='One plausible alternative category or Category pending; never invent a verified current ranking.')
    alternative_comparison: str = Field(description='Why the proposed category is better supported than this alternative for this individual, addressing career maturity and actual evidence.')
    counterevidence: str = Field(description='Address contrary source facts, including established leadership, experience and professional offices, rather than applying one category uniformly.')


def required_personal_matters(package, strategy, candidate):
    """All core mandates personally led, plus substantive claimed own work.

    Team lists do not become personal leadership. Reservations remain eligible;
    an arbitrary two-link ceiling must not erase material attributed work.
    """
    from core.role_evidence import role_names_person_exactly, matter_names_person, team_listing_quote
    from core.editorial_execution import public_bio_included
    if not public_bio_included(package, candidate):
        return []
    register = {m['id']: m for m in package.get('matters', [])}
    eligible = {d['matter_id'] for d in strategy.get('matters', []) if d.get('disposition') in ('core', 'reserve')}
    required = []
    for decision in strategy.get('matters', []):
        matter = register.get(decision.get('matter_id'), {})
        if decision.get('disposition') == 'core' and any(
            role_names_person_exactly(candidate.get('name'), matter.get(k)) for k in ('leadPartner', 'lead_partner')):
            required.append(decision['matter_id'])
    for support in candidate.get('supporting_matters', []):
        mid = support.get('matter_id'); matter = register.get(mid, {})
        if mid in eligible and matter_names_person(candidate.get('name'), matter) and not team_listing_quote(
            candidate.get('name'), support.get('source_quote'), matter):
            required.append(mid)
    return list(dict.fromkeys(required))


def own_register_quote(name, quote, package):
    """v1.0.115: a literal register passage that itself names this lawyer is own
    evidence even when that matter is not one of the selected supports. Forms
    shorten names ("Ana Ruiz" for Ana Ruiz Soto): at least the first two name
    words must appear together in the quote, and no other roster lawyer may
    share them."""
    from core.role_evidence import identity
    from core.editorial_development import bind_quote
    words = identity(name).split()
    text = identity(quote)
    prefix = next((' '.join(words[:n]) for n in range(len(words), 1, -1)
                   if re.search(r'(?<!\w)' + re.escape(' '.join(words[:n])) + r'(?!\w)', text)), None)
    if not prefix:
        return False
    for other in package.get('lawyers', []):
        other_id = identity(other.get('name') or other.get('fullName'))
        if other_id and other_id != identity(name) and (other_id + ' ').startswith(prefix + ' '):
            return False
    return any(bind_quote(quote, matter) for matter in package.get('matters', []))


def own_directory_commentary(name, literal, package):
    """v1.0.115: official commentary retrieved for THIS lawyer's own verified
    directory profile is evidence about this lawyer, never about another."""
    from core.role_evidence import identity
    research = ((package.get('ranking_verification') or {}).get('profile_research') or {})
    for profile in research.get('profiles') or []:
        subject = profile.get('subject') or {}
        if profile.get('status') != 'retrieved' or subject.get('kind') != 'individual' or identity(subject.get('name')) != identity(name):
            continue
        if any(literal in ' '.join(str(item.get('text') or '').split()) for item in profile.get('commentary') or []):
            return True
    return False


OWN_SOURCE_FIELDS = ('bio', 'comments', 'standout_work', 'standoutWork', 'credentials', 'professional_roles', 'name', 'fullName', 'role')


def own_category_quote(candidate, quote, package, person, register, required):
    """A passage that is literally this lawyer's own: their profile, a mandate of theirs,
    their register statements or the official commentary on their own directory profile."""
    from core.editorial_development import bind_quote
    literal = ' '.join(str(quote or '').split())
    if not literal:
        return False
    own_sources = [register[mid] for mid in required if mid in register]
    own_sources += [register[s['matter_id']] for s in candidate.get('supporting_matters', []) if s.get('matter_id') in register]
    return bool(any(literal in ' '.join(str(person.get(k) or '').split()) for k in OWN_SOURCE_FIELDS)
                or any(bind_quote(quote, matter) for matter in own_sources)
                or own_register_quote(candidate.get('name'), quote, package)
                or own_directory_commentary(candidate.get('name'), literal, package))


def settle_category_evidence(package, strategy, proposal):
    """The known answer in code (v1.0.133): a passage of the internal category assessment that
    is not literally the lawyer's own is not evidence, and it is removed before validation.

    These lists are never printed. A paraphrase in them ("X is a Senior Partner and one of
    the two department heads") was rejected at every validation and, with no repairer for it
    since v1.0.131, ended a real job as failed. The test is the validator's own, so a passage
    it accepts is never removed. A nominated lawyer left with no career-stage passage keeps
    the title of their own profile, which is literal; the rest of the assessment is untouched."""
    if proposal.get('personal_quality_contract') != PERSONAL_QUALITY_CONTRACT:
        return proposal
    from core.role_evidence import identity
    roster = {identity(p.get('name') or p.get('fullName')): p for p in package.get('lawyers', [])}
    register = {m['id']: m for m in package.get('matters', [])}
    for candidate in proposal.get('candidates', []):
        assessment = candidate.get('category_assessment')
        if not isinstance(assessment, dict):
            continue
        person = roster.get(identity(candidate.get('name')), {})
        required = required_personal_matters(package, strategy, candidate)
        removed = False
        for field in ('career_stage_evidence', 'growth_evidence'):
            quotes = assessment.get(field)
            if isinstance(quotes, list):
                kept = [q for q in quotes if isinstance(q, str) and own_category_quote(candidate, q, package, person, register, required)]
                removed = removed or (field == 'career_stage_evidence' and len(kept) < len(quotes))
                assessment[field] = kept
        title = ' '.join(str(person.get('role') or '').split())
        if removed and assessment.get('career_stage_evidence') == [] and title:
            assessment['career_stage_evidence'] = [title]
    return proposal


def personal_quality_errors(package, strategy, proposal, final_stage=None):
    if final_stage is None:
        from core.finale import governs
        final_stage = governs(proposal)
    if proposal.get('personal_quality_contract') != PERSONAL_QUALITY_CONTRACT:
        return []
    from core.role_evidence import identity
    from core.editorial_development import bind_quote
    roster = {identity(p.get('name') or p.get('fullName')): p for p in package.get('lawyers', [])}
    register = {m['id']: m for m in package.get('matters', [])}
    errors = []
    for index, candidate in enumerate(proposal.get('candidates', [])):
        prefix = f'Calidad personal candidates/{index}: '
        required = required_personal_matters(package, strategy, candidate)
        linked = {link.get('matter_id') for link in candidate.get('submission_case_coverage', [])}
        # v1.0.131: a final-stage B9 proves the case with at most three mandates;
        # depth and every-mandate coverage belong to the construction-era B9.
        if not final_stage:
            from core.biography_depth import biography_depth_errors
            errors.extend(prefix + error for error in biography_depth_errors(package, proposal, index))
        if not final_stage and set(required) - linked:
            errors.append(prefix + 'B9 omite trabajo material personalmente atribuido: ' + ', '.join(mid for mid in required if mid not in linked))
        if len(candidate.get('submission_bio', '').split()) > 1000:
            errors.append(prefix + 'B9 excede 1.000 palabras; condensar repeticiones conservando contribuciones y credenciales.')
        assessment = candidate.get('category_assessment')
        try:
            assessment = CategoryAssessment.model_validate(assessment).model_dump()
        except Exception:
            errors.append(prefix + 'Falta evaluación explícita del criterio y madurez de categoría.')
            continue
        person = roster.get(identity(candidate.get('name')), {})
        for field in ('career_stage_evidence', 'growth_evidence'):
            for quote_index, quote in enumerate(assessment[field]):
                if not own_category_quote(candidate, quote, package, person, register, required):
                    errors.append(prefix + 'La categoría requiere evidencia propia literal, no otra persona ni una búsqueda sin coincidencia. '
                                  + f'Campo category_assessment/{field}/{quote_index}; cita rechazada: {quote!r}. '
                                  + 'Copia un fragmento exacto de la fuente propia, sin completar ni parafrasear su puntuación.')
        if not all(str(assessment.get(key) or '').strip() for key in ('career_stage_assessment','counterevidence','alternative_category','alternative_comparison')):
            errors.append(prefix + 'La categoría debe contrastar etapa profesional y evidencia contraria.')
        label = re.sub(r'[^a-z]', '', str(candidate.get('suggested_ranking', '')).casefold())
        nominated = candidate.get('recommendation') == 'present' and label != 'categorypending'
        if assessment['decision']=='pending' and (label!='categorypending' or not str(candidate.get('category_missing_criterion') or '').strip() or not str(candidate.get('recommended_action') or '').strip()):
            errors.append(prefix + 'La categoría pendiente requiere criterio pendiente y acción concreta coherentes.')
        if nominated and (assessment['decision'] != 'supported' or not assessment['career_stage_evidence']):
            errors.append(prefix + 'Una categoría propuesta necesita criterio sustentado o debe quedar pendiente con su acción.')
        if nominated and label == 'upandcoming' and (assessment['criterion'] != 'up_and_coming_growth' or not assessment['growth_evidence']):
            errors.append(prefix + 'Up and Coming requiere evidencia positiva del criterio de crecimiento/reputación, no falta de ranking.')
    return errors
