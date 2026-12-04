"""Construct one shared decision plan, then independently owned writing units.

Each paid unit is checkpointed before the next one. Original sources and the
validated selection are inputs, never outputs. This is construction, not repair.
"""
import copy
import re
import hashlib
import json
from typing import Literal
from pydantic import ConfigDict, create_model
from core import construction_bindings, reserve_comparisons

VERSION = 'editorial-construction-v1'
BATCH_SIZE = 4
# v1.0.124 (Jonathan, 27-11, after Ángela's Labour review): B10 follows the
# form's 500-word limit; B9 and C2 keep the 1,000-word project maximum.
from core.section_limits import B10_MAX_WORDS, C2_MAX_WORDS
# v1.0.127: one editorial method for every role (Ángela's Labour, Tax and Public Law reviews).
from core import editorial_strategy
BIO_FIELDS = ('submission_bio', 'profile_coverage', 'submission_case_coverage', 'biography_depth')
PLAN_FIELDS = ('case_plan', 'filing_recommendation', 'positioning', 'target',
               'target_rationale', 'principal_strength', 'principal_vulnerability',
               'original_strategy', 'hero_rationale', 'comparisons')

COMMON = '''Use only the supplied original evidence and immutable selected portfolio.
Write the requested unit only. Do not change other units, selection or shared decisions.
Preserve source qualifications, chronology, actors, currencies and uncertainty.
Do not convert a firm action into an individual achievement, a former employer into
a client, team membership into leadership, or a pending case into a victory.
Generated plans are decisions to execute, not independent evidence. Public text
speaks as the firm, never as the source auditor. Keep missing evidence and questions
in internal decision fields; do not ask for facts already supplied.'''

PLAN_TASK = COMMON + ''' Prepare shared editorial decisions BEFORE prose. Do not write
B9, B10, C2 or matter narratives. Account for every selected matter and every lawyer
once. For each matter select literal source anchors for legal issue, concrete work,
documented results/current stage, material scale and actual roles. Read each matter
as ONE unit of evidence across all its fields (description, status, value,
cross-border, other information, team): a result, a relationship length or a point
of complexity stated in a complementary field is anchored too. Select as many
anchors as the record has distinct material facts: a rich record needs more
anchors than a thin one. These anchors
govern the subsequent narrative; selecting them is not proof of execution.
Form the institutional case_plan, comparative hero rationale and concrete reserve
tradeoffs from original evidence. B10 has 500 words: give the case_plan two to four
institutional_arguments, each a distinct capability pillar, rather than one per
matter. A reserve remains eligible personal evidence.
For each lawyer decide nomination, proposed category, reason, personally attributed
support and remaining action. Do not equate maturity descriptors with directory
categories or unverified targets with current recognition. Apply
category_methodology when supplied: a specific band target is a valid proposal for
a partner with proven leadership of relevant mandates. Decide each person on
THEIR career stage: never give every partner the same category by default; compare a
band target with Up and Coming for each nominated partner. Use Category pending
with the specific undecided criterion and action when no defensible category is
established. suggested_ranking, category_rationale and category_assessment state ONE
decision: if your rationale concludes that the criterion is not established, the
category is Category pending. Up and Coming growth_evidence must show developing
reputation or contribution to practice growth (for example a new practice line,
team or client base built, or recognition received); a description of expertise
or seniority is career-stage evidence, not growth evidence. Preserve supplied objectives or explain a proposed change. A category
the firm itself requests for a named lawyer anywhere in the supplied sources is that
lawyer's supplied objective: propose it when the evidence does not contradict it,
otherwise name it in category_rationale and explain the change. Never replace it
silently, and never default a ranked or senior partner to the lowest band. Evaluate
additional source leaders internally without inventing roster titles.'''
PLAN_TASK += '\n' + reserve_comparisons.INSTRUCTION
PLAN_TASK += '\n' + '\n'.join((editorial_strategy.SECTION_ROLES, editorial_strategy.ORIGINAL_STRATEGY,
    editorial_strategy.CANDIDACY, editorial_strategy.MATTER_SIGNIFICANCE)) + '''
Record in original_strategy the B10 thesis and, separately, the C2 argument (the aspect to
reconsider, its grounds and the lawyers it names) and how each section keeps it, and give each
lawyer a candidacy_state; the institutional_arguments are claims about what distinguishes
the practice, proved by mandates, never one argument per mandate.
''' + editorial_strategy.PROOF_CLAUSES

MATTER_TASK = COMMON + ''' Write these matter narratives in English. The destination
and original restrictions are explicit in field_contracts. E is confidential:
retain the client's evidenced identity, legal mechanisms, locations, workforce,
proceedings and financial context with their actual concepts unless an ORIGINAL
restriction covers that fact. Public B9/B10/C2 rules do not erase E evidence.
D is public: respect actual permissions, including a restricted value distinct
from identity. Develop commercial purpose, legal obstacle, firm intervention,
lawyer role and achieved result or actual stage. State the documented procedural
status (e.g., ongoing, completed or pending resolution) inside the matter
narrative itself whenever present in the source; when the source gives no status,
state none (never "ongoing", "continues to" or "remains"). Keep the tense
of every fact as the source gives it: an achieved result stays achieved, planned or
prospective work ("will focus", "is expected to") stays planned, and an ordered act
(an inspection or measure that was ordered) is not described as carried out. Never soften or hedge a sourced
achieved result into a mere aim (write "preserved" rather than "sought to
preserve" when achieved), and retain sourced strategic significance or precedent.
If confidentialityEvidence.client_register and the narrative disagree on a
nonessential client sector, omit the disputed sector label. Incorporate later documented
updates without inventing resolution of conflicting source outcomes. Execute all
material anchors meaningfully, not as a list of quotations. Never insert advice
about publication or what the source does not say. completion_status describes
the documented stage only in neutral factual terms (never audit voice such as
"not stated", "source does not explain", "pending confirmation" or "unresolved").
Do not return new anchors or change the selected facts. The anchors are the minimum
the narrative must execute, not its limit: use every material fact of the matter's
complete record, in any of its fields, including a result stated in the status
field and context given in complementary fields. The matter value is printed in
its own field: do not restate it in the narrative, and never copy a figure whose
number format is malformed or ambiguous in the source.
DEPTH PROPORTIONAL TO THE EVIDENCE: a matter with rich
source evidence is explained as the significant mandate it is, never compressed
into a summary; a thin source is not padded. Develop, wherever the source
supports it: the context and importance of the mandate; its legal, operational or
regulatory complexity; the concrete challenges the client faced; the firm's
intervention and strategy; and the results obtained and why they matter. There is
no fixed word count in either direction. selection_rationale states why each
matter was selected for this submission: every strategic element named there
must remain explicit in the narrative, never diluted into a generic statement.
selection_rationale is internal: never mention selection, the portfolio, reserves or
other matters in the narrative; show the strategic element through the facts.
Name the client consistently with its register name; never narrate how the source
spells or describes it.
WHY THE MATTER MATTERED (the form asks for it): identify the element that makes this
mandate relevant (a decisive result, a technically demanding interaction of legal
regimes, a transaction together with its operational implementation, the length and
depth of the client relationship, a cross-border structure) and build the narrative
around it: make it visible from the opening paragraph and explain its significance with the facts of the record
only (for example, a resolution fixing an amount equal to 1% of the original
assessment means the client's exposure was reduced to a small fraction of the amount
assessed). A documented result is the core of the narrative, never a closing
afterthought. Connect elements the record gives separately when they belong together
(the tax analysis of an acquisition and the buyer's later operational set-up;
foreign-exchange effects, inflation and transfer pricing; a relationship that began
in a given year and the work it now covers). Weave each lawyer's role into the account
of the work instead of a separate closing line ("The matter was led by ..."). Opening
with the decisive element never removes the firm as the actor of its work (never "the
client receives advice" or "is the subject of an ongoing mandate"). The aim
is legal, commercial and strategic density, not length: no generalities, no
inference the record does not support.
''' + editorial_strategy.MATTER_OPENING + '''
Describe the legal sophistication the record shows: a notable client or a difficult
jurisdiction never turns a routine filing, registration or permit into complex work.
''' + editorial_strategy.MATERIAL_CONFLICTS + '\n' + editorial_strategy.FORM_FIELDS

def bio_task():
    from core.biography_depth import DEPTH_INSTRUCTION
    return COMMON + ''' Write ONLY this person's English B9 and its evidence bindings.
The shared nomination/category/attribution decision is read-only. If the source or
filing_details confirms this lawyer as department head, state that department-head
role explicitly in submission_bio. Preserve material career credentials, scale
qualifiers (such as "high-value" disputes), prior
employment, professional offices (such as bar association committee/officer roles)
and all substantive personally attributed core/reserve work without softening
sourced achieved results into aims. Vary sentence openings across
paragraphs (never start consecutive paragraphs with repetitive phrases such as
"named lead partner"). Distinguish their own
role from the firm's result. Generalise private client identities and identifying
metric combinations without deleting legal substance. A biography employer or
association is not a client; generalisation requires an actual restriction for
that entity/relationship. mandate_results lists, per mandate of this lawyer, the
decisive source passages the shared plan selected. Every mandate you mention keeps
its achieved result or exact current stage from them, in the same sentence or the
next; never rewrite an achieved result as an aim ("designed to", "aimed at",
"to maintain"). When several secondary mandates share a sentence, give each its own
result clause instead of a bare list; to respect the paragraph limit, shorten the
description, never the result (qualitative where public_disclosure lists the figure).
profile_identities lists the profile names that ARE
confidential registered clients: generalise each (decision=generalize, no name in
submission_bio) and keep its legal work. A client named only in the profile with no
publishable matter is generalised too. public_disclosure lists, per confidential
mandate, the figures that identify it: never write those figures in submission_bio.
A non-monetary figure (a workforce, a number of proceedings) may be stated
qualitatively ("a workforce of several thousand", "a high-volume portfolio"). A
monetary amount of a mandate whose value is marked confidential (the value itself, an
assessment, a claim, an exposure) never appears in public text as a figure, a range or an order of magnitude
("seven-figure", "multi-million"); a qualitative word the source supports ("substantial",
"significant", "high-value") is permitted with the legal concept ("a substantial
tax assessment"), whether or not its client is named. Keep the legal
obstacle, action and result.
A client_sector entry governs how you label that client's business: when disputed,
give no sector or industry label ("a confidential client"). Bind each original profile unit/entity in
profile_coverage: entity_name MUST appear literally in THAT unit's source_quote
(never from another unit), copy source_quote literally, and for every retained
credential copy public_quote verbatim from the actual resulting submission_bio.
Preserve every distinct substantive contribution in submission_case_coverage, each as
proof in a clause of this B9 (never a re-told matter). Do
not narrate verification rules, missing rankings or source sufficiency in public
prose. Keep limited team participation proportionate without inventing a
nomination or personal result.

ARCHITECTURE OF A NOMINATED B9 (the method the editorial owner applies):
1. Opening, one or two sentences: who this lawyer is in THIS practice: current
   role, confirmed headship, and the kind of legal problem clients bring them,
   shown by the evidence rather than adjectives.
2. Body: two or three points that make THIS lawyer's individual case (for
   example strategic leadership of disputes over State conduct, technical
   autonomy before regulators, being the client's primary counsel), drawn from
   their own mandates. Each point is proved by this lawyer's own contribution on
   one or two mandates, each in a clause with the achieved result or exact
   current stage and its decisive scale (qualitative for a non-monetary figure of
   a mandate in public_disclosure; none for a confidential monetary amount). The
   matter itself is told in section D/E: never re-tell its facts here. Never one
   paragraph per matter in list form.
3. Career credentials (education, teaching, professional offices, prior
   employment) appear once, where they explain the expertise.
4. Close with one factual sentence on what this body of work shows for the
   target practice: no superlatives, no ranking claims.
Use natural verbs for the lead role (led, advised, represented); form
vocabulary such as "named lead partner" is replaced by the application. State the
role as a fact about the lawyer (led, co-led, was part of the team) and the result
as the outcome of that mandate ("She co-led the representation of X in an audit,
which concluded with ..."): participation becomes a positioning argument without
claiming that the lawyer personally performed each act. Never describe how a
record lists, names, records or attributes a role or a result ("is listed as",
"is recorded as", "attributed in the records"). The shared decision's
counterevidence and attribution limits are internal Audit reasoning: never
restate them in the B9 (no sentence on what the source, the record or the
department "attributes", "assigns" or "supports", no "listed lead partner", no
"documented role"). Say what the lawyer did or led and what the team achieved.
A client whose matter is
publishable keeps its name and is never called confidential. B9 argues for this
person: their credentials, role and contribution. It does not restate the
description of the practice (B10) or the ranking argument (C2). State a
confirmed headship once, in the opening. Write in the active voice (never "is
led by X" or a trailing "; X leads the matter") and never as a list of matters
("X also leads…", "Finally, X leads…"): usually three to five paragraphs and at most
eight. The application checks this shape before review.
''' + editorial_strategy.SECTION_ROLES + '\n' + DEPTH_INSTRUCTION

INSTITUTION_TASK = COMMON + ''' Write B10 and C2 in English from the SAME institutional
case_plan, speaking directly as the firm (never audit voice or market superlatives).
B10 and C2 have different, complementary functions. B10 PRESENTS the practice:
what it is best known for, who leads it and how its team works, its key types of
work, its industry sector expertise and its areas of recent growth. It does not
argue for a ranking or name a band: C2 uses these strengths to argue the
positioning. B10 has a MAXIMUM of ''' + str(B10_MAX_WORDS) + ''' words (the form's own limit): a
MAXIMUM, not a target: spend the words on quality and selection, never on padding
or on a walk through the matters one by one.
When the original department narrative (b10_source) is substantive, it is the
firm's own account of its practice: PRESERVE its structure and its distinctive
elements (the market or regulatory context it describes, the differentiators it
claims, the leadership structure and each person's described role, years of
experience and client responsibility) and IMPROVE it by connecting those
capabilities to the evidenced mandates. Never replace it with an unrelated new
narrative, and never flatten a role the source describes into "part of the team",
"contributes across" or "supports client work". When b10_source is longer than the
maximum, condense its wording, never its distinctive elements. With a substantive
b10_source, aim for 450 to 500 words: B10 keeps at least 90 % of its length or 400
words, whichever is lower, and the application rejects a shorter B10 as a collapsed
original. When b10_source is
short, EXPAND it with the portfolio's evidenced mechanisms and results; never compress
its substance. When b10_source is empty, build B10 and C2 only from the documented portfolio and the
supplied lawyers: recurring legal capabilities, sectors served, type and complexity
of mandates, authorities and counterparties, lawyers who recur and accredited
results; never invent a structure, headcount, title, history or capability that
those records do not state. Order B10 as follows, adapting proportions to the
evidence: (1) open with the strongest strategic differentiator of this practice,
framed by the context the original gives when it gives one, and with the original's
own thesis when original_strategy keeps it; (2) right after the
opening, a visible paragraph on department leadership and bench depth, naming the confirmed practice
heads early (before the detailed pillars) and every lawyer whom b10_source or the fact sheet's
source_statements describe with a role, and state that role as the source states it
(for example institutional or strategic leadership, day-to-day management and
execution of the practice, primary client contact, years of experience, growing
responsibility in contentious or regulatory work), so that the depth, continuity
and execution capacity of the team are visible; never invent partner status, titles
or rankings; (3) the key types of work as two to four pillars that
develop the shared institutional_arguments, each a claim about what this practice does
that others in its market do not, proved by one or two decisive
mandates stated in a clause with their legal mechanism and result (publishable
clients by name), never a matter-by-matter catalogue ("For X, we ... For Y, we
..."): the full matters belong in section D/E. The team is part of each capability,
never a separate element at the end: in each pillar name the lawyer or lawyers who
lead or execute its decisive mandates (fact sheet: leads_alone, co_leads,
team_member), so the legal work never reads as detached from the professionals who
lead it; the early leadership paragraph does not replace that link and B10 need
not open with the team; (4) industry sector expertise and
areas of recent growth, where the sources evidence them. C2 is the firm's feedback on the directory's coverage, in an
assertive institutional voice; it is not a request followed by a list of reasons, and it does not present the
practice again. Order the argument: (a) the current coverage as the firm reads it: the
practice's present position or its absence and, when c2_source gives one, the firm's
own reading of the market; (b) the precise aspect that deserves reconsideration (the
practice's position, a named lawyer, a type of work or capability the coverage does not
reflect); (c) the evidence that justifies it, each decisive mandate cited only for the
point it proves, in a clause inside a sentence about the practice or a lawyer, never a
sentence or paragraph that summarises a matter; when c2_source argues from people (a
leadership structure, named lawyers' autonomy or client reliance), that argument, one
lawyer at a time, is the evidence; (d) the conclusion,
stated once at the end as the consequence of the argument. The
objective guides the argument but is not its subject: the evidence (technical
sophistication, relevance of the mandates, results, international dimension, depth
of the team) carries the case, and the positioning emerges from it as a conclusion
about the standing that work demonstrates (for example "the breadth and results of
this work are those of a Band 1 practice"), never as a petition to the researcher:
never "seeks", "requests", "asks", "puts forward", "should be ranked", "should be
maintained", "supports moving" or "supports the promotion of", and never mention a
band to be reached, a promotion or recognition anywhere else in C2 (the present
position may be stated in (a) as a fact). The same principle governs
individuals: each lawyer's category is the conclusion of that lawyer's evidence,
stated once, never a list of requests. Take the
practice aspiration from the supplied target; name a band only when one is supplied.
When the supplied target is a first recognition, state it simply as recognition in
the practice and guide, without the words "first-time" or "for the first time".
An individual category comes ONLY from shared_decisions: a lawyer whose
recommendation is present and whose suggested_ranking is a concrete category is
named with exactly that category, once, in that same closing paragraph, after
their evidence has been argued in (b). A lawyer whose decision is Category pending,
develop or do_not_present receives no category or recognition request in C2, even
when the firm's own text asks for one: the Audit explains that decision. The
practice aspiration is stated once. Never open with the request,
never say that the firm is unranked, new to the ranking or seeking first-time
recognition, and close on capability, results and track record. Adapt this order
to the candidacy and its evidence; it is not a template. State capabilities as firm
facts, never with deferential formulas such as "respectfully submits" (C2 has a ''' + f'{C2_MAX_WORDS:,}' + '''-word maximum, expanding a
short original c2_source rather than shortening it), without two equivalent opening sentences, copying B10 or repeating a
service catalogue. What must differ from B10 is the function: C2 may rely on the same
decisive mandates, but cites each only for the point it proves about the coverage,
each named by its publishable client and stated with its documented result or exact stage in a
clause, never re-describing the work B10 presents (for example an audit that closed with a
resolution at 1% of the assessment), because a named mandate with its result is the
proof of the argument and a generic description ("a completed audit") is not. Do
not restate B10's sentences; use the fact to draw the conclusion B10 does not draw. Use actual retrieved peer evidence only within its scope; never
invent market standing. Both are public: generalise confidential identities and
identifying combinations of geography, transaction details and private metrics
while preserving legal work and career credentials. public_disclosure lists the
client names and the exact figures of every confidential mandate: write none of
them in B10 or C2; state a scale qualitatively instead ("a multi-jurisdictional mandate",
"a substantial tax assessment"), never a figure, a range or an order of magnitude of a
confidential amount; a disputed client_sector gets
no sector label. privacy_register gives the
publication status of every matter: a client whose matter is publishable keeps its
name in B10 and C2 and is never called confidential. Name the publishable clients
behind the decisive evidence (a concrete mandate with its client and result proves
more than an anonymous description); generalise only the clients of confidential
matters. A matter value marked confidential is never stated, not even as a range
or an order of magnitude, whether or not its client is named. State roles and
recognition as facts about the lawyer or the firm (leads, co-leads, heads, is
ranked): never describe how a record, form, table or profile lists, names, records
or observes them ("is listed as", "is listed on", "is observed in", "the portfolio
records", "scoped"), and never comment on what the evidence does or does not
establish. A former employer, public
office or professional association named in a lawyer's profile is a career fact,
not a client: keep its name unless an explicit restriction covers it. When you
state the size of the team, use department_size exactly: partners and other
lawyers are separate figures; never present either one as the whole team, and a
total is only their sum. With a single partner, that partner is the person leading the
team: never "supported by one partner" or "works with one partner". Return institutional_execution
with literal b10_quote/c2_quote for each shared argument. These bindings are
internal, not additional public copy.
''' + editorial_strategy.SECTION_ROLES + '\n' + editorial_strategy.ORIGINAL_STRATEGY

# One self-correction per construction unit: enough to act on a precise
# validator diagnosis, never an open-ended paid loop.
MAX_UNIT_CORRECTIONS = 1
CORRECTION_TASK = '''
SELF-CORRECTION: validator_feedback.rejected_response is your previous answer for
THIS SAME unit, validator_feedback.errors is the application's exact reason for
rejecting it, and validator_feedback.expected states concretely what each
corrected element must contain (allowed IDs, exact source records). Return the
complete corrected unit in the same schema. Follow every expected item
literally; keep every part of the previous answer that the errors do not concern. Remove a claim the original records do not support rather than
inventing evidence for it. Do not change the selection, other units or sources.'''


def privacy_faults(package, strategy, profile):
    """v1.0.101: a B9's privacy postconditions, checked with its shape before review.

    Same rules the development validator and reviewers apply: a confidential
    registered client kept by name, or figures of a confidential mandate in
    this public biography. Reported as exact expectations for the single unit
    self-correction; the better of the two drafts is kept, never a stop.
    """
    from core.candidate_evidence import retained_confidential_clients, bind_profile_identities
    from core.public_privacy import public_privacy_findings, metric_spans, metric_facts
    bound=bind_profile_identities(copy.deepcopy(profile),package)
    found=retained_confidential_clients(bound,package)
    bio=bound.get('submission_bio','')
    for finding in public_privacy_findings(package,strategy,{'candidates':[bound]}):
        metrics={tuple(m) for m in finding['metrics']}
        spans=[s for s in metric_spans(bio) if metric_facts(s) & metrics]
        found.append('PRIVACY: submission_bio prints figures of confidential mandate '+finding['matter_id']+' ('
                     +', '.join('"'+s+'"' for s in spans[:6])+'). State the scale qualitatively and print no figure, range or order of magnitude of a confidential amount. Keep the legal work, '
                     'action and result; the exact figures remain in confidential section E.')
    return found


def recover_plan(package, strategy, plan, pending, correcting, source_owned):
    """Fix what the application knows; after the one correction, never stop."""
    from core import plan_recovery
    value,dropped=drop_unbound_support(package,strategy,plan)
    if dropped:pending.setdefault('dropped_support',[]).extend(dropped)
    value,fixes=plan_recovery.exact_fixes(package,strategy,value)
    if correcting:
        # The single paid correction has been used: conservative, source-bound
        # defaults close whatever remains, recorded as observations.
        value,fallbacks=plan_recovery.safe_fallbacks(package,strategy,value)
        fixes+=fallbacks
    skipped=[]
    if source_owned:value=construction_bindings.complete_plan_support(package,strategy,value,skipped)
    fixes+=[{'fallback':'required_support_without_literal_source',**s} for s in skipped]
    if fixes:pending.setdefault('plan_fixes',[]).extend(fixes)
    return value


PENDING_SOURCE = re.compile(r'\b(?:pending|ongoing|in progress|remains? (?:active|open|pending|ongoing)|awaiting|sub judice|pendiente|en tr[áa]mite|en curso)\b', re.I)
PENDING_OUTPUT = re.compile(r'\b(?:pending|ongoing|in progress|remain\w*|awaiting|continu\w+|active|not yet|under way|underway)\b', re.I)


def status_faults(package, matters):
    """A documented pending stage must be stated; a mandate to file is not a filing."""
    register={m['id']:m for m in package.get('matters',[])}
    faults=[]
    for item in matters:
        source=register.get(item.get('matter_id'),{})
        text=' '.join(str(source.get(k) or '') for k in ('source_excerpt','rawNotes','summary','completionDate','otherInfo'))
        output=f"{item.get('text','')} {item.get('completion_status','')}"
        label=source.get('client') or item.get('matter_id')
        if PENDING_SOURCE.search(text) and not PENDING_OUTPUT.search(output) and not re.search(r'\b(?:won|concluded|completed|final judgment|dismissed)\b',text,re.I):
            faults.append(f'{label}: the source records a pending or ongoing stage; state the current procedural status in the narrative or completion_status.')
        if re.search(r'\b(?:hired|retained|engaged|instructed) to (?:file|bring|initiate|commence)\b',text,re.I) and re.search(r'\b(?:filed|brought|initiated|commenced)\b',output,re.I) and not re.search(r'\b(?:filed|brought|initiated|commenced)\b',text,re.I):
            faults.append(f'{label}: the source says the firm was hired to file the action, not that it was filed; describe the mandate without inventing the procedural step.')
    return faults


RESULT_CUE = re.compile(r'\b(?:closed\s+with|resolution|resolved|obtained|secured|achieved|favou?rable|reduc\w+|dismiss\w+|annull?\w*|won|ruled|judgment|award\w*|approved|granted|settle\w*|recover\w*|refund\w*|exempt\w*)\b|\d+(?:[.,]\d+)?\s?%', re.I)
TEAM_CUE = re.compile(r'\b(?:lead\s+partners?|led\s+by|co-?led\s+by|co-?leads?\b|leads\s+the\s+(?:matter|mandate)|lead\s+lawyer|supported\s+by|on\s+the\s+team|team\s+(?:comprised|included|members?))', re.I)
TEAM_FILLER = set('the a an and with as on of by is are was were in to for its their matter mandate work team lead leads led co-led '
                  'co-lead co-leads partner partners supported support supporting assisted associate associates senior member members '
                  'serving served serves acting acted also who which this that from under both together alongside'.split())
# The matter value has its own field; the narrative never restates its size.
VALUE_TALK = re.compile(r'\b(?:one|two|three|four|five|six|seven|eight|nine|ten|\d+)[- ]figure\b|\bvalued\s+at\b', re.I)
# A sentence ends at . ! ? but not after an initial ("Pedro I. Sosa").
SENTENCE_END = re.compile(r'(?<=[.!?])(?<!\b[A-Z]\.)(?<!\bMs\.)(?<!\bMr\.)(?<!\bDr\.)(?<!\bMrs\.)\s+')
STATUS_ONLY = re.compile(r'^\s*(?:the\s+)?(?:matter|mandate|work|engagement|relationship|advice)\s+(?:is|remains|continues)\s+(?:ongoing|pending|in\s+progress)\.?\s*$', re.I)


def matter_shape_faults(package, matters):
    """v1.0.126 (Ángela, Tax review): a matter is built around why it mattered.

    Two shapes are corrected once before review: a documented result that appears
    only as the narrative's closing sentence, and a sentence that only lists who
    led or supported the matter. Significance itself is the writer's judgement."""
    register={m['id']:m for m in package.get('matters',[])}
    faults=[]
    for item in matters:
        source=register.get(item.get('matter_id'),{})
        label=source.get('client_name') or source.get('client') or item.get('matter_id')
        sentences=[s for s in SENTENCE_END.split(str(item.get('text') or '').strip()) if s.strip()]
        while sentences and STATUS_ONLY.match(sentences[-1]):
            sentences=sentences[:-1]
        record=' '.join(str(source.get(k) or '') for k in ('completionDate','rawNotes','summary','otherInfo'))
        if len(sentences)>=3 and RESULT_CUE.search(record):
            with_result=[i for i,s in enumerate(sentences) if RESULT_CUE.search(s)]
            if with_result==[len(sentences)-1]:
                faults.append(f'{label}: the documented result appears only as the closing sentence ("{sentences[-1][:140]}"). Make it the core of the narrative: state it early and explain what it means for the client with the record\'s facts.')
        value=VALUE_TALK.search(str(item.get('text') or ''))
        if value:
            faults.append(f'{label}: the narrative restates the matter value ("{value.group(0)}"). The value is printed in its own field, with its own confidentiality: never describe its size in the narrative.')
        # Only the closing team line is the afterthought shape ("The matter was
        # led by X and Y."); a team clause inside the account costs a correction
        # call per batch without changing what the reader learns.
        last=sentences[-1] if len(sentences)>=2 else ''
        if last and TEAM_CUE.search(last):
            content=[w for w in re.findall(r"[a-z][a-z'\-]+", re.sub(r"\b[A-ZÁÉÍÓÚÑ][\w'’.\-]*", ' ', last)) if w not in TEAM_FILLER]
            if len(content)<=3:
                faults.append(f'{label}: the narrative closes with a line that only lists who led or supported the matter ("{last[:140]}"). Weave each lawyer\'s role into the account of the work they did instead.')
    return faults


def length_faults(package, value):
    """B10 (500) and C2 (1,000) stay within their maximum and never collapse the original.

    v1.0.124: B10 follows the form's 500-word limit. A long original is condensed
    in wording, not in substance; the floor never exceeds 80 % of the maximum."""
    from core.section_limits import MAX_WORDS, B10_FLOOR_SHARE, words
    faults=[]
    for field,source_key in (('b10','b10_source'),('c2','c2_source')):
        limit=MAX_WORDS[field]
        generated,original=words(value.get(field)),words(package.get(source_key))
        floor=min(0.9*original, B10_FLOOR_SHARE*limit) if field=='b10' else 0.9*original
        if generated>limit:
            faults.append(f'{field.upper()} has {generated} words; the maximum is {limit:,}. Keep the original\'s distinctive elements and every evidenced argument; cut repetition and the matter-by-matter detail that belongs in the matters, and tighten wording.')
        elif original>=150 and generated<floor:
            faults.append(f'{field.upper()} has {generated} words but the original {source_key} has {original}. Develop it with the supplied evidence up to at most {limit:,} words; do not compress or drop its substance.')
    return faults


YEAR_WORDS = {'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,
    'eleven':11,'twelve':12,'thirteen':13,'fourteen':14,'fifteen':15,'sixteen':16,'seventeen':17,
    'eighteen':18,'nineteen':19,'twenty':20,'twenty-five':25,'thirty':30,'forty':40}
YEARS = re.compile(r'\b(\d{1,2}|' + '|'.join(sorted(YEAR_WORDS, key=len, reverse=True)) + r')\s*\+?\s+years?\b', re.I)


def _surname_tokens(name):
    """The last two name words (length 4+), the way a narrative names a person."""
    parts=[p for p in re.split(r'\s+', str(name or '').strip()) if len(p.strip('.,'))>=4]
    return [p.strip('.,') for p in parts[1:][-2:]] or [p.strip('.,') for p in parts[-1:]]


def _names_person(text, tokens):
    return next((t for t in tokens if re.search(r'(?<![\w-])'+re.escape(t)+r'(?![\w-])', text)), None)


def leadership_faults(package, value):
    """v1.0.124 (Ángela, 26-11): B10 keeps the original's leadership structure.

    Every head or lawyer whom the original department narrative (b10_source)
    names keeps a place in the generated B10, and a figure of years of experience
    the original gives that person is not lost. The model writes the paragraph;
    the application only checks that nobody the firm presented disappears."""
    source=str(package.get('b10_source') or '')
    generated=str(value.get('b10') or '')
    if len(source.split())<60 or not generated.strip():
        return []
    people=[]
    for row in ((package.get('filing_details') or {}).get('heads') or package.get('departmentHeads') or [])+(package.get('lawyers') or []):
        name=' '.join(str((row or {}).get('name') or (row or {}).get('fullName') or '').split())
        if name and name not in people:people.append(name)
    sentences=re.split(r'(?<=[.!?])\s+|\n+', source)
    missing=[];years=[]
    for name in people:
        tokens=_surname_tokens(name)
        token=_names_person(source, tokens)
        if not token:
            continue
        if not _names_person(generated, tokens):
            missing.append(name);continue
        own=[s for s in sentences if _names_person(s, tokens)]
        # The year figure of the sentence that names the person, or of the next
        # sentence when that one continues about the same person ("She ...").
        for i,s in enumerate(sentences):
            if s not in own:continue
            for candidate in (s,)+((sentences[i+1],) if i+1<len(sentences) and re.match(r'\s*(?:She|He|They)\b', sentences[i+1]) else ()):
                for m in YEARS.finditer(candidate):
                    raw=m.group(1).lower();n=int(raw) if raw.isdigit() else YEAR_WORDS[raw]
                    forms=[str(n)]+[w for w,v in YEAR_WORDS.items() if v==n]
                    if not any(re.search(r'\b'+re.escape(f)+r'\s*\+?\s+years?\b', generated, re.I) for f in forms):
                        years.append((name, m.group(0), candidate.strip()[:160]))
                break
    faults=[]
    if missing:
        faults.append('B10 drops '+', '.join(missing)+', whom the original department narrative (b10_source) presents with a role. '
            'Keep the leadership and team paragraph right after the opening and state each person\'s role as the source does.')
    for name,figure,quote in years[:4]:
        faults.append(f'B10 omits {name}\'s experience ("{figure}"), which b10_source states: "{quote}". Keep it in the leadership paragraph.')
    return faults


def _paragraphs(text):
    return [p for p in re.split(r'\n\s*\n|\n', str(text or '')) if p.strip()]


def team_link_faults(package, value):
    """v1.0.125 (Ángela, Tax review): the team is part of each capability.

    A department head who leads or co-leads matters appears in B10 beyond a single
    paragraph: the professionals are linked to the work they lead, never left as
    an isolated block at the start or at the end."""
    paragraphs=_paragraphs(value.get('b10'))
    if len(paragraphs)<3:
        return []
    heads=[' '.join(str((h or {}).get('name') or '').split())
           for h in ((package.get('filing_details') or {}).get('heads') or package.get('departmentHeads') or [])]
    from core.fact_sheet import publication
    faults=[]
    for head in [h for h in heads if h][:4]:
        tokens=_surname_tokens(head)
        led=[m for m in package.get('matters', []) if _names_person(str(m.get('leadPartner') or m.get('lead_partner') or ''), tokens)]
        if not led:
            continue
        where=[i for i,p in enumerate(paragraphs) if _names_person(p, tokens)]
        if len(where)>=2:
            continue
        clients=[str(m.get('client_name') or m.get('client') or '').strip() for m in led if publication(m)=='publishable'][:2]
        example=(' (for example '+' and '.join(c for c in clients if c)+')') if any(clients) else ''
        placement=('only in the closing paragraph' if where==[len(paragraphs)-1] else 'in a single paragraph') if where else 'nowhere'
        faults.append(f'B10 names {head} {placement}, yet {head} leads or co-leads {len(led)} matters{example}. Name {head} in the capability pillar of the mandates they lead, so the team is part of the work rather than a separate block.')
    return faults


RANK_TALK = re.compile(r'\bBand\s*\d\b|\bTier\s*\d\b|\bSenior\s+Statesp\w*|\bUp\s+and\s+Coming\b|\bAssociates?\s+to\s+Watch\b'
                       r'|\b(?:promotion|promoted|ranking|rankings|ranked)\b|\bmov(?:e|es|ing|ement)\s+(?:up|to\s+Band)\b|\bup\s+one\s+(?:band|tier)\b'
                       r'|\b(?:individual\s+)?recognition\s+(?:in|by|from)\s+(?:Chambers|the\s+guide|the\s+rankings?)\b', re.I)
PETITION = re.compile(r'\b(?:seeks?|seeking|requests?|requesting|asks?|asking|urges?|respectfully|submits?\s+that)\b'
                      r'|\b(?:is|are)\s+put\s+forward\b|\bputs?\s+forward\b'
                      r'|\bshould\s+(?:be\s+)?(?:ranked|maintained|promoted|moved|recogni[sz]ed|retained|remain|move)\b'
                      r'|\bsupports?\s+(?:[\w&.\-]+[’\']s\s+|the\s+|its\s+|our\s+|their\s+)?(?:moving|movement|move|advancement|promotion|positioning|maintaining|recognition|ranking|inclusion|elevation)\b'
                      r'|\b(?:warrants?|merits?|deserves?|justif(?:y|ies))\s+(?:a\s+|the\s+|its\s+)?(?:promotion|move|advancement|higher|band|ranking|recognition|inclusion)', re.I)


ASPIRE = re.compile(r'\b(?:promot\w*|move\s+up|moving\s+up|movement|advancement|advance\s+to|elevat\w*|higher\s+(?:band|tier)|target\w*|aspir\w*|objective|goal|aim(?:s|ed|ing)?\s+(?:for|to|at))\b', re.I)


def aspiration_faults(package, value):
    """v1.0.125 (Ángela, Tax review): the positioning is the conclusion of the evidence.

    C2 names a band, promotion or individual category only in its closing
    paragraph, and never as a petition to the researcher ("seeks", "should be
    maintained", "supports moving ...")."""
    paragraphs=_paragraphs(value.get('c2'))
    if not paragraphs:
        return []
    faults=[]
    # A current ranking cited as evidence ("ranked in Band 2", a lawyer's present
    # category beside their work) is not an aspiration; only forward-looking
    # ranking language before the closing paragraph is.
    early=[s for p in paragraphs[:-1] for s in re.split(r'(?<=[.!?])\s+', p) if RANK_TALK.search(s) and (ASPIRE.search(s) or PETITION.search(s))]
    if early:
        faults.append('C2 mentions the ranking aspiration before its closing paragraph ("'+early[0].strip()[:160]+'"). Let the evidence carry the argument and state the positioning once, at the end, as its conclusion.')
    petitions=[m.group(0) for s in re.split(r'(?<=[.!?])\s+', ' '.join(paragraphs)) if RANK_TALK.search(s) for m in PETITION.finditer(s)]
    if petitions:
        faults.append('C2 asks for the ranking ("'+'", "'.join(sorted(set(p.strip() for p in petitions))[:3])+'"). State the positioning as the conclusion the evidence demonstrates, for the practice and for each lawyer (for example "the breadth and results of this work are those of a Band 1 practice"), never as a request, a proposal or what someone should be.')
    return faults


PROMOTION = re.compile(r'(?i)\b(?:move|moving)\s+up\b|\bpromot|\badvance|\bascen|\bsubir\b|\bhigher\s+band\b|\bup\s+one\s+band\b')
MAINTAIN = re.compile(r'(?i)\b(?:maintain(?:ing)?|retain(?:ing)?|remain(?:ing)?|preserv(?:e|ing)\s+(?:its|the|our)\s+(?:current\s+)?(?:band|position|ranking))\b')


def objective_faults(package, value):
    """v1.0.123 (Ángela, 26-11): C2 argued for promotion and closed on keeping the
    current band, which undoes the argument. When the primary objective is to move
    up, C2 closes on that objective; maintaining is a fallback for the Audit."""
    primary = str(((package or {}).get('objectives') or {}).get('primary') or '')
    paragraphs = [p for p in str((value or {}).get('c2') or '').split('\n') if p.strip()]
    if not PROMOTION.search(primary) or not paragraphs or not MAINTAIN.search(paragraphs[-1]):
        return []
    return [f'C2 closes on maintaining the current position while the primary objective is "{primary}". '
            'Close C2 on the primary objective, as the evidence above argues it; maintaining the current band is a fallback stated only in the Audit.']


NUMBER_WORDS = {'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12}


def headcount_faults(package, value):
    """B10/C2 must use the filing headcount: with one partner there is no other partner."""
    size=department_size(package);partners=size.get('partners')
    if partners is None:return []
    faults=[]
    for field in ('b10','c2'):
        text=str(value.get(field) or '')
        wrong=[]
        if partners==1:
            wrong+=[m.group(0) for m in re.finditer(r"\b(?:another|other|fellow|second|co-?)\s*partners?\b|\bpartners\b(?!\s+with\b)(?!-)",text,re.I)]
            # The only partner cannot be supported by, or work with, "one partner".
            wrong+=[m.group(0) for m in re.finditer(r"\b(?:supported\s+by|works?\s+with|working\s+with|alongside|together\s+with|assisted\s+by|backed\s+by)\s+(?:a\s+(?:team|department)\s+(?:of|comprising)\s+|a\s+(?:team|department)\s+(?:that\s+)?(?:includes|comprises)\s+)?(?:one|1|a)\s+(?:other\s+)?partner\b",text,re.I)]
        for m in re.finditer(r"\b(\d+|"+'|'.join(NUMBER_WORDS)+r")\s+(?:\w+\s+)?partners\b",text,re.I):
            n=m.group(1).lower();n=int(n) if n.isdigit() else NUMBER_WORDS[n]
            if n!=partners:wrong.append(m.group(0))
        if wrong:
            faults.append(f"{field.upper()} states {'; '.join(sorted(set(wrong))[:3])!r}, but department_size has exactly {partners} partner{'s' if partners!=1 else ''}"
                          f"{' and '+str(size['other_lawyers'])+' other lawyers' if size.get('other_lawyers') is not None else ''}. Describe the team with those exact figures; never imply other partners. When the only partner is the person described, write that they lead a team of the other lawyers (e.g. \"leads a team of nine other lawyers\").")
    return faults


def department_size(package):
    """Exact headcount from the filing form; the total is computed, never guessed."""
    details=package.get('filing_details') or {}
    def number(value):
        try:return int(str(value).strip())
        except (TypeError,ValueError):return None
    partners,others=number(details.get('num_partners')),number(details.get('num_lawyers'))
    result={'partners':partners,'other_lawyers':others}
    if partners is not None and others is not None:result['total']=partners+others
    return result


PARALLEL_KINDS = ('matters', 'bio')


def parallel_units():
    import os
    try:return max(1,min(6,int(os.environ.get('RANKPILOT_PARALLEL_UNITS','4'))))
    except ValueError:return 1


def parallel_batch(pending):
    """Consecutive independent units from the front, none under self-correction."""
    feedback=(pending.get('unit_feedback') or {}).get('unit')
    batch=[]
    for unit in pending['pending_groups']:
        if unit.get('kind') not in PARALLEL_KINDS or unit==feedback or len(batch)>=parallel_units():break
        batch.append(unit)
    return batch


def run_parallel(state, invoke, build, batch):
    """Invoke independent units concurrently; return {unit_key: (value, trace_entry) | exception}.

    Each call runs in a copy of the current context so the request budget and
    usage accounting apply exactly as in a sequential call.
    """
    import contextvars
    from concurrent.futures import ThreadPoolExecutor
    jobs={}
    for unit in batch:
        schema,task,payload,_,_,_,kind,_=build(unit)
        jobs[unit_key(unit)]=(unit,schema,task,payload,kind)
    def call(item):
        unit,schema,task,payload,kind=item
        try:
            value,trace=invoke({**state,'trace':[],'rag_unit':kind},'development',schema,task,payload)
            entry=trace[-1] if trace else {'role':'development','usage':{'unknown_calls':1},'usage_status':'unknown'}
            return value,{**entry,'construction_unit':copy.deepcopy(unit),'parallel_batch':len(batch)}
        except Exception as error:  # Returned, never lost: siblings keep their paid results.
            return error
    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        futures={key:pool.submit(contextvars.copy_context().run,call,item) for key,item in jobs.items()}
        return {key:future.result() for key,future in futures.items()}


def unit_key(unit):
    return json.dumps(unit, sort_keys=True)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()

def decision_snapshot(proposal):
    return {'case_plan':copy.deepcopy(proposal.get('case_plan', {})),
            **{k:copy.deepcopy(proposal.get(k)) for k in PLAN_FIELDS if k != 'case_plan'},
            'candidates':[{k:copy.deepcopy(v) for k,v in c.items() if k not in BIO_FIELDS}
                          for c in proposal.get('candidates', [])]}

def source_key(state):
    # Transport-generated documents and review receipts are not original inputs.
    excluded={'rendered_artifact','rendered_audit','rendered_candidate_bios',
              'editorial_development','_verified_field_obligations','field_review_receipts','judge_receipts','_judge_receipts_reused'}
    return digest({'package':{k:v for k,v in state['package'].items() if k not in excluded},
                   'strategy':state['strategy']})

def model_fields(model, keys):
    return {k:(model.model_fields[k].annotation, copy.deepcopy(model.model_fields[k])) for k in keys}

def strict_model(name, fields):
    return create_model(name, __config__=ConfigDict(extra='forbid'), **fields)

def contracts(package, strategy):
    register={m['id']:m for m in package.get('matters', [])}
    def destination(matter):
        if matter.get('publication_route') in ('D','E'):return matter['publication_route']
        return 'D' if matter.get('publish_status')=='publishable' else 'E'
    return {d['matter_id']:{'destination':destination(register[d['matter_id']]),
            'source_id':d['matter_id'], 'dimensions':['commercial_objective','legal_obstacle',
            'firm_intervention','personal_role','result_or_stage','material_scale'],
            'restriction_evidence':copy.deepcopy(register[d['matter_id']].get('confidentialityEvidence', {})),
            'instruction':'Preserve evidenced meaning and explicit restrictions. Missing source facts are not invented.'}
            for d in strategy.get('matters', []) if d.get('disposition')=='core'}

def schemas(package, strategy):
    from core.editorial_development import development_contract
    full=development_contract(package, strategy, personal_quality=True, biography_depth=True)
    candidate=full.model_fields['candidates'].annotation.__args__[0]
    matter=full.model_fields['matters'].annotation.__args__[0]
    decision=strict_model('SharedCandidateDecision',model_fields(candidate,[k for k in candidate.model_fields if k not in BIO_FIELDS]))
    anchor=strict_model('MatterEvidencePlan',model_fields(matter,('matter_id','legal_issue_source_quote','decisive_source_quotes')))
    plan=strict_model('SharedEditorialPlan',{**model_fields(full,PLAN_FIELDS),
        'candidates':(list[decision],...), 'matters':(list[anchor],...)})
    return full, candidate, matter, plan

def reconcile_categories(plan, package=None, verification=None):
    """A professional maturity descriptor must not become a verified category."""
    import re as _re
    from core.candidate_evidence import table_categories, valid_band_label
    table=table_categories(package) if package else None
    # v1.0.113: when the individual categories of this table are not cached, the
    # bands observed for firms in the consulted official table bound the number:
    # a table that ends at Band 4 has no Band 5 to propose.
    if not table:
        observed=[str(c.get('band') or '') for c in (((verification or {}).get('market_context') or {}).get('competitors') or []) if isinstance(c,dict)]
        table=sorted({b for b in observed if _re.fullmatch(r'Band \d',b)}) or None
    for c in plan.get('candidates', []):
        # v1.0.109: a band number this ranking table does not use for individuals
        # has a known answer: the table's lowest individual band.
        label=c.get('suggested_ranking','');fixed=valid_band_label(label,table)
        if fixed!=label:
            old=_re.search(r'Band \d',label).group(0);new=_re.search(r'Band \d',fixed).group(0)
            c['suggested_ranking']=fixed
            c['category_rationale']=str(c.get('category_rationale','')).replace(old,new)
        normalized=''.join(ch for ch in c.get('suggested_ranking','').casefold() if ch.isalpha())
        # v1.0.112: the writer's own reasoned decision is the known answer. A
        # rationale that concludes «Category pending» while the label names a
        # category (DeForest v1.0.110: Up and Coming) is resolved as pending, the
        # contradiction the final judge would otherwise flag in the Audit.
        if normalized!='categorypending' and _re.match(r'\s*category\s+pending\b',str(c.get('category_rationale') or ''),_re.I):
            previous=c.get('suggested_ranking','').strip()
            criterion=('reputación en desarrollo o contribución al crecimiento de la práctica, criterio de Up and Coming'
                       if normalized=='upandcoming' else f'el criterio de la categoría «{previous}»' if previous else
                       'el criterio de una categoría concreta')
            c['suggested_ranking']='Category pending'
            c['category_missing_criterion']=str(c.get('category_missing_criterion') or '').strip() or \
                f'La evidencia propia no acredita todavía {criterion}.'
            c['recommended_action']=('Aportar evidencia propia del criterio pendiente y, con ella, decidir la categoría concreta; '
                'mientras tanto, presentar la candidatura sin categoría.' if c.get('recommendation')=='present' else
                'Aportar evidencia propia del criterio pendiente antes de decidir una categoría.')
            if c.get('category_assessment'):
                c['category_assessment']={**c['category_assessment'],'decision':'pending','criterion':'pending'}
            continue
        if normalized!='establishedindividual':continue
        c['suggested_ranking']='Category pending'
        c['category_missing_criterion']='La madurez profesional descrita no identifica por sí sola una categoría concreta de la guía y edición objetivo.'
        c['recommended_action']='Confirmar la categoría concreta aplicable y contrastar su criterio con la trayectoria y los mandatos ya documentados.'
        c['category_rationale'] += ' La experiencia establecida sustenta la candidatura, pero la categoría concreta permanece pendiente.'
        if c.get('category_assessment'):
            c['category_assessment']={**c['category_assessment'],'decision':'pending','criterion':'pending'}
    # v1.0.127: the candidacy state decides the recommendation, and a lawyer the
    # firm declares ranked is never sent to an entry band.
    return editorial_strategy.apply_candidacy(plan, package)

def drop_unbound_support(package, strategy, plan):
    """Withdraw supporting claims the original records do not sustain.

    A supporting entry is the model's claim that a mandate supports a person.
    One that cites a passage absent from that record, names a record outside the
    eligible portfolio, or attributes a mandate whose record does not name the
    person is a false attribution: it is removed, never repaired by inventing a
    role. Required personal mandates are restored afterwards from canonical lead
    records by complete_plan_support, and validate_plan still runs on the result.
    """
    from core.editorial_development import bind_quote
    from core.editorial_case import support_ids
    from core.role_evidence import matter_names_person
    register={m['id']:m for m in package.get('matters', [])}
    eligible=support_ids(package,strategy)
    result=copy.deepcopy(plan);dropped=[]
    for candidate in result.get('candidates', []):
        kept=[]
        for item in candidate.get('supporting_matters', []):
            matter=register.get(item.get('matter_id'),{})
            reason=('not_eligible' if item.get('matter_id') not in eligible else
                    'quote_not_in_record' if not bind_quote(item.get('source_quote',''),matter) else
                    'person_not_named_in_record' if not matter_names_person(candidate['name'],matter) else None)
            if reason:
                dropped.append({'candidate':candidate['name'],'matter_id':item.get('matter_id'),'reason':reason})
            else:
                kept.append(item)
        candidate['supporting_matters']=kept
    return result,dropped


def validate_plan(package, strategy, plan):
    from core.editorial_development import bind_quote
    from core.editorial_case import case_errors, support_ids
    from core.role_evidence import matter_names_person
    expected=[d['matter_id'] for d in strategy['matters'] if d['disposition']=='core']
    actual=[m['matter_id'] for m in plan['matters']]
    names=[p.get('name') or p.get('fullName') for p in package.get('lawyers', [])]
    if len(actual)!=len(expected) or set(actual)!=set(expected):raise ValueError('Plan must cover the exact selected matters once')
    if sorted(c['name'] for c in plan['candidates'])!=sorted(names):raise ValueError('Plan must cover the exact roster once')
    errors=case_errors(package,strategy,plan)
    register={m['id']:m for m in package['matters']}
    for m in plan['matters']:
        if not m['decisive_source_quotes']:errors.append('Missing material evidence anchors: '+m['matter_id'])
        for quote in [m['legal_issue_source_quote'], *m['decisive_source_quotes']]:
            if not bind_quote(quote,register[m['matter_id']]):errors.append('Unbound original matter anchor: '+m['matter_id'])
    for c in plan['candidates']:
        for s in c['supporting_matters']:
            m=register.get(s['matter_id'],{})
            if s['matter_id'] not in support_ids(package,strategy) or not bind_quote(s['source_quote'],m) or not matter_names_person(c['name'],m):
                errors.append('Unbound personal attribution: '+c['name'])
    if errors:raise ValueError('; '.join(errors))


def person_obligations(requirements, name):
    result=copy.deepcopy(requirements)
    result['profile_requirements']=[p for p in result.get('profile_requirements',[]) if p.get('name')==name]
    for key in ('personal_work_requirements','personal_evidence'):
        result[key]={name:result.get(key,{}).get(name,[])}
    participation=result.get('participation_requirements',{})
    if 'people' in participation:participation['people']={name:participation['people'].get(name,[])}
    result.pop('additional_leaders',None)
    return result


def prepare_comparison_completion(package, strategy, pending, legacy_schema):
    """Recover only a proven coverage omission, never regenerate an accepted plan.

The original response remains attached to the checkpoint. A completion has one
owned set of missing reserves, so another click/deploy cannot replenish it.
"""
    if pending.get('failed_unit', {}).get('kind') != 'plan' or pending.get('plan_comparison_recovery'):
        return False
    try:
        plan = legacy_schema.model_validate(pending.get('rejected_response')).model_dump()
        absent = reserve_comparisons.missing(strategy, plan['comparisons'])
        if not absent:
            return False
        try:
            validate_plan(package, strategy, plan)
        except ValueError as error:
            allowed = {reserve_comparisons.MISSING_ERROR, 'Falta una comparación visible de frontera en el Audit.'}
            if not set(str(error).split('; ')).issubset(allowed):
                return False
        else:
            return False
    except (ValueError, TypeError, KeyError):
        return False
    pending['work'] = copy.deepcopy(plan)
    pending['plan_comparison_recovery'] = {'version': reserve_comparisons.VERSION,
        'missing_ids': absent, 'preserved_comparisons': copy.deepcopy(plan['comparisons']), 'attempted': False}
    pending.pop('failed_unit', None)
    pending.pop('validation_error', None)
    pending['pending_groups'] = [{'kind': 'plan_comparisons', 'ids': absent}]
    pending['content_hash'] = digest(pending['work'])
    return True


def schedule_writing(package, strategy, pending):
    work = pending['work']
    ordered = [d['matter_id'] for d in strategy['matters'] if d['disposition'] == 'core']
    by_id = {m['matter_id']: m for m in work['matters']}
    work['matters'] = [by_id[mid] for mid in ordered]
    by_name = {c['name']: c for c in work['candidates']}
    work['candidates'] = [by_name[p.get('name') or p.get('fullName')] for p in package.get('lawyers', [])]
    pending['pending_groups'] += ([{'kind': 'matters', 'ids': ordered[i:i+BATCH_SIZE]} for i in range(0, len(ordered), BATCH_SIZE)]
        + [{'kind': 'bio', 'index': i} for i in range(len(work['candidates']))] + [{'kind': 'institutional'}])
    # v1.0.130: one small call completes the proof clauses the plan left out, before any
    # B9 is written (index 1: the plan unit itself is still at the head of the queue).
    # Only a plan that follows the proof-clause contract (it wrote at least one) is
    # completed; a plan saved before v1.0.130 continues exactly as before.
    wrote = any(editorial_strategy.proof_clauses(c) for c in work['candidates'])
    missing = editorial_strategy.missing_proofs(package, strategy, work['candidates']) if wrote else {}
    if missing and not pending.get('proof_completion'):
        pending['proof_completion'] = {'missing': missing}
        pending['pending_groups'].insert(1, {'kind': 'proofs'})

def completed_clauses(pending, name):
    return ((pending.get('proof_completion') or {}).get('clauses') or {}).get(name) or {}

def advance(state, invoke):
    """One completed provider response per durable request; direct callers loop."""
    from core.editorial_development import bind_development, development_errors, DEVELOPMENT_VERSION
    from core.editorial_execution import EXECUTION_CONTRACT
    from core.personal_quality import PERSONAL_QUALITY_CONTRACT
    from core.biography_depth import DEPTH_CONTRACT
    package=state['package'];strategy=state['strategy'];trace=list(state.get('trace',[]))
    full,candidate,matter,plan_schema=schemas(package,strategy)
    pending=copy.deepcopy(state.get('repair_continuation') or {})
    if pending and (pending.get('version')!=VERSION or pending.get('source_key')!=source_key(state)
                    or pending.get('content_hash')!=digest(pending.get('work'))):
        raise ValueError('Saved construction no longer matches its sources or completed units')
    if pending.get('failed_unit'):
        prepare_comparison_completion(package, strategy, pending, plan_schema)
    if pending.get('failed_unit'):
        return {'development':copy.deepcopy(pending['work']),'repair_continuation':pending,
                'development_validated':False,'development_repair_unlocatable':True,
                'errors':['La respuesta guardada requiere corregir su contrato antes de continuar.'],'trace':trace}
    if not pending:
        pending={'version':VERSION,'source_key':source_key(state),'work':{},
                 'pending_groups':[{'kind':'plan'}], 'completed_units':[],
                 'binding_contract':construction_bindings.VERSION,
                 'plan_binding_contract':reserve_comparisons.VERSION}
    def build(unit):
        """Schema, task and payload of one unit; pure, so it can be prepared for a batch."""
        kind=unit['kind'];work=pending['work']
        source_owned=pending.get('binding_contract')==construction_bindings.VERSION
        bindings=None
        common={k:copy.deepcopy(package[k]) for k in ('directory','practice_area','firm_name',
            'guide_region','jurisdiction','ranking_edition','research_period','filing_details') if k in package}
        if kind=='plan':
            schema=plan_schema;task=PLAN_TASK
            payload={'package':package,'strategy':strategy,'source_obligations':state.get('case_requirements',{}),
                     'field_contracts':contracts(package,strategy)}
            if pending.get('plan_binding_contract') == reserve_comparisons.VERSION:
                schema = reserve_comparisons.plan_schema(plan_schema, strategy)
                payload['reserve_comparison_bindings'] = reserve_comparisons.bindings(strategy)
        elif kind=='plan_comparisons':
            bindings = reserve_comparisons.bindings(strategy, unit['ids'])
            preserved = work['comparisons']
            schema = reserve_comparisons.completion_schema(plan_schema, strategy, bindings, preserved)
            task = COMMON + '\n' + reserve_comparisons.INSTRUCTION + '\nComplete ONLY the missing comparisons. The accepted shared plan and existing comparisons are read-only; do not generate biographies, matter narratives or institutional prose.'
            ids = set(unit['ids']) | {d['matter_id'] for d in strategy['matters'] if d['disposition'] == 'core'}
            payload = {'package': {**common, 'matters': [m for m in package['matters'] if m['id'] in ids]},
                'strategy': strategy, 'reserve_comparison_bindings': bindings,
                'preserved_comparisons': preserved, 'institutional_case': work['case_plan'],
                'hero_rationale': work['hero_rationale']}
        elif kind=='proofs':
            missing=pending['proof_completion']['missing']
            item=strict_model('MissingProof',{'key':(Literal[tuple(missing)],...),'proof_clause':(str,...)})
            schema=strict_model('ProofCompletion',{'proofs':(list[item],...)})
            task=COMMON+'\n'+editorial_strategy.PROOF_CLAUSES+'\n'+editorial_strategy.PROOF_COMPLETION
            ids={v['matter_id'] for v in missing.values()}
            payload={'package':{**common,'matters':[m for m in package['matters'] if m['id'] in ids]},'missing':missing}
        elif kind=='matters':
            ids=unit['ids'];schema=strict_model('MatterNarratives',{'matters':(list[strict_model('OwnedNarrative',{
                'matter_id':(Literal[tuple(ids)],...),**model_fields(matter,('text','completion_status'))})],...)})
            task=MATTER_TASK;payload={'package':{**common,'matters':[m for m in package['matters'] if m['id'] in ids]},
                'field_contracts':{i:contracts(package,strategy)[i] for i in ids},
                'evidence_plan':[m for m in work['matters'] if m['matter_id'] in ids], 'thesis':strategy.get('thesis',''),
                'selection_rationale':{d['matter_id']:d.get('rationale','') for d in strategy.get('matters',[]) if d.get('matter_id') in ids},
                **({'hero_rationale':work.get('hero_rationale','')} if strategy.get('hero_matter_id') in ids else {})}
            if source_owned:
                # v1.0.137: the firm's own record is the inventory, not the plan's selection.
                from core import record_inventory
                records=record_inventory.for_plan(package,payload['evidence_plan'])
                bindings=construction_bindings.matter_bindings(payload['evidence_plan'],records)
                schema=construction_bindings.matter_schema(matter,bindings)
                payload['source_bindings']=bindings
                if any(records.values()):task += '\n'+record_inventory.TASK
                task += '\nWrite the supplied canonical matter slots exactly once. Do not return matter IDs or source quotations: the application owns them. For every original anchor return anchor_execution with an exact passage from this same narrative that develops its material meaning. A public restriction changes disclosure, not legal substance. Bindings are not a semantic approval: retain all original qualifications, actors and outcomes in the prose.'
        elif kind=='bio':
            i=unit['index'];c=work['candidates'][i]
            schema=strict_model('OwnedBiography',model_fields(candidate,BIO_FIELDS));task=bio_task()
            if source_owned:
                bindings=construction_bindings.biography_bindings(package,strategy,c)
                schema=construction_bindings.biography_schema(candidate,bindings)
                task += '\nSOURCE-OWNED OUTPUT: profile_coverage keys are the original profile units; provide entity decisions for every unit without copying its original quotation or reference. submission_case_coverage keys are the supplied case_sources; return the exact B9 passage for each mandatory mandate and null only for unused optional mandates. The application inserts original source quotes and matter IDs. Read each complete original mandate for the actual issue, actor and achieved result. A lead record is not evidence that the lead personally performed every firm action. Preserve the required number of distinct contributions; these bindings do not certify semantic quality.'
            # Include full register restrictions; only own eligible sources carry narrative evidence.
            from core.role_evidence import matter_names_person
            from core.editorial_case import support_ids
            eligible=support_ids(package,strategy)
            ids={s['matter_id'] for s in c['supporting_matters']}
            ids.update(m['id'] for m in package['matters'] if m['id'] in eligible and matter_names_person(c['name'],m))
            payload={'package':{**common,'lawyers':[p for p in package.get('lawyers',[]) if (p.get('name') or p.get('fullName'))==c['name']],
                'matters':[m for m in package['matters'] if m['id'] in ids]},
                'privacy_register':construction_bindings.privacy_register(package),
                'shared_decision':c,'source_obligations':person_obligations(state.get('case_requirements',{}),c['name']),
                'eligible_support_ids':sorted(ids & eligible)}
            # v1.0.101: names and figures that stay private, given BEFORE prose.
            from core.client_identity import profile_identity_table
            from core.public_privacy import public_disclosure
            person=payload['package']['lawyers'][0] if payload['package']['lawyers'] else {}
            payload['profile_identities']=profile_identity_table(person,package)
            payload['public_disclosure']=public_disclosure(package,ids)
            # v1.0.108: the decisive passages the shared plan chose for each of
            # this person's mandates (results, stage, scale). The B9 writer had
            # to rediscover them in long records and lost them when grouping
            # (DeForest/Ramos: most depth/personal_case failures were an
            # omitted achieved result or a result rewritten as an aim).
            payload['mandate_results']={m['matter_id']:m.get('decisive_source_quotes',[]) for m in work.get('matters',[])
                                        if m.get('matter_id') in ids and m.get('decisive_source_quotes')}
            # v1.0.130: a mandate whose proof the plan decided reaches B9 as that
            # clause, without the narrative it kept re-telling (v1.0.129 probes).
            proofs=editorial_strategy.proof_clauses(c,ids,completed_clauses(pending,c['name']))
            if proofs:
                payload['package']['matters']=[editorial_strategy.proof_record(m,proofs[m['id']]) if m['id'] in proofs else m
                                               for m in payload['package']['matters']]
                payload['mandate_results']={k:v for k,v in payload['mandate_results'].items() if k not in proofs}
                payload['proof_clauses']=proofs
                task+='\n'+editorial_strategy.PROOF_B9
            if bindings is not None:payload['source_bindings']=bindings
        else:
            schema=strict_model('InstitutionalProse',model_fields(full,('b10','c2','institutional_execution')))
            if source_owned:schema=construction_bindings.institutional_schema(full,work['case_plan'])
            selected={d['matter_id'] for d in strategy['matters'] if d['disposition']=='core'}
            task=INSTITUTION_TASK;payload={'package':{**package,'matters':[m for m in package['matters'] if m['id'] in selected]},
                'privacy_register':construction_bindings.privacy_register(package),
                'shared_decisions':decision_snapshot(work),'strategy':strategy,
                'original_strategy':work.get('original_strategy',''),
                'department_size':department_size(package)}
            from core.public_privacy import public_disclosure
            payload['public_disclosure']=public_disclosure(package,selected)
            proofs=editorial_strategy.presented_proofs(work.get('candidates'),((pending.get('proof_completion') or {}).get('clauses') or {}))
            if proofs:
                payload['proof_clauses']=proofs
                task+='\n'+editorial_strategy.PROOF_C2
            if source_owned:
                payload['argument_bindings']={f'A{i+1:02d}':a for i,a in enumerate(work['case_plan']['institutional_arguments'])}
                task += '\nReturn institutional_execution for every supplied argument_bindings key, with distinct exact B10 and C2 passages. These argument_bindings are the shared core pillars to execute, not a cap on B10 structure: B10 must also cover opening thesis, sectors, footprint/growth when evidenced, and department leadership/bench depth. The application inserts the canonical argument index; do not select or reorder a different plan.'
        feedback=pending.get('unit_feedback') or {}
        correcting=feedback.get('unit')==unit
        if correcting:
            # The validator already said exactly what is wrong with this unit's
            # last response. Give that diagnosis back once and ask for the same
            # unit corrected, instead of stopping the whole case.
            payload={**payload,'validator_feedback':{'errors':feedback['errors'],'expected':feedback.get('expected',[]),
                     'rejected_response':feedback['rejected_response']}}
            task += CORRECTION_TASK
        return schema,task,payload,bindings,correcting,source_owned,kind,work

    prefetched={}
    while pending['pending_groups']:
        unit=pending['pending_groups'][0]
        schema,task,payload,bindings,correcting,source_owned,kind,work=build(unit)
        key=unit_key(unit)
        if key not in prefetched and state.get('durable_repair_steps') and not correcting and kind in PARALLEL_KINDS:
            batch=parallel_batch(pending)
            if len(batch)>1:prefetched.update(run_parallel(state,invoke,build,batch))
        if key in prefetched:
            outcome=prefetched.pop(key)
            if isinstance(outcome,BaseException):
                if any(not isinstance(o,BaseException) for o in prefetched.values()):
                    # Keep every paid sibling: process them first, this unit last.
                    pending['pending_groups'].append(pending['pending_groups'].pop(0))
                    prefetched[key]=outcome
                    continue
                failed=[getattr(e,'trace',None) for e in [outcome,*prefetched.values()] if isinstance(e,BaseException)]
                trace=trace+[t for t in failed if isinstance(t,dict)]
                if state.get('durable_repair_steps') and pending['completed_units']:
                    pending['content_hash']=digest(work)
                    return {'development':copy.deepcopy(work),'development_validated':False,'errors':[],
                            'development_repair_unlocatable':False,'repair_continuation':pending,'trace':trace}
                raise outcome
            value,entry=outcome
            trace=trace+[entry]
        else:
            value,new_trace=invoke({**state,'trace':trace,'rag_unit':kind},'development',schema,task,payload)
            if len(new_trace)>len(trace):
                new_trace=[*new_trace[:-1],{**new_trace[-1],'construction_unit':copy.deepcopy(unit)}]
            trace=new_trace
        try:
            value=schema.model_validate(value).model_dump()
            if kind=='plan':
                if pending.get('plan_binding_contract') == reserve_comparisons.VERSION:
                    value = reserve_comparisons.expand_plan(value, strategy)
                value=reconcile_categories(value,package,state.get('ranking_verification'))
                value=recover_plan(package,strategy,value,pending,correcting,source_owned)
                validate_plan(package,strategy,value)
                work.update(value)
                schedule_writing(package, strategy, pending)
            elif kind=='plan_comparisons':
                pending['plan_comparison_recovery']['attempted'] = True
                completed = copy.deepcopy(work)
                completed['comparisons'] += reserve_comparisons.expand(value, bindings)
                completed = recover_plan(package, strategy, completed, pending, correcting, False)
                validate_plan(package, strategy, completed)
                work.update(completed)
                pending['plan_comparison_recovery']['completed'] = True
                schedule_writing(package, strategy, pending)
            elif kind=='proofs':
                completion=pending['proof_completion']
                completion['clauses']=editorial_strategy.completed_proofs(completion['missing'],value.get('proofs'))
            elif kind=='matters':
                if source_owned:
                    value,receipts=construction_bindings.expand_matters(value,bindings)
                    pending.setdefault('anchor_bindings',[]).extend(receipts)
                if sorted(m['matter_id'] for m in value['matters'])!=sorted(unit['ids']):raise ValueError('Narrative batch must cover each owned matter exactly once')
                from core import source_reservations
                faults=(status_faults(package,value['matters'])+matter_shape_faults(package,value['matters'])+source_reservations.matter_faults(package,value['matters'])
                        +editorial_strategy.conflict_faults(package,value['matters'])+editorial_strategy.opening_faults(package,value['matters'])
                        +__import__('core.fact_check',fromlist=['x']).form_enumeration_faults(package,value['matters']))
                if faults and not correcting:raise ValueError('; '.join(faults))
                if faults:pending.setdefault('status_observations',[]).extend(faults)
                values={m['matter_id']:m for m in value['matters']}
                work['matters']=[{**m,**values.get(m['matter_id'],{})} for m in work['matters']]
            elif kind=='bio':
                if source_owned:value=construction_bindings.expand_biography(value,bindings)
                # Style rules the prompt alone has not held: title in the first
                # sentence and varied paragraph openings, enforced in code.
                from core import biography_openings,biography_shape,prose_rules,source_reservations
                profile={**work['candidates'][unit['index']],**value}
                profile,titled=biography_openings.place_title(profile,package)
                profile,_=prose_rules.polish_candidate(profile,package)
                from core.biography_depth import settle_depth
                profile,settled=settle_depth(profile)
                if settled:pending.setdefault('bio_style',[]).append({'candidate':profile['name'],'depth_settled':True})
                shape=biography_shape.faults(profile)+source_reservations.bio_faults(package,profile)+privacy_faults(package,strategy,profile)+editorial_strategy.retold_faults('B9 of '+str(profile.get('name')),profile.get('submission_bio',''),work.get('matters'))+editorial_strategy.b9_narration_faults(package,str(profile.get('name')),profile.get('submission_bio','') if profile.get('recommendation')=='present' else '')
                prior=(pending.get('shape_fallback') or {}).get(key)
                if shape and not correcting:
                    # Ángela's B9 architecture, checked before review: one
                    # self-correction with the exact expectation; this draft is
                    # kept in case the correction is worse.
                    pending.setdefault('shape_fallback',{})[key]={'fields':{k:profile[k] for k in value},'faults':len(shape)}
                    raise ValueError('; '.join(shape))
                if correcting and prior and len(shape)>prior['faults']:
                    profile={**profile,**prior['fields']}
                    shape=biography_shape.faults(profile)+source_reservations.bio_faults(package,profile)+privacy_faults(package,strategy,profile)+editorial_strategy.retold_faults('B9 of '+str(profile.get('name')),profile.get('submission_bio',''),work.get('matters'))+editorial_strategy.b9_narration_faults(package,str(profile.get('name')),profile.get('submission_bio','') if profile.get('recommendation')=='present' else '')
                    pending.setdefault('bio_shape',[]).append({'candidate':profile['name'],'kept_prior':True})
                if shape:pending.setdefault('shape_observations',[]).extend(shape)
                (pending.get('shape_fallback') or {}).pop(key,None)
                profile,trace,style=biography_openings.vary_openings(state,invoke,profile,trace)
                if titled or style:
                    pending.setdefault('bio_style',[]).append({'candidate':profile['name'],'title_placed':titled,**(style or {})})
                work['candidates'][unit['index']].update({k:profile[k] for k in value})
            else:
                if source_owned:value=construction_bindings.expand_institutional(value,work['case_plan'])
                faults=length_faults(package,value)+leadership_faults(package,value)+team_link_faults(package,value)+aspiration_faults(package,value)+headcount_faults(package,value)+objective_faults(package,value)+editorial_strategy.section_faults(package,value,work.get('matters'))
                if faults and not correcting:
                    # Ángela's rules: B10 within 500 words and C2 within 1,000,
                    # never collapsing the original, and the original's leadership
                    # structure kept. One self-correction states the exact expectation.
                    raise ValueError('; '.join(faults))
                if faults:pending.setdefault('length_observations',[]).extend(faults)
                work.update(value)
        except Exception as error:
            # Retain the rejected response and usage without replaying a paid unit.
            corrections=pending.setdefault('unit_corrections',{})
            key=unit_key(unit)
            pending.setdefault('rejected_responses',[]).append({'unit':copy.deepcopy(unit),'error':str(error)[:4000],
                'correction':corrections.get(key,0)})
            remaining=list(pending['pending_groups'])
            pending['failed_unit']=unit;pending['rejected_response']=value
            pending['validation_error']=str(error);pending['pending_groups']=[]
            pending['content_hash']=digest(work)
            if kind=='proofs':
                # v1.0.130: a failed completion never stops the case and is never
                # re-bought: those mandates reach B9 with their full record.
                pending['proof_completion']['error']=str(error)[:300]
                for stale in ('failed_unit','rejected_response','validation_error','unit_feedback'):pending.pop(stale,None)
                pending['pending_groups']=remaining
                pending['completed_units'].append(unit);pending['pending_groups'].pop(0)
                pending['content_hash']=digest(work)
                if state.get('durable_repair_steps') and pending['pending_groups']:
                    return {'development':copy.deepcopy(work),'development_validated':False,'errors':[],
                            'development_repair_unlocatable':False,'repair_continuation':pending,'trace':trace,
                            'development_build_report':{'version':VERSION,'completed_units':pending['completed_units'],
                                'remaining_units':len(pending['pending_groups'])}}
                continue
            if kind == 'plan' and prepare_comparison_completion(package, strategy, pending, plan_schema):
                pending.pop('unit_feedback',None)
                if not state.get('durable_repair_steps'):
                    continue
                return {'development':copy.deepcopy(pending['work']), 'development_validated':False,
                        'development_repair_unlocatable':False, 'repair_continuation':pending, 'errors':[], 'trace':trace}
            if corrections.get(key,0)<MAX_UNIT_CORRECTIONS:
                # Self-correct the same unit once with the validator's own
                # diagnosis and the concrete expected content. Completed
                # units, sources and usage are kept.
                corrections[key]=corrections.get(key,0)+1
                expected=[]
                if kind in ('plan','plan_comparisons') and isinstance(value,dict):
                    from core import plan_recovery
                    expected=plan_recovery.expectations(package,strategy,value if kind=='plan' else work,str(error).split('; '))
                pending['unit_feedback']={'unit':copy.deepcopy(unit),'errors':str(error)[:4000],'expected':expected,'rejected_response':value}
                for stale in ('failed_unit','rejected_response','validation_error'):pending.pop(stale,None)
                pending['pending_groups']=remaining
                pending['content_hash']=digest(work)
                if not state.get('durable_repair_steps') or any(not isinstance(o,BaseException) for o in prefetched.values()):
                    # Paid sibling responses of the same parallel batch are still
                    # in memory: correct this unit now and keep them, never re-buy.
                    continue
                return {'development':copy.deepcopy(work),'development_validated':False,'errors':[],
                        'development_repair_unlocatable':False,'repair_continuation':pending,'trace':trace,
                        'development_build_report':{'version':VERSION,'completed_units':pending['completed_units'],
                            'remaining_units':len(remaining),'self_correction':{'unit':copy.deepcopy(unit),'error':str(error)[:600]}}}
            prior=(pending.get('shape_fallback') or {}).pop(key,None)
            if kind=='bio' and prior:
                # The correction of a B9 shape broke another contract: keep the
                # earlier valid draft (shape recorded as an observation), never stop.
                work['candidates'][unit['index']].update(prior['fields'])
                pending.setdefault('bio_shape',[]).append({'candidate':work['candidates'][unit['index']]['name'],
                    'kept_prior':True,'correction_error':str(error)[:300]})
                for stale in ('failed_unit','rejected_response','validation_error','unit_feedback'):pending.pop(stale,None)
                pending['pending_groups']=remaining
            else:
                pending.pop('unit_feedback',None)
                return {'development':copy.deepcopy(work),'development_validated':False,
                    'repair_continuation':pending,'development_repair_unlocatable':True,
                    'errors':['La construcción conservó una respuesta que no cumple el contrato: '+str(error)],
                    'trace':trace}

        pending['completed_units'].append(unit);pending['pending_groups'].pop(0)
        if (pending.get('unit_feedback') or {}).get('unit')==unit:pending.pop('unit_feedback')
        pending['content_hash']=digest(work)
        if pending['pending_groups'] and state.get('durable_repair_steps') and not any(not isinstance(o,BaseException) for o in prefetched.values()):
            # A sibling whose provider outcome is unknown stays in the trace:
            # its possible cost is recorded and no second copy is bought blindly.
            trace=trace+[t for t in (getattr(e,'trace',None) for e in prefetched.values() if isinstance(e,BaseException)) if isinstance(t,dict)]
            return {'development':copy.deepcopy(work),'development_validated':False,'errors':[],
                    'development_repair_unlocatable':False,'repair_continuation':pending,'trace':trace,'development_build_report':{
                        'version':VERSION,'completed_units':pending['completed_units'],'remaining_units':len(pending['pending_groups'])}}
    work.update(version=DEVELOPMENT_VERSION, execution_contract=EXECUTION_CONTRACT,
                personal_quality_contract=PERSONAL_QUALITY_CONTRACT, biography_depth_contract=DEPTH_CONTRACT)
    # Known editorial answers are applied in code before any review: form
    # vocabulary, auditor voice, confirmed headship, duplicated value lines.
    from core.prose_rules import polish_proposal
    work,prose_report=polish_proposal(package,work)
    proposal=bind_development(package,full.model_validate(work).model_dump(),strategy)
    proposal['version']=DEVELOPMENT_VERSION
    proposal['construction_contract']=VERSION
    errors=development_errors(package,strategy,proposal)
    from core.construction_quality import initial_quality
    first_pass=initial_quality({**state,'development':proposal})
    return {'development':proposal,'development_validated':not errors,'errors':errors,'trace':trace,
            'development_repair_unlocatable':False,
            'repair_continuation':None,'development_build_report':{'version':VERSION,
                'completed_units':pending['completed_units'],'remaining_units':0,
                'decision_hash':digest(decision_snapshot(proposal)),
                'binding_contract':pending.get('binding_contract'),
                'plan_binding_contract':pending.get('plan_binding_contract'),
                'plan_comparison_recovery':pending.get('plan_comparison_recovery'),
                'anchor_bindings':pending.get('anchor_bindings',[]),
                'record_inventory':__import__('core.record_inventory',fromlist=['x']).report(pending.get('anchor_bindings',[])),
                'dropped_support':pending.get('dropped_support',[]),
                'unit_corrections':pending.get('unit_corrections',{}),
                'plan_fixes':pending.get('plan_fixes',[]),
                'bio_style':pending.get('bio_style',[]),
                'prose_rules':prose_report,
                'length_observations':pending.get('length_observations',[]),
                'status_observations':pending.get('status_observations',[]),
                'bio_shape':pending.get('bio_shape',[]),
                'shape_observations':pending.get('shape_observations',[]),
                'rejected_responses':[{k:v for k,v in r.items()} for r in pending.get('rejected_responses',[])],
                'first_pass_quality':first_pass,
                'initial_validation':{'errors':list(errors),'passed':not errors,'semantic_quality':'not_yet_measured'}}}
