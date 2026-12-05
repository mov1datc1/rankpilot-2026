"""Evidence-based ranking verification. No inferred absence; a person is matched only
inside their own firm, and never when two listed people could be the one supplied."""
import re
import json
import hashlib
import copy
import unicodedata
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse
from utils.benchmark_scraper import scrape_rankings, _normalize_practice_area, table_practice, _get_url_config

MATCHING = 'ranking-match-v3'  # v3 (v1.0.135): peers by band, every ranking of a lawyer, the firm's roster


def normalize(value):
    text = unicodedata.normalize('NFKD', str(value or '')).casefold()
    text = ''.join(c for c in text if not unicodedata.combining(c)).replace('&', ' and ')
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', text).split())


GENERIC_RANKED = re.compile(r'(?:ranked|rankead[oa]|yes|y|s[ií])', re.I)


def same_person(supplied, listed):
    """One person written with a surname or a middle name more or less.

    v1.0.132: the firm writes "Ana Ruiz" and the directory lists "Ana Ruiz Soto" (or the
    reverse); exact equality answered "not found" for lawyers the table did list. Same
    first name, at least two words on each side, and every word of the shorter form in
    the longer one. Initials are ignored. The caller restricts it to the same firm."""
    a = [w for w in normalize(supplied).split() if len(w) > 1]
    b = [w for w in normalize(listed).split() if len(w) > 1]
    if len(a) < 2 or len(b) < 2 or a[0] != b[0]:
        return False
    return set(a) <= set(b) or set(b) <= set(a)


def compare_claim(firm, directory, practice, jurisdiction, claimed_band, edition, benchmark):
    result = {'status':'unavailable', 'declared_band':claimed_band or None,
              'requested_edition':str(edition or ''), 'firm_name':firm, 'directory':directory,
              'practice_area':practice, 'jurisdiction':jurisdiction, 'observed_band':None,
              'checked_at':datetime.now(timezone.utc).isoformat(),
              'message':'No se pudo verificar el ranking en una fuente oficial; no significa que la firma no esté rankeada.'}
    if not benchmark:
        return result
    result['evidence'] = {key:benchmark.get(key) for key in ('source_url','content_sha256','scraped_at','edition','guide','observed_practice','observed_jurisdiction','parser_version')}
    expected_source = 'chambers' if 'chambers' in directory.lower() else 'legal500' if '500' in directory else None
    host = urlparse(benchmark.get('source_url') or '').hostname
    if not expected_source or benchmark.get('source') != expected_source or host not in {expected_source+'.com','www.'+expected_source+'.com'} or not benchmark.get('content_sha256') or benchmark.get('parser_version') != 'ranking-evidence-v1':
        return result
    try:
        fetched = datetime.fromisoformat(benchmark['scraped_at'].replace('Z','+00:00'))
        age = datetime.now(timezone.utc) - fetched
        if not timedelta(0) <= age <= timedelta(days=1):
            result.update(status='stale',message='La evidencia de ranking está vencida; hay que volver a consultar la fuente oficial.')
            return result
    except (KeyError, ValueError, TypeError):
        return result
    if normalize(_normalize_practice_area(benchmark.get('observed_practice') or '')) != normalize(_normalize_practice_area(table_practice(directory, practice))) or normalize(benchmark.get('observed_jurisdiction')) != normalize(jurisdiction):
        result.update(status='scope_mismatch',message='La página no acredita la práctica y el país solicitados.')
        return result
    matches = [f for f in benchmark.get('firms',[]) if normalize(f.get('name')) == normalize(firm) and normalize(firm)]
    is_unranked = not claimed_band or bool(re.search(r'^(?:unranked|not ranked|sin ranking|none|n/?a|primera inclusi[oó]n|first-time candidate)$', str(claimed_band).strip(), re.I))
    dir_label = 'Chambers' if 'chambers' in directory.lower() else 'The Legal 500' if '500' in directory.lower() else directory
    if not matches:
        # A search/cache miss is not exhaustive evidence of an unranked status.
        result.update(
            status='not_found',
            message=(f"No se encontró una coincidencia exacta de la firma en la tabla consultada de {practice} ({jurisdiction}) en {dir_label}. "
                     'Esto no acredita ausencia de reconocimiento en otras prácticas o ediciones.' if is_unranked else
                     f"Declaraste posición ({claimed_band}), pero no se encontró una coincidencia exacta en la tabla consultada de {practice} ({jurisdiction}) en {dir_label}. Revisa la identidad o el alcance consultado.")
        )
        return result
    if len(matches) != 1:
        result.update(status='ambiguous',message='Hay más de una coincidencia; se necesita resolver la identidad de la firma.')
        return result
    match = matches[0]
    result.update(observed_band=match.get('band'), matched_firm=match.get('name'))
    result['evidence'].update(profile_path=match.get('profile_path'), organisation_id=match.get('organisation_id'))
    current_table = str(edition).lower() == 'current'
    result['comparison_scope'] = 'current_table_as_of_retrieval' if current_table else 'named_edition'
    if not current_table and (not benchmark.get('edition') or not edition):
        result.update(status='edition_required',message='Se observó una posición en la tabla, pero falta acreditar la edición o indicar cuál se desea comparar.')
        return result
    if not current_table and str(edition) != str(benchmark['edition']):
        result.update(status='edition_mismatch',message='La edición encontrada no coincide con la declarada; no se comparan como si fueran el mismo ranking.')
        return result
    if is_unranked:
        result.update(
            status='verified_mismatch',
            message=f"Discrepancia detectada: colocaste la firma como unranked, pero la revisión oficial en {dir_label} confirma que figura en {match.get('band')} para {practice} ({jurisdiction}). Puedes definir o confirmar esta posición."
        )
    elif not claimed_band:
        result.update(status='verified_observation',message=f"Posición oficial observada ({match.get('band')}) para esta firma, práctica, país y edición; no había una banda declarada para comparar.")
    elif GENERIC_RANKED.fullmatch(str(claimed_band).strip()):
        # v1.0.132: "Ranked" declared and a category observed is a confirmation. Comparing the
        # two texts reported a discrepancy for every lawyer the table did confirm.
        result.update(status='verified_match',message=f"La posición declarada (rankeado) queda confirmada por la tabla oficial en {dir_label}: {match.get('band')} para {practice} ({jurisdiction}).")
    elif normalize(claimed_band) == normalize(match.get('band')):
        result.update(status='verified_match',message=f"La posición declarada ({claimed_band}) coincide con la tabla oficial en {dir_label} para {practice} ({jurisdiction}).")
    else:
        result.update(status='verified_mismatch',message=f"Discrepancia detectada: se declaró {claimed_band}, pero la tabla oficial en {dir_label} confirma {match.get('band')} para {practice} ({jurisdiction}). Puedes definir o confirmar esta posición.")
    if current_table:
        result['message'] += ' Comparación con la tabla pública actual consultada.'
    return result


def compare_individual_claim(lawyer, firm, directory, practice, jurisdiction, edition, benchmark):
    """Individual identity + employer + scope. A department band is never reused."""
    name = lawyer.get('name') or lawyer.get('fullName') or ''
    claimed = lawyer.get('current_ranking') or lawyer.get('currentRanking')
    colleagues = [item for item in (benchmark or {}).get('individuals', [])
                  if normalize(item.get('firm')) == normalize(firm) and normalize(firm) and normalize(name)]
    exact = [item for item in colleagues if normalize(item.get('name')) == normalize(name)]
    # The exact name wins; otherwise the same person with a surname more or less. Two
    # listed colleagues that fit the supplied name stay "ambiguous": nobody is chosen.
    candidates = exact or [item for item in colleagues if same_person(name, item.get('name'))]
    individual_benchmark = None
    if benchmark:
        editions = {str(item['edition']) for item in candidates if item.get('edition')}
        individual_benchmark = {**benchmark,
            'edition': next(iter(editions)) if len(editions) == 1 else None,
            'firms': [{**item, 'name': name, 'listed_name': item.get('name'), 'organisation_id': None} for item in candidates]}
    result = compare_claim(name, directory, practice, jurisdiction, claimed, edition, individual_benchmark)
    result['lawyer_name'] = name
    result['firm_name'] = firm
    result['subject_type'] = 'individual'
    if len(candidates) == 1 and result.get('observed_band'):
        result['observed_name'] = candidates[0].get('name')
        if candidates[0].get('years_ranked'):
            result['years_ranked'] = candidates[0]['years_ranked']
        if not exact:
            result['identity_basis'] = 'official_table_same_firm'
    dir_label = 'Chambers' if 'chambers' in directory.lower() else 'The Legal 500' if '500' in directory.lower() else directory
    if result['status'] == 'verified_unranked':
        result['message'] = f"El abogado se declaró como sin ranking (Unranked) y la consulta oficial en {dir_label} confirma que no figura en las bandas individuales de esta tabla."
    elif result['status'] == 'not_found':
        result['message'] = 'No se verificó una coincidencia exacta de persona y firma en esta tabla. No acredita ausencia de ranking en otras prácticas o ediciones.'
    elif result['status'].startswith('verified'):
        result['message'] = 'Observación individual limitada a la persona, firma, práctica, país y edición indicados. No acredita una banda del departamento ni de otra práctica.'
    return result


def research_scope(package):
    fields={k:package.get(k) for k in ('firm_name','directory','practice_area','ranking_jurisdiction','jurisdiction','current_band','ranking_edition')}
    fields['lawyers']=[{k:l.get(k) for k in ('name','fullName','current_ranking','currentRanking','url')} for l in package.get('lawyers',[])]
    # A snapshot read with the earlier matching is never reused as today's research.
    fields['matching']=MATCHING
    return hashlib.sha256(json.dumps(fields,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def verify_ranking_claim(package, previous=None):
    from utils.ranking_profiles import research_profiles, VERSION
    scope_key=research_scope(package)
    if previous and previous.get('research_scope')==scope_key and previous.get('profile_research',{}).get('version')==VERSION:
        try:
            age=datetime.now(timezone.utc)-datetime.fromisoformat(previous['checked_at'])
            if timedelta(0)<=age<timedelta(days=1):
                reused=copy.deepcopy(previous);reused['research_execution']='reused_current_scoped_snapshot';return reused
        except (KeyError,ValueError,TypeError):pass
    args = (package.get('firm_name',''), package.get('directory',''), package.get('practice_area',''),
            package.get('ranking_jurisdiction') or package.get('jurisdiction',''),
            package.get('current_band'), package.get('ranking_edition'))
    try:
        benchmark = scrape_rankings(args[1],args[2],args[3],ttl_days=1)
    except Exception:
        benchmark = None
    result = compare_claim(*args, benchmark)
    if not benchmark:
        # Two different limitations of the tool, never a finding about the firm: the
        # catalogue has no table for this practice and country, or the source did not answer.
        result['unavailable_reason'] = 'source_unreachable' if _get_url_config(args[1],args[2],args[3]) else 'no_catalogued_table'
    # Reuse the same downloaded table for every candidate; no extra model/search
    # request per person and no speculative worldwide ranking inference.
    # A newcomer need not have its own ranking to research the scoped market.
    firms=(benchmark or {}).get('firms',[])
    table_probe=compare_claim(firms[0].get('name',''),args[1],args[2],args[3],None,args[5],benchmark) if firms else {}
    result['table_scope_verified']=table_probe.get('status','').startswith('verified')
    result['market_context'] = market_context(result, benchmark)
    result['individuals'] = [compare_individual_claim(lawyer, args[0], args[1], args[2], args[3], args[5], benchmark)
                             for lawyer in package.get('lawyers', [])]
    subjects=[]
    own=next((f for f in firms if normalize(f.get('name'))==normalize(args[0])),None)
    if result.get('table_scope_verified'):
        if own and own.get('profile_path'):subjects.append({**own,'kind':'firm'})
        peers=[f for f in firms if normalize(f.get('name'))!=normalize(args[0])]
        def band_number(value):
            match=re.search(r'\d+',str(value or ''))
            return int(match.group()) if match else 99
        # v1.0.135 (norm, competitive intelligence): the direct competitors are the firms of the
        # same band and of the band immediately above. For a firm that is not in the table the
        # reference is the band a new entrant joins, the lowest one. Until v1.0.134 three firms
        # were read, whichever came first.
        subjects.extend({**f,'kind':'competitor'} for f in direct_competitors(own, peers) if f.get('profile_path'))
    for person in result['individuals']:
        if person['status'].startswith('verified') and person.get('evidence',{}).get('profile_path'):
            subjects.append({'name':person['lawyer_name'],'firm':args[0],'kind':'individual','profile_path':person['evidence']['profile_path'],
                             **({'identity_basis':person['identity_basis']} if person.get('identity_basis') else {})})
    for lawyer in package.get('lawyers',[]):
        url=lawyer.get('url','')
        if url and not any(s.get('kind')=='individual' and normalize(s.get('name'))==normalize(lawyer.get('name') or lawyer.get('fullName')) for s in subjects):
            from utils.ranking_profiles import official_url
            try:path=official_url(url)
            except ValueError:continue
            subjects.append({'name':lawyer.get('name') or lawyer.get('fullName'),'firm':args[0],'kind':'individual','profile_path':path,'identity_basis':'source_supplied_official_profile'})
    result['profile_research']=research_profiles(subjects,args[2],args[3],args[5])
    for person in result['individuals']:
        profile=next((p for p in result['profile_research'].get('profiles',[]) if p.get('subject',{}).get('kind')=='individual' and p['subject']['name']==person['lawyer_name'] and p.get('status') in ('retrieved','no_editorial_commentary') and p.get('observed_band')),None)
        if profile and not person['status'].startswith('verified'):
            declared=person.get('declared_band')
            status='verified_observation' if not declared or normalize(declared)=='ranked' else 'verified_match' if normalize(declared)==normalize(profile['observed_band']) else 'verified_mismatch'
            person.update(status=status,observed_band=profile['observed_band'],evidence={k:profile.get(k) for k in ('source_url','content_sha256','retrieved_at','edition','practice_area','jurisdiction','parser_version','observed_name')},message='Observación individual del perfil oficial vinculado en la fuente, con identidad, firma, práctica, país y edición reconciliados.')
    # v1.0.135: what the official profiles state beyond the practice researched.
    scoped=lambda r:normalize(_normalize_practice_area(r.get('practice') or ''))==normalize(_normalize_practice_area(table_practice('chambers',args[2]))) and normalize(r.get('jurisdiction'))==normalize(args[3])
    for person in result['individuals']:
        profile=next((p for p in result['profile_research'].get('profiles',[]) if p.get('subject',{}).get('kind')=='individual'
                      and p['subject']['name']==person['lawyer_name'] and isinstance(p.get('person'),dict)),None)
        if not profile:continue
        record=profile['person']
        here=[r for r in record['rankings'] if scoped(r)]
        other=[r for r in record['rankings'] if not scoped(r)]
        if here and here[0].get('years_ranked') and not person.get('years_ranked'):person['years_ranked']=here[0]['years_ranked']
        if record.get('first_year'):person['ranked_since']=record['first_year']
        if record.get('continuous') is not None:person['ranked_continuously']=bool(record['continuous'])
        if other:person['other_rankings']=[{k:r.get(k) for k in ('practice','jurisdiction','category','years_ranked')} for r in other]
        person['official_name']=record.get('name')
    recognition_years(result)
    roster=next((p['firm_roster'] for p in result['profile_research'].get('profiles',[]) if p.get('firm_roster')),[])
    if roster:result['firm_roster']=roster
    result.update(research_scope=scope_key,research_execution='retrieved_table_and_profiles')
    return result


def recognition_years(result):
    """v1.0.137: the years in which the directory has ranked the firm and each direct competitor
    in this table, as their official profiles list them. Years of recognition, never years in
    a band: the source publishes no band for a past year."""
    context=result.get('market_context') or {}
    by_name={}
    for profile in (result.get('profile_research') or {}).get('profiles') or []:
        subject=profile.get('subject') or {}
        if subject.get('kind') in ('firm','competitor') and isinstance(profile.get('recognition'),dict) and profile['recognition']:
            by_name[(subject.get('kind'),normalize(subject.get('name')))]=profile['recognition']
    for peer in context.get('competitors') or []:
        found=by_name.get(('competitor',normalize(peer.get('name'))))
        if found:peer['recognition']=found
    own=by_name.get(('firm',normalize(result.get('firm_name'))))
    if own:context['firm_recognition']=own
    if by_name or any(p.get('years_ranked') for p in result.get('individuals') or []):
        context['band_history']='not_published'
    return result


def _band_number(value):
    match=re.search(r'\d+',str(value or ''))
    return int(match.group()) if match else None


def direct_competitors(own, peers, cap=8):
    """Firms of the reference band and of the band immediately above, each with the reason."""
    bands=sorted({b for b in (_band_number(f.get('band')) for f in peers) if b is not None})
    if not bands:return []
    reference=_band_number((own or {}).get('band')) or bands[-1]
    above=max([b for b in bands if b<reference],default=None)
    reason={reference:'same band' if own else 'entry band'}
    if above is not None:reason[above]='band above'
    chosen=[{**f,'comparison':reason[_band_number(f.get('band'))]} for f in peers if _band_number(f.get('band')) in reason]
    chosen.sort(key=lambda f:(0 if _band_number(f.get('band'))==reference else 1))
    return chosen[:cap]


def market_context(verification, benchmark):
    """Expose verified table evidence; no fabricated profiles, trajectory or gaps."""
    valid = verification.get('status', '').startswith('verified') or verification.get('table_scope_verified') is True
    if not valid:
        return {'status': 'unavailable', 'competitors': [], 'limitations': ['No matched, current, scoped table observation for this firm. Do not claim market calibration.']}
    firms = (benchmark or {}).get('firms', [])
    own = normalize(verification.get('firm_name'))
    peers = [f for f in firms if normalize(f.get('name')) != own]
    own_row = next((f for f in firms if normalize(f.get('name')) == own), None)
    # v1.0.135 (norm: information retrieved and not used is a critical error). The table that
    # was downloaded also lists the ranked lawyers by category with their years ranked, names
    # the categories this table uses and carries the directory's overview of the market; until
    # v1.0.134 only the firms' names and bands reached the analysis.
    bands = {}
    for f in firms:
        bands.setdefault(str(f.get('band') or ''), []).append(f.get('name'))
    people = {}
    for person in (benchmark or {}).get('individuals', []):
        people.setdefault(str(person.get('band') or ''), []).append(
            {k: person.get(k) for k in ('name', 'firm', 'years_ranked') if person.get(k) not in (None, '')})
    categories = list(((benchmark or {}).get('structure') or {}).get('individual_categories') or []) or [c for c in people if c]
    chosen = {normalize(f.get('name')): f['comparison'] for f in direct_competitors(own_row, peers)}
    return {'status': 'table_and_universe', 'source': verification.get('evidence'),
            'competitors': [{'name': f.get('name'), 'band': f.get('band'), 'profile_path': f.get('profile_path'),
                             **({'comparison': chosen[normalize(f.get('name'))]} if normalize(f.get('name')) in chosen else {})} for f in peers],
            'firm_bands': [{'band': band, 'firms': names} for band, names in sorted(bands.items(), key=lambda kv: (_band_number(kv[0]) is None, _band_number(kv[0]) or 0, kv[0]))],
            'individual_categories': categories,
            'individuals': [{'category': category, 'lawyers': rows} for category, rows in people.items()],
            'own_lawyers_in_table': [{**{k: p.get(k) for k in ('name', 'years_ranked') if p.get(k) not in (None, '')}, 'category': p.get('band')}
                                     for p in (benchmark or {}).get('individuals', []) if normalize(p.get('firm')) == own and own],
            'firm_in_table': bool(own_row), 'firm_band': (own_row or {}).get('band'),
            **({'market_overview': str(benchmark.get('editorial_summary')).strip()} if (benchmark or {}).get('editorial_summary') else {}),
            'limitations': []}
