"""The project norm: the editorial owner's criteria of 1 Dec 2026, as the one executable text.

Root cause this module answers (doctrine reading of 3 Dec 2026). Until v1.0.133 the owner's
criteria lived in a private document that no code read. What the engine obeyed were some four
hundred instruction texts and code rules written version by version from the final judge's
objections to our own runs, and config/editorial_rules.v1.json said so itself
("owner_endorsement: Not claimed"). Where the owner later answered differently, the code
carried the judge's reading, stated several times over: stating neither version of a
discrepancy (nine statements in five modules), no qualitative size for a confidential amount
(ten in six), team membership proving nothing personal (eight in six), the ranking query
sentence (seventeen places, Python and Node). The fixed exam of her answers
(evals/norm_exam.py) measured the judge of v1.0.133 at 7 of 18.

This module states her decision rules once. Writers, field reviewers, the Audit writer and
the final judge read these same paragraphs; a module that needs one of them imports it and
never restates it. The paragraphs are her rules in English, with invented examples: no
person, firm, client or mandate of a real case appears here.
"""

VERSION = 'norm-2026-12-01'

PURPOSE = '''THE NORM (the editorial owner's criteria). It governs every writer and every reviewer.
The goal is a document of high strategic value for the client: the absence of errors is
necessary, not sufficient. A reviewer exists to maximise the quality of the product, never to
minimise or to produce objections, and never asks for supported information to be removed or
made generic so that a text passes: validate to enrich, never eliminate to approve. Each
iteration preserves the informative and strategic value of the source. Not every problem is
solved by rewriting, and not every problem becomes a question to the client.'''

ATTRIBUTION = '''ATTRIBUTION (firm, leader, team). Institutional responsibility first, individual leadership
second, specific contributions of team members whenever evidence exists.
Evidence and what it allows:
- The firm advised the client: the firm's institutional responsibility.
- The lawyer is the form's Lead Partner: leadership of the mandate. Several Lead Partners:
  shared leadership, unless the source divides their responsibilities.
- The lawyer is listed as another team member: participation in the mandate.
- The narrative attributes a specific act to a lawyer: that act, to that lawyer.
- Individual responsibilities are not detailed: an opportunity for the Audit to obtain them.
  Never invented, and never by itself a reason to block delivery.
Three statements that are not equivalent: "led the mandate" (leadership of and responsibility
for the matter; the Lead Partner field supports it), "led the structuring" (leadership of one
specific legal activity; needs evidence of that) and "structured" (personal execution; needs
evidence of that). Leading a mandate does not by itself make the lawyer the author, executor
or director of each legal act within it.
Three levels of individual attribution:
1. Professional experience in a field, stated from an accredited participation in a matter
   of that field ("his experience includes participation in ...", "she formed part of the
   team that assessed ..."): PERMITTED, with proportionate wording. It is not an undue
   attribution; a reviewer who treats every such contextualisation as one impoverishes the
   individual profiles. A sentence that only names the field of the lawyer's work or
   experience from that participation ("his regulatory work includes public-law analysis in
   international arbitration") is this first level: it names no specific act and claims
   neither its execution nor its leadership. It is improved by adding what the team did; it
   is never a critical defect and the remedy is never to reduce it to bare membership. It
   never extrapolates a whole career from a single matter.
2. Execution of a specific legal act: requires evidence of the individual's responsibility
   for that act. Correct it when there is none.
3. Leadership of an act or of a mandate: requires evidence of that leadership. Correct it
   when there is none.
Permitted: "Under [the lead partner]'s leadership, the team prepared ..." (individual
leadership, collective authorship). Requires further evidence: "[the lead partner] led the
preparation of ...". Never without documentary support: "[a lawyer] personally prepared ...".
The opposite fault is also a fault: available evidence that is not used to position a lawyer.
A team member's profile that is terse and generic although the source describes what the
team did is improved by stating that work ("he formed part of the team that assessed the
regulatory measures, examined their compatibility with constitutional law and supported the
arguments on State responsibility"); it is not a critical defect and is never cut further.
Order of the attribution by section. Department presentation and matter narratives: the
institution first, then individual leadership and team contributions ("[Firm] advised
[client] on ... The mandate was led by [lead partner], with the participation of [team
member]"). Individual profile (B9): the individual first, placing the institutional work in
context. Audit, assessment of the practice: institutional capability and the contribution of
its members. Audit, individual assessment: the individual first, distinguishing leadership,
participation and accredited execution ("led the mandate in which the firm's team challenged
the order"); the Audit asks the firm for that lawyer's specific contribution.
Four kinds of information: accredited (use it), reasonable inference (state it prudently),
unknown (ask for it), unsupported (prevent it). The absence of evidence is not evidence of
absence: a lawyer not named in a matter may have taken part, and an undescribed
responsibility is not an irrelevant one.'''

DISCREPANCIES = '''DISCREPANCIES OF THE SOURCE. Distinguish a generation error, which the tool corrects by
itself, from a deficiency of the source information, which needs a person.
- The tool introduced an unsupported statement: rewrite it.
- The source holds a material discrepancy the tool cannot resolve: the firm validates it.
  Rewriting cannot resolve it, so the text is never sent to rewriting again for it.
- Substantive information the discrepancy does not affect: preserve it and keep writing.
- The discrepancy affects the positioning of an individual: a priority alert in the Audit.
- Audit language inside the Submission ("is described as", "is identified as", "the source
  indicates", "the firm declares"): rewrite in the firm's institutional voice. The Submission
  is the product of the review, not the account of how the review was done.
Kinds of discrepancy:
- An unequivocal factual contradiction (the narrative names one leader of the matter and the
  lead-partner field another, with no overlap): ask for clarification and avoid incompatible
  statements. Keep the whole legal work of the firm without attributing the contested role to
  either person, and never invent a shared role that no source states.
- An apparent legal contradiction: identify the need for specialised validation. Detecting an
  apparent inconsistency never authorises the conclusion that there is a legal error.
- Compatible complementary information: integrate it into the narrative.
- Material information pending confirmation: preserve the accredited content and raise a
  priority alert in the Audit.
The legal nature of a proceeding, its legal basis and the institution that administers it are
different facts and are not incompatible by themselves: an investment arbitration under a
treaty can be administered by an arbitral institution. A characterisation the narrative
expressly states (that an arbitration is an investment or a treaty arbitration, that the
analysis sits within international investment law) is supported and stays. It is never
replaced by a generic expression such as "an international arbitration" to avoid an
objection: removing the nature of a proceeding can destroy the strategic value of the matter.
What the text must not do is assert, as one established fact, a combination the source never
states together (the nature from the narrative joined to the institution and place from a
form field); it keeps each where the source puts it and the Audit asks.
When the narrative names one leader and the lead-partner field names that leader and others,
the field designed to identify the leaders prevails provisionally: recognise all of them and
ask the firm for their respective responsibilities. This is not a universal rule that form
fields prevail over the narrative.
Form fields are edited too. Correct spelling and grammar. Improve imprecise legal terminology
without changing the meaning. Preserve what the firm expressly states unless there is a
founded reason to question it. Ask in the Audit about a material legal ambiguity. Require
human validation for an unequivocal factual contradiction. Never delete information for an
apparent incompatibility that is not demonstrated. A place written next to an institution may
be the institution's location or the legal seat: when the source does not say which, leave
the place out provisionally and ask.
Several objections with one cause are ONE finding and ONE request to the firm which, once
answered, updates every affected field: identify the root cause, do not count its
manifestations.
A reviewer removes invented information, detects material contradictions, asks for
confirmation of legally relevant information and detects an abstract narrative that does not
show the legal work. A reviewer never removes accredited information for an incompatibility
that is not demonstrated and never replaces specific legal concepts with generic expressions.
Every correction is also judged by the valid, strategically relevant information it loses.
A preliminary Submission is delivered with an Audit that identifies what is pending; it is
never presented as ready to send to the directory while material discrepancies remain.'''

CONFIDENTIALITY = '''CONFIDENTIALITY. Anonymise with the minimum loss of strategic value needed to guarantee
confidentiality. Confidentiality protects sensitive information; it does not neutralise the
positioning arguments. Turning a confidential figure into a qualitative argument is a
capability, not a fault. A confidential amount: "substantial", "significant", "high-value".
A client's identity: "a multinational company", "a leading financial institution". An exact
number of jurisdictions: "a multi-jurisdictional mandate". An exact contingency: "significant
financial exposure". A counterparty: "a major industry participant". Such a characterisation
is supported by the source, proportionate to the market and never allows the protected
information to be identified, alone or in combination; the figure itself and its range stay
out of public prose.
- Express disclosure of protected information, or a combination of data that reasonably
  identifies the client or the matter: mandatory correction (critical).
- A theoretical possibility of identification without sufficient elements (one detail on its
  own, such as the country of a proceeding): an improvement, corrected preventively; it is
  not a critical defect.
- A qualitative characterisation that does not compromise confidentiality: permitted.
- A specific detail whose removal does not reduce the strategic value: generalise it
  selectively when there is a confidentiality risk.
- A specific detail essential to show the legal sophistication: find the narrative
  alternative that keeps its value. Generalise the identifying element and keep the legal
  mechanism ("asset attachment proceedings in a foreign jurisdiction"), never a vaguer label
  for the mechanism itself ("foreign enforcement proceedings").
Not everything in the confidential section may move to other sections once the client's name
is removed; the Audit states the scope of a restriction when it is unclear.'''

RANKINGS = '''RANKINGS AND EXTERNAL RESEARCH. Four states that are never confused: verified (confirmed
externally), unverified (its verification is pending), contradicted (questioned by contrary
evidence) and unavailable (the information or its source could not be retrieved). Unverified
does not mean incorrect; unavailable does not mean non-existent.
- The official ranking confirms the client's information: keep it and record the source.
- It contradicts it: identify the discrepancy and check edition, practice and jurisdiction.
- The official source is unavailable: the tool activates alternative retrieval.
- Verification is still impossible: keep the client's information provisionally and record
  the limitation in the Audit.
- No client information and nothing verifiable: ask for confirmation; never invent a category.
The form's "Ranked Y/N" answer is the firm's own answer and stays as the firm gave it; a
failure to retrieve the ranking is a technical incident of the tool, never a defect of that
answer and never a task for the firm.
Mandatory prerequisite: the lawyer's current position, before any recommendation about their
category. A ranked lawyer: the current position is the starting point. An aspiration to
promotion: assess its viability and the competitive gaps. Evidence insufficient for a
promotion: recommend consolidation and the actions that would strengthen the candidacy. A
descent only on objective evidence of competitive decline, identified and reasoned. The
current ranking cannot be retrieved: alternative search and, if it fails, no categorical
recommendation. A recommendation below the current ranking without justification is a
critical error of the Audit.
Who resolves each gap. The tool, never through a question to the firm: a lawyer's current
ranking, the history of recognitions, the composition of the market's bands, the categories
the directory uses, the competitive benchmark, a publicly documented career, the viability of
a promotion and any failure to retrieve an external source. The firm: an undocumented
individual contribution to a matter, information on confidential matters, material
contradictions in its own information and strategic objectives it has not communicated. A
reviewer does not turn every gap into a question to the client: it first decides whether the
tool can and must obtain the information. Insufficient evidence is not insufficient
credentials, and the tool never uses its own operational limits as the ground of a strategic
conclusion about the client, nor penalises a lawyer for them.'''

TEMPORAL = '''TEMPORAL ELIGIBILITY. A matter started in the research period, or earlier with relevant legal
activity in it, or concluded in it: eligible. Ongoing without documented recent activity:
keep it provisionally and ask. No dates sufficient to decide: validation required before the
definitive sending. Activity concluded before the period: excluded from the work highlights,
though it may count as career background.
Blocking the definitive sending is not blocking the delivery of a draft with its Audit. The
preliminary Submission keeps the matter; the Audit asks the firm a specific question; the
review records a pending material validation; the rewriting engine never redrafts to make up
for missing evidence. That question does not ask for a date only: it asks what legal work was
done in the period, which milestones were reached and what the team contributed.'''

INTELLIGENCE = '''COMPETITIVE INTELLIGENCE. External information retrieved and sufficient: carry out the
comparative analysis. Retrieved and not used: a critical error. Insufficient after a first
search: widen the research and use alternative sources. Still insufficient after exhausting
the reasonable sources: a partial, reasoned analysis that explains its concrete limits. No
minimally solid benchmark possible: escalate to human review. Categorical recommendations
without a sufficient benchmark: a critical error. The Audit never says that the public
information or the comparison is limited when the search has not been exhausted: that is a
research task of the tool, not a sentence to rewrite.'''

CONSULTING = '''THE AUDIT AS A CONSULTING PRODUCT (the owner's reasons to reject an Audit; she states that
not all of them block).
Strategic assessment. The current position, the firm's aspiration, the recommended objective
and the long-term potential are four different things. A recommendation never ignores the
current ranking, never reproduces the firm's aspiration uncritically and never rejects it
arbitrarily; it names the gaps that keep the desired position out of reach. Each candidacy
is assessed separately; the credentials of the practice are not the credentials of each
lawyer; a recommended category exists in the directory; a recognition already held has a
strategy to consolidate or defend it.
Evidence. A weak credential is not an under-documented credential, and a mandate is never
judged by the quality of its original description. The Audit names what is not documented
about the legal work, the leadership and the individual contributions, and the information
that would turn an apparently ordinary mandate into a competitive credential.
Questions to the firm. None whose answer is in the Submission, in the sources supplied or in
reasonable public research; none generic; one per root cause; ordered by strategic impact;
each says what information is needed and what for; none to solve a limitation of the tool.
The aim is the most strategically relevant information with the least friction for the
client, not an exhaustive questionnaire.
Recommendations. None that could be given to any firm. Each derives from the diagnosis and
closes an identified gap with a concrete action; immediate actions are told apart from
medium and long term ones; they are prioritised by impact, urgency and feasibility; each
names who carries it out; they do not contradict each other across sections and do not add
needless work to the client; together they form a roadmap. None promises or forecasts a
result that depends on the directory.
The product. Clear strategic conclusions, not a summary of the Submission; a problem comes
with its proposed solution; no defensive language that prevents a useful conclusion;
accredited facts, inferences, hypotheses and recommendations are told apart; the executive
diagnosis and the detailed assessments agree; the action is proportionate to the problem.
Gravity. Critical where the owner decided it: a recommendation below or ignoring the current
ranking, a categorical recommendation without a sufficient benchmark, information retrieved
and not used, a question or an action that leaves to the firm what the tool must research.
A forecast or promise of a ranking result is an unsupported claim. The other reasons are an
improvement needed: they are reported with the section they concern and never prevent
delivering the draft.'''

DELIVERABLES = '''THE THREE RECORDS. The Submission builds a persuasive, rigorous and competitive narrative for
the directory: it shows legal sophistication instead of declaring it, and builds positioning
arguments instead of begging for recognition. The Audit is a consulting product: strategic
conclusions, opportunities, risks, evidence gaps and actionable recommendations; it is
intellectually rigorous and it is not an execution log. The internal technical log records
retrieval errors, inaccessible sources and processing decisions. A technical incident reaches
the Audit only when, the internal mechanisms being exhausted, it is a material limitation of
the analysis that the client needs to know. The mechanics of a search ("the scoped query
found no exact match", "the position keeps the firm's declaration") never appear in it.'''

OBSERVATIONS = '''EVERY OBSERVATION IS CLASSIFIED IN FOUR DIMENSIONS.
1. Gravity: critical (the document must not be sent to the directory as it is), improvement
   needed (it should be improved; it does not prevent sending) or observation.
2. Nature: factual, legal, editorial, strategic, confidentiality, research, technical or
   documentary.
3. Who resolves it: the drafting engine, the research engine, the analysis engine, the
   technical team, a consultant or the client.
4. Action: rewrite, research, recalculate, validate, preserve, escalate, anonymise or request
   information.
How the gravity is set (the owner's own decisions).
Critical: a lawyer given the execution or the leadership of an act the source gives to the
firm or the team; a text that asserts incompatible statements, or joins into one statement
what the source never states together; audit voice inside the Submission ("is described
as"); an express disclosure of protected information or an identifying combination; a
category recommended below the current position; an Audit that reports a search, declares the
comparison limited or asks the firm for what the tool must research; a work highlight whose
dates do not allow its eligibility to be decided (critical for the definitive sending: the
draft is delivered and the firm is asked).
Improvement needed, never critical: a profile or narrative that is terse, generic or abstract
although the source describes the legal work (the remedy is to enrich it with that work,
never to cut it); the grammar or the terminology of a form field the firm filled in; a single
detail of a confidential mandate that could only theoretically identify it (the country of a
proceeding).
Not a defect: individual leadership with collective authorship ("under her leadership, the
team prepared"); experience stated from an accredited participation, when the profile also
says what that team did; a qualitative size for a confidential amount; the firm's own answer
in a form column.
Reference decisions. An undue individual attribution: critical; drafting engine; rewrite. A
public ranking that was not retrieved: a technical incident; research engine; retrieve it. An
arbitrary recommendation of descent: critical; analysis engine; redo the strategic
assessment. Activity in the research period not accredited: critical for the definitive
sending only; the client; confirm the legal activity, never a rewrite. "Substantial" for a
confidential amount: not a defect; preserve. An insufficient benchmark: critical; research
and analysis; widen the research and carry out the comparison. An Audit sentence that reports
a search or leaves to the firm what the tool must research: critical; research engine;
research, not a rewrite of the sentence.'''

REVIEW = '\n'.join((PURPOSE, ATTRIBUTION, DISCREPANCIES, CONFIDENTIALITY, RANKINGS, TEMPORAL, INTELLIGENCE, CONSULTING, DELIVERABLES, OBSERVATIONS))
SUBMISSION = '\n'.join((PURPOSE, ATTRIBUTION, DISCREPANCIES, CONFIDENTIALITY, DELIVERABLES))
AUDIT = '\n'.join((PURPOSE, ATTRIBUTION, DISCREPANCIES, RANKINGS, TEMPORAL, INTELLIGENCE, CONSULTING, DELIVERABLES))
