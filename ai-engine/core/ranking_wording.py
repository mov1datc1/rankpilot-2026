"""The one text of a lawyer's or a firm's ranking position and of its official check (v1.0.131).

Root-cause inventory: this wording lived in several modules and each fix (v1.0.109, v1.0.112,
v1.0.127) reached one of them. Every Audit writer and renderer reads it from here. The firm's
declaration is a fact of the case and is read from the profile, never from generated text.
"""
import re

VERIFIED=('verified_match','verified_observation','verified_mismatch')
# v1.0.134 (norm, the three records): the Audit states the position, never the mechanics of the
# search. Until v1.0.133 these sentences were "la consulta acotada no encontró una coincidencia
# exacta ..., lo que no confirma ni descarta esa posición", which the editorial owner rejected
# as an execution log. Recovering a ranking is the tool's research, so what is pending is said
# to be pending for Rankings Decoded and is never asked of the firm.
PENDING='su categoría vigente está pendiente de recuperar por Rankings Decoded'
_CHECK={'not_found':'no figura en la tabla del directorio para esta práctica',
        'unavailable':PENDING}
_BAND=re.compile(r'\bBand\s*\d|\bSenior\s+Statesp\w*|\bUp\s+and\s+Coming|\bAssociates?\s+to\s+watch|\bStar\s+Associates?|\bEminent\s+Practitioner',re.I)


def check(status):
    if status in _CHECK:return _CHECK[status]
    return PENDING


def verification_status(state,name):
    """Status of the official query for this lawyer, as the research recorded it."""
    from core.role_evidence import identity
    research=((state or {}).get('package') or {}).get('ranking_verification') or {}
    for row in research.get('individuals') or []:
        if isinstance(row,dict) and identity(row.get('lawyer_name'))==identity(name):
            return str(row.get('status') or '') or None
    return None


def observed_band(state,name):
    """The category the official table gives this lawyer, when the research verified it."""
    from core.role_evidence import identity
    research=((state or {}).get('package') or {}).get('ranking_verification') or {}
    for row in research.get('individuals') or []:
        if isinstance(row,dict) and identity(row.get('lawyer_name'))==identity(name) and str(row.get('status') or '') in VERIFIED:
            band=' '.join(str(row.get('observed_band') or '').split())
            return band or None
    return None


def directory_record(state,name):
    """Spanish clauses with what the official directory adds about this lawyer (v1.0.135)."""
    from core.role_evidence import identity
    research=((state or {}).get('package') or {}).get('ranking_verification') or {}
    row=next((r for r in research.get('individuals') or [] if isinstance(r,dict) and identity(r.get('lawyer_name'))==identity(name)),None)
    if not row:return ''
    clauses=[]
    if row.get('years_ranked') and str(row.get('status') or '') in VERIFIED:
        # v1.0.137: years of recognition, in any band; the source gives no band for a past year.
        clauses.append(str(row['years_ranked'])+' años en el directorio'+(', desde '+str(row['ranked_since']) if row.get('ranked_since') else '')
                       +(', sin interrupción' if row.get('ranked_continuously') else ''))
    for other in row.get('other_rankings') or []:
        clauses.append(str(other.get('category'))+' en '+str(other.get('practice'))+' ('+str(other.get('jurisdiction'))+')'
                       +(', '+str(other['years_ranked'])+' años en el directorio' if other.get('years_ranked') else ''))
    return '; '.join(clauses)


def current_position(text,status=None):
    """Spanish wording of the current-ranking field; never asserts a ranking.

    The firm's declaration is a fact of the case (Ángela, Public Law 27-11): it is
    stated as the firm's declaration, and the official check only confirms it."""
    value=' '.join(str(text or '').split()).rstrip('.')
    if not value:return 'sin posición declarada por la firma' if status!='not_found' else 'sin posición declarada por la firma; '+check(status)
    if status in VERIFIED:return value
    if re.search(r'\b(?:not ranked|unranked|no rankead\w*)\b',value,re.I):
        return 'sin ranking: así lo declara la firma y '+check(status) if status=='not_found' else 'sin ranking, según declara la firma'
    band=_BAND.search(value)
    if band and status:
        return 'la firma lo declara en '+band.group(0)+'; '+('la tabla del directorio para esta práctica no lo lista y '+PENDING if status=='not_found' else PENDING)
    if re.match(r'\s*(?:declared\s+as\s+)?ranked\b',value,re.I) or (
            re.search(r'\bdeclar\w*',value,re.I) and re.search(r'\branked\b',value,re.I)):
        return 'la firma lo declara rankeado; '+PENDING
    # v1.0.109: an English generated "no ... ranking ... verified" sentence is
    # printed in Spanish inside the Spanish Audit.
    if re.search(r'\b(?:no current ranking|sin ranking)\b',value,re.I) or (
            re.search(r'\b(?:no|not|none)\b',value,re.I) and re.search(r'\b(?:ranking|ranked|rank)\b',value,re.I)
            and re.search(r'\b(?:is|are|was|the|current|verified|supplied|found|individual)\b',value,re.I)
            and not re.search(r'\b(?:se|una|la|el|de|en|que)\b',value,re.I)):
        return 'sin ranking declarado'+('; '+check(status) if status=='not_found' else '')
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
    return re.sub(r'\bnot_found\b', 'no figura en la tabla del directorio', str(text or ''))


def firm_check(status, declared=''):
    """The sentence after the firm's declared position (Audit, executive assessment)."""
    ranked = bool(_BAND.search(str(declared))) or (bool(re.search(r'\branked\b', str(declared), re.I))
                                                  and not re.search(r'\b(?:not ranked|unranked)\b', str(declared), re.I))
    if status == 'not_found':
        return (' La tabla vigente del directorio para esta práctica y jurisdicción no la lista; Rankings Decoded debe '
                'contrastar la edición, la práctica y la jurisdicción de esa posición.' if ranked
                else ' La firma no figura en la tabla vigente del directorio para esta práctica y jurisdicción.')
    if status:
        return ' La posición vigente está pendiente de recuperar por Rankings Decoded.'
    return ''
