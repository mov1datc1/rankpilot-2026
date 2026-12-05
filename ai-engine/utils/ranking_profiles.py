"""Bounded official profile research. Publisher commentary is not firm evidence."""
import hashlib
import html as html_module
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import httpx

# v2 (v1.0.135, norm: research before asking, and use what was retrieved): the official profile
# of a lawyer states every ranking of that lawyer, in every practice, with the years ranked,
# and lists the firm's other ranked lawyers. v1 read the page and kept only the ranking of the
# one practice researched; a lawyer ranked in another practice came back "unresolved" and the
# Audit called that lawyer insufficiently documented.
# v3 (v1.0.137): the official profile lists the YEARS in which a lawyer or a department was
# ranked, never the band of each year. Those years are read for the departments too (they
# were downloaded and discarded) and are kept as what they are: years of recognition in the
# directory. The owner's rule: total years of recognition are not years in a specific band,
# which can be stated only with historical evidence of the band of each year.
VERSION = 'official-profile-evidence-v3'


def recognition(entries, count=None):
    """The years of recognition a profile lists: how many, since when and whether without a
    gap. The source gives no band for any of those years."""
    years = sorted({int(h['year'] if isinstance(h, dict) else h) for h in entries or []
                    if str((h.get('year') if isinstance(h, dict) else h) or '').isdigit()})
    if not years:
        return {}
    return {'years_ranked': count or len(years), 'first_year': years[0], 'last_year': years[-1],
            'continuous': years[-1] - years[0] + 1 == len(years), 'band_of_each_year': 'not_published'}


def person_record(item):
    """Everything the official profile states about this lawyer's recognition."""
    history = [h for h in item.get('rankedHistory') or [] if isinstance(h, dict)]
    years = sorted({int(h['year']) for h in history if str(h.get('year') or '').isdigit()})
    rankings = [{'practice': r.get('practiceAreaName'), 'jurisdiction': r.get('locationName'),
                 'category': r.get('rankDescription') or r.get('rankName'), 'years_ranked': r.get('rankedYearsCount'),
                 'department_ranked': r.get('isDepartmentRanked'), 'guide': r.get('publicationTypeName')}
                for r in item.get('rankings') or [] if isinstance(r, dict) and r.get('practiceAreaName')]
    return {'name': item.get('fullName'), 'firm': item.get('organisationName'), 'years_ranked': item.get('rankedYearsCount'),
            'first_year': years[0] if years else None, 'last_year': years[-1] if years else None, 'rankings': rankings,
            # One guide only: the years of two guides are not one uninterrupted series.
            **({'continuous': years[-1] - years[0] + 1 == len(years)} if years and len({h.get('groupId') for h in history}) == 1 else {}),
            'band_of_each_year': 'not_published'}


def firm_roster(data):
    """The firm's ranked lawyers as the official profile page lists them, in every practice."""
    rows = []
    for body in data:
        if not (isinstance(body, list) and body and isinstance(body[0], dict) and 'displayName' in body[0]):
            continue
        for person in body:
            rank = next((r for r in person.get('ranks') or [] if isinstance(r, dict)), {})
            category = rank.get('rankDescription') or rank.get('rankName')
            if person.get('isRanked') and person.get('displayName') and category:
                row = {'name': person['displayName'], 'practice': person.get('practiceAreaName'), 'jurisdiction': person.get('locationName'),
                       'category': category, 'department_head': bool(person.get('isDepartmentHead'))}
                if row not in rows:
                    rows.append(row)
    return rows


def official_url(path):
    url = urljoin('https://chambers.com/', str(path or ''))
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname not in ('chambers.com', 'www.chambers.com') or parsed.username or parsed.port not in (None,443):
        raise ValueError('Non-official profile URL')
    if not parsed.path.startswith(('/department/', '/lawyer/')):
        raise ValueError('Not an observed department or lawyer profile')
    return url


def fetch_profile(path):
    url = official_url(path)
    with httpx.Client(timeout=20, follow_redirects=False) as client:
        for _ in range(4):
            with client.stream('GET',url) as response:
                if response.is_redirect:
                    url=official_url(urljoin(url,response.headers.get('location','')))
                    continue
                response.raise_for_status()
                chunks=[];size=0
                for chunk in response.iter_bytes():
                    size+=len(chunk)
                    if size>4_000_000:raise ValueError('Profile exceeds bounded size')
                    chunks.append(chunk)
                return b''.join(chunks).decode('utf-8'),url
    raise ValueError('Too many profile redirects')


def bodies(document):
    for script in re.findall(r'<script\b[^>]*>(.*?)</script>',document,re.S|re.I):
        try:state=json.loads(script)
        except (ValueError,TypeError):continue
        if isinstance(state,dict):
            for value in state.values():
                if isinstance(value,dict) and 'b' in value:yield value['b']


def sections(items):
    result=[]
    for section in items or []:
        for part in section.get('content',[]):
            if part.get('locale','en-GB')!='en-GB':continue
            text=' '.join(html_module.unescape(re.sub('<[^>]+>',' ',part.get('body',''))).split())
            if text:result.append({'heading':section.get('heading'),'text':text,'attribution':'Chambers editorial / attributed interview commentary'})
    return result


def parse_profile(document,url,subject,practice,country,edition):
    from utils.ranking_verifier import normalize
    from utils.benchmark_scraper import _normalize_practice_area, table_practice
    data=list(bodies(document))
    individual=subject.get('kind')=='individual'
    candidates=[b for b in data if isinstance(b,dict) and ('fullName' in b and 'rankings' in b if individual else 'departmentProfileUrl' in b)]
    def scope(item):
        return normalize(_normalize_practice_area(item.get('practiceAreaName','')))==normalize(_normalize_practice_area(table_practice('chambers',practice))) and normalize(item.get('locationName'))==normalize(country)
    matches=[];identified=[]
    for item in candidates:
        name=item.get('fullName') if individual else item.get('organisationParentName')
        exact=normalize(name)==normalize(subject['name'])
        supplied=set(normalize(subject['name']).split());observed=set(normalize(name).split())
        linked_variant=individual and subject.get('identity_basis') in ('source_supplied_official_profile','official_table_same_firm') and min(len(supplied),len(observed))>=2 and (supplied<=observed or observed<=supplied)
        if not exact and not linked_variant:continue
        if individual and normalize(item.get('organisationName'))!=normalize(subject.get('firm')):continue
        if individual:identified.append(item)
        rankings=[r for r in item.get('rankings',[]) if scope(r)] if individual else ([item] if scope(item) else [])
        year=item.get('latestPublication',{}).get('year')
        if not rankings or not year or (str(edition).lower()!='current' and str(year)!=str(edition)):continue
        matches.append((item,rankings))
    if len(matches)!=1:
        if individual and len(identified)==1 and not any(scope(r) for r in identified[0].get('rankings',[])):
            # The lawyer is identified and is not ranked in the practice researched: what the
            # profile does state (another practice, the years ranked) is a research result.
            person=person_record(identified[0])
            return {'status':'ranked_in_other_practice' if person['rankings'] else 'no_ranking_listed','subject':subject,'source_url':url,
                    'content_sha256':hashlib.sha256(document.encode()).hexdigest(),'retrieved_at':datetime.now(timezone.utc).isoformat(),
                    'parser_version':VERSION,'practice_area':practice,'jurisdiction':country,
                    'edition':(identified[0].get('latestPublication') or {}).get('year'),'observed_name':identified[0].get('fullName'),
                    'person':person,'firm_roster':firm_roster(data),'commentary':[]}
        return {'status':'scope_or_identity_unresolved','subject':subject,'source_url':url}
    item,rankings=matches[0];publication=item['latestPublication']['id']
    commentary=[]
    for body in data:
        if individual and isinstance(body,list):
            for group in body:
                if not isinstance(group,dict):continue
                for editorial in group.get('personEditorials',[]):
                    if editorial.get('personOrganisationId')==item.get('personOrganisationId') and editorial.get('publicationId')==publication and scope(editorial):commentary.extend(sections(editorial.get('sections')))
        elif not individual and isinstance(body,dict) and body.get('organisationId')==item.get('organisationParentId') and body.get('publicationId')==publication and body.get('practiceAreaId')==item.get('practiceAreaId') and body.get('locationId')==item.get('locationId'):
            commentary.extend(sections(body.get('sections')))
    return {'status':'retrieved' if commentary else 'no_editorial_commentary','subject':subject,
            'source_url':url,'content_sha256':hashlib.sha256(document.encode()).hexdigest(),
            'retrieved_at':datetime.now(timezone.utc).isoformat(),'parser_version':VERSION,
            'practice_area':practice,'jurisdiction':country,'edition':item['latestPublication']['year'],
            'observed_name':item.get('fullName') if individual else item.get('organisationParentName'),
            'observed_band':rankings[0].get('rankDescription') or rankings[0].get('rankName') if individual else (item.get('ranks') or [{}])[0].get('rankName'),
            **({'person':person_record(item),'firm_roster':firm_roster(data),'years_ranked':rankings[0].get('rankedYearsCount')} if individual
               else ({'recognition':recognition(item.get('rankedYears'))} if recognition(item.get('rankedYears')) else {})),
            'commentary':commentary,'limitations':['Profile observations are external context, not evidence of work in the uploaded submission. Years ranked do not establish historical band movement. Firm-provided biographies are excluded.']}


def research_profiles(subjects,practice,country,edition):
    def read(subject):
        try:
            document,url=fetch_profile(subject.get('profile_path'))
            return parse_profile(document,url,subject,practice,country,edition)
        except Exception:
            return {'status':'unavailable','subject':subject,'limitations':['Official profile could not be retrieved or verified. Do not infer absence of ranking or reputation.']}
    # Each observed URL is fetched once; explicit cap prevents runaway research.
    unique={s.get('profile_path'):s for s in subjects if s.get('profile_path')}
    selected=list(unique.values())[:24]
    with ThreadPoolExecutor(max_workers=3) as executor:results=list(executor.map(read,selected))
    return {'version':VERSION,'profiles':results,'requested':len(unique),'attempted':len(selected),
            'limitations':(['Profile research cap reached; remaining subjects are not verified.'] if len(unique)>24 else [])}
