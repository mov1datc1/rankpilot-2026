"""The firm's own record is the inventory of what a work highlight keeps (v1.0.137).

Why. A work highlight was written from the plan's anchors: four to six quotations per matter
chosen in one call for the whole case (legal issue, concrete work, result, scale, roles), and
the writer's answer was bound to those anchors only. Measured on a real case whose original
the editorial owner had edited herself (285 strategic elements in fifteen matters): an element
held by an anchor was lost 5 % of the times, an element outside them 34 %. The plan anchored
78 % of the legal work and 81 % of the results, and 20 % of what says who the client is, 20 % of
the economic or sectoral context and 17 % of why the mandate matters. Rewriting the same matter
with the same instructions and anchors that covered every sentence of the record brought the
lost elements back; removing the phrases that ask for density changed nothing.

So the inventory is not a selection. Every sentence of the firm's own record that the plan's
anchors do not already hold is added to what the writer's answer is bound to: the narrative
carries it (reorganised, consolidated or refined) or the writer says why it must not appear.
Her principle: information may be reorganised, consolidated or refined, but must not be
removed merely to achieve conciseness. There is no word count in either direction.

The application derives the units from fields it already holds; it interprets no prose. The
description a form pastes after the client's name, which the client field of the delivered
form does not print, is a unit too.
"""
import re

from core import client_identity

VERSION = 'record-inventory-v1'
WITHHELD = ('confidential', 'contested', 'no_fact', 'repeated')
HELD_SHARE = 0.8
MIN_WORDS = 3

TASK = '''THE ORIGINAL RECORD IS THE BASELINE. source_bindings gives, for each matter, record units
next to the plan's anchors: the remaining sentences of the firm's own record of this mandate
(who the client is and what it does, its place in its market, the economic, sectoral or
regulatory setting, the commercial stakes, why the mandate matters, parts of the work). The
narrative keeps the information of every unit. You may reorganise it, consolidate it with
other sentences and refine its wording inside your own structure; you may not leave it out to
be shorter. For every unit return record_execution: passage is the exact passage of this
narrative that carries its information, and withheld stays empty. Use withheld, with an empty
passage, only when the information must not appear in this narrative:
- confidential: an original restriction covers it in this destination (state it qualitatively
  when that keeps its value, and then it is carried, not withheld);
- contested: fact_sheet gives that very fact in two incompatible versions;
- no_fact: the sentence is praise that states no fact about the client, the mandate or the work;
- repeated: another anchor or unit already carries the same information.
Brevity is never a reason. A value printed in its own field is not restated as a figure; the
rest of the sentence that mentions it is still carried.'''

_STOP = set('the a an of and or in to for with by on at as is are was were be been its it this that which from into their our '
            'his her has have had not no than under over between both also while more most'.split())
_SENTENCE = re.compile(r'(?<=[.!?])\s+(?=["“(\[]?[A-ZÁÉÍÓÚÑ0-9])')
_LEAD = re.compile(r'^[\s\-–—,:;.]+')


def _words(text):
    return [w for w in re.findall(r'[a-záéíóúñü0-9]+', str(text or '').lower()) if w not in _STOP and len(w) > 2]


def _sentences(text):
    return [s.strip() for line in str(text or '').splitlines() for s in _SENTENCE.split(line.strip()) if s.strip()]


def client_description(matter):
    """What the client field says after the client's name (the delivered client field prints the name only)."""
    described = str(matter.get('clientDescription') or '').strip()
    raw = str(matter.get('client') or '').strip()
    name = str(matter.get('client_name') or '').strip() or client_identity.clean_name(raw)
    rest = _LEAD.sub('', raw[len(name):]).strip() if name and raw.lower().startswith(name.lower()) else ''
    return [text for text in dict.fromkeys((rest, described)) if len(text.split()) >= MIN_WORDS]


def units(matter):
    """The firm's own sentences about this mandate, in the order of the record, each once."""
    narrative = matter.get('rawNotes') or matter.get('summary') or ''
    found = _sentences(narrative) + _sentences(matter.get('otherInfo')) + client_description(matter)
    return [unit for unit in dict.fromkeys(found) if len(unit.split()) >= MIN_WORDS]


def held(unit, anchors):
    """A unit is already held when the plan's anchors contain it or nearly all of its content words."""
    text = ' '.join(str(a or '') for a in anchors)
    flat = re.sub(r'\s+', ' ', text.lower())
    if re.sub(r'\s+', ' ', unit.lower()) in flat:
        return True
    words = set(_words(unit))
    if not words:
        return True
    pool = set(_words(text))
    return sum(1 for w in words if w in pool) / len(words) >= HELD_SHARE


def missing(matter, anchors):
    """The units of the record that the plan's anchors do not hold."""
    return [unit for unit in units(matter) if not held(unit, anchors)]


def for_plan(package, evidence_plan):
    """{matter_id: [units]} for the matters of one writing unit."""
    register = {m.get('id'): m for m in package.get('matters', [])}
    return {entry['matter_id']: missing(register.get(entry['matter_id'], {}),
                                        [entry.get('legal_issue_source_quote'), *(entry.get('decisive_source_quotes') or [])])
            for entry in evidence_plan}


def report(receipts):
    """What happened to the record units of a case: carried, withheld by reason, or neither."""
    records = [r for r in receipts if r.get('kind') == 'record']
    withheld = {reason: sum(1 for r in records if r.get('withheld') == reason) for reason in WITHHELD}
    carried = sum(1 for r in records if not r.get('withheld') and r.get('binding_verified'))
    return {'version': VERSION, 'units': len(records), 'carried': carried,
            'withheld': {k: v for k, v in withheld.items() if v},
            'unaccounted': len(records) - carried - sum(withheld.values())}
