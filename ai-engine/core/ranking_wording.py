"""The one text of a lawyer's or a firm's ranking position and of its official check (v1.0.131).

Root-cause inventory: this wording lived in several modules and each fix (v1.0.109, v1.0.112,
v1.0.127) reached one of them. Every Audit writer and renderer reads it from here. The firm's
declaration is a fact of the case and is read from the profile, never from generated text.
"""
import re

VERIFIED=('verified_match','verified_observation','verified_mismatch')
# v1.0.127 (Ángela, Public Law): the Audit wrote "the scoped query found no exact
# match" when the official table was unavailable. The check sentence now follows
# the real status of that lawyer's query.
_CHECK={'not_found':'la consulta acotada no encontró una coincidencia exacta de persona y firma, lo que no confirma ni descarta esa posición',
        'unavailable':'la verificación oficial no estuvo disponible, lo que no confirma ni descarta esa posición'}
_BAND=re.compile(r'\bBand\s*\d|\bSenior\s+Statesp\w*|\bUp\s+and\s+Coming|\bAssociates?\s+to\s+watch|\bStar\s+Associates?|\bEminent\s+Practitioner',re.I)


def check(status):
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


def current_position(text,status=None):
    """Spanish wording of the current-ranking field; never asserts a ranking.

    The firm's declaration is a fact of the case (Ángela, Public Law 27-11): it is
    stated as the firm's declaration, and the official check only confirms it."""
    value=' '.join(str(text or '').split()).rstrip('.')
    if not value:return 'sin verificación disponible' if not status else 'sin posición declarada; '+check(status)
    if status in VERIFIED:return value
    if re.search(r'\b(?:not ranked|unranked|no rankead\w*)\b',value,re.I):
        return 'la firma lo declara sin ranking; '+check(status)
    band=_BAND.search(value)
    if band and status:
        return 'la firma lo declara en '+band.group(0)+'; '+check(status)
    if re.match(r'\s*(?:declared\s+as\s+)?ranked\b',value,re.I) or (
            re.search(r'\bdeclar\w*',value,re.I) and re.search(r'\branked\b',value,re.I)):
        return 'la firma lo declara rankeado, sin indicar categoría; '+check(status)
    # v1.0.109: an English generated "no ... ranking ... verified" sentence is
    # printed in Spanish inside the Spanish Audit.
    if re.search(r'\b(?:no current ranking|sin ranking)\b',value,re.I) or (
            re.search(r'\b(?:no|not|none)\b',value,re.I) and re.search(r'\b(?:ranking|ranked|rank)\b',value,re.I)
            and re.search(r'\b(?:is|are|was|the|current|verified|supplied|found|individual)\b',value,re.I)
            and not re.search(r'\b(?:se|una|la|el|de|en|que)\b',value,re.I)):
        return 'sin ranking declarado; '+check(status)
    return value



def declared(package, name):
    """The firm's own declaration of this lawyer's present position, from the profile."""
    from core.role_evidence import identity
    for p in (package or {}).get('lawyers', []):
        if identity(p.get('name') or p.get('fullName')) == identity(name):
            return p.get('current_ranking') or p.get('currentRank') or p.get('currentRanking')
    return None


def visible_status(text):
    """A raw status code never reaches a reader."""
    return re.sub(r'\bnot_found\b', 'sin coincidencia exacta en la consulta', str(text or ''))


def firm_check(status):
    """The sentence after the firm's declared position (Audit, executive assessment)."""
    if status == 'not_found':
        return (' La consulta acotada no encontró una coincidencia exacta en la tabla consultada; '
                'eso no confirma ni descarta reconocimiento en otras prácticas o ediciones.')
    if status == 'unavailable':
        return ' La verificación oficial no estuvo disponible; eso no confirma ni descarta la posición declarada.'
    return ' La posición no está verificada contra la tabla oficial.' if status else ''
