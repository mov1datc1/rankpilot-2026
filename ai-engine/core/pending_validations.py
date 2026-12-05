"""What the firm must validate before the definitive delivery (v1.0.137).

Why. The application already holds, as facts of the case, the discrepancies of the firm's own
record: two incompatible versions of one fact, passages the record does not relate, a form
answer the narrative contradicts. It handed them to the Audit writer with an instruction to
ask about them, inside a list of at most eight questions that the same writer also spent on
reserves and exclusions. On a real case (4 Dec 2026) the editorial owner found that:
- the question about a mandate whose form field says it concluded in the client's favour,
  with a date, while its narrative tells it in the present tense, asked which version was
  right and nothing that would let the favourable result be used;
- an amount the firm itself had marked confidential stood in a publishable matter and no
  part of the tool said so. The final review did find it, in a verdict that was discarded.

So these validations are no longer left to a writer. The application derives them from fields
it already holds, writes each question itself (what to confirm and the evidence that would
turn the discrepancy into a credential) and prints them at the head of the questions to the
firm, with the delivery stated as provisional until they are answered. It changes no source
value and decides no version: «validate to enrich, not remove to approve».
"""
import re

VERSION = 'pending-validations-v1'
PREFIX = 'Validación pendiente. '

# An explicit mark on a datum: "Confidential: USD ...", "(confidential)", "[not for publication]".
_MARK = r'(?:strictly\s+|estrictamente\s+)?(?:confiden[ct]\w*|not\s+for\s+publication|no\s+publicar|no\s+publicable)'
MARKED_FIELD = re.compile(r'\b' + _MARK + r'\b', re.I)
MARKED_SENTENCE = re.compile(r'[(\[][^)\]]*\b' + _MARK + r'\b[^)\]]*[)\]]|\b' + _MARK + r'\s*:', re.I)
STATUS = re.compile(r'(?i)\b(?:status|estado|outcome|result|resultado|desenlace|completion|conclusi[oó]n|ongoing|concluded)\b')
SUBJECTS = (('status', 'el estado del asunto'), ('estado', 'el estado del asunto'), ('outcome', 'el resultado del asunto'),
            ('result', 'el resultado del asunto'), ('completion', 'la conclusión del asunto'), ('date', 'una fecha'),
            ('lead', 'quién lidera el asunto'), ('forum', 'el foro del procedimiento'), ('basis', 'la base jurídica'),
            ('amount', 'una cuantía'), ('value', 'una cuantía'))
# The short form fields a mark can sit in, with the name the firm knows them by.
FIELDS = (('value', 'el campo de valor'), ('completionDate', 'el campo de estado o fecha de conclusión'),
          ('crossBorder', 'el campo de jurisdicciones'), ('otherInfo', 'el campo de información adicional'))


def _clean(text, limit=220):
    value = ' '.join(str(text or '').split())
    return value if len(value) <= limit else value[:limit].rsplit(' ', 1)[0] + '…'


def _label(matter):
    return ' '.join(str(matter.get('client_name') or matter.get('client') or matter.get('name') or 'el asunto').split())


def _subject(conflict):
    raw = ' '.join(str(conflict.get('subject') or '').split())
    for word, spanish in SUBJECTS:
        if word in raw.casefold():
            return spanish
    return 'un hecho («' + raw + '»)' if raw else 'un hecho'


def marked_data(matter):
    """Data of a matter that the firm itself marks confidential: [(where, literal text)].

    A field that only says "Confidential" withholds its datum and marks nothing. A field or a
    sentence that carries the mark AND the datum ("Confidential: USD 4 million") is one."""
    found = []
    for key, where in FIELDS:
        text = ' '.join(str(matter.get(key) or '').split())
        if not MARKED_FIELD.search(text):
            continue
        rest = MARKED_FIELD.sub(' ', text)
        if re.search(r'\d', rest) or len(re.findall(r'[^\W\d_]{3,}', rest)) >= 3:
            found.append((where, text))
    from core import record_inventory
    for sentence in record_inventory.units({'rawNotes': matter.get('rawNotes') or matter.get('summary') or ''}):
        if MARKED_SENTENCE.search(sentence):
            found.append(('la narrativa', sentence))
    return found


def confidential_marks(package, matter):
    """The marked data of a matter the firm places in the publishable section: a discrepancy
    of the firm's own form. Empty for a confidential matter, where the mark changes nothing."""
    from core.fact_sheet import publication
    if publication(matter) != 'publishable' or matter.get('public_use_restricted'):
        return []
    return marked_data(matter)


def _contested(label, conflict):
    a, b = _clean(conflict.get('quote_a') or conflict.get('version_a')), _clean(conflict.get('quote_b') or conflict.get('version_b'))
    text = label + ': el expediente da dos versiones incompatibles sobre ' + _subject(conflict) + ': «' + a + '» y «' + b + '». '
    if STATUS.search(str(conflict.get('subject') or '')) or STATUS.search(a + ' ' + b):
        return text + ('Indique cuál es la vigente. Si el asunto o alguno de sus procedimientos concluyó: qué decisión o acto lo cerró, '
                       'su fecha, qué resolvió y con qué fundamentos, la cuantía o el alivio obtenido para el cliente, y si la otra '
                       'versión describe un procedimiento distinto que sigue en curso. Un resultado favorable documentado es una de '
                       'las credenciales más fuertes que este asunto puede aportar; hasta su respuesta, la narrativa no lo afirma y el '
                       'campo del formulario se conserva como la firma lo escribió.')
    return text + ('Indique cuál es la correcta o, si ambas lo son, cómo se relacionan (por ejemplo, etapas, procedimientos o '
                   'personas distintas), con el dato o documento que lo acredite.')


ROLE_FIELDS = {'leadPartner': 'el campo de socio líder', 'lead_partner': 'el campo de socio líder',
               'teamMembers': 'el campo de equipo', 'team_members': 'el campo de equipo'}


def role_conflicts(matter):
    """Two versions of who leads or works on a mandate, as the extraction recorded them:
    [(where, [literal alternatives])].

    The reading of the source keeps, per field, the alternatives it could not reconcile
    (extraction_issues). For the lead and team fields the case register resolves them by
    recognising everyone named, which is the owner's answer to that case ("recognise the three
    provisionally and ask for clarification in the Audit"). The clarification was left to a
    question of the selection that the Audit writer restated without its two versions; on a
    real case the Audit said that a leadership "needed the validation already raised" and no
    part of the document asked it with what each version said."""
    found = []
    for issue in matter.get('extraction_issues') or []:
        if not isinstance(issue, dict) or issue.get('kind') != 'conflicting' or issue.get('field') not in ROLE_FIELDS:
            continue
        versions = list(dict.fromkeys(' '.join(str(a or '').split()) for a in issue.get('alternatives') or [] if str(a or '').strip()))
        if len(versions) >= 2 and not any(where == ROLE_FIELDS[issue['field']] for where, _ in found):
            found.append((ROLE_FIELDS[issue['field']], versions))
    return found


def contradictory(matter):
    """The record of this mandate gives incompatible information that the firm must clarify."""
    return bool((matter or {}).get('contested_facts') or role_conflicts(matter or {}))


def _roles(label, where, versions):
    return (label + ': el expediente da ' + ('dos' if len(versions) == 2 else str(len(versions))) + ' versiones de quién lidera o integra el equipo del asunto (' + where + '): '
            + ' y '.join('«' + _clean(v) + '»' for v in versions) + '. Indique, para cada abogado nombrado, su nivel de responsabilidad en este '
            'asunto (liderazgo autónomo, coliderazgo, responsabilidad técnica sobre una parte definida, o integrante del equipo) y la parte '
            'del trabajo que dirigió o ejecutó, con el documento o la comunicación que lo acredite. Hasta su respuesta se reconoce como '
            'líderes a todos los nombrados.')


def build(package, strategy=None):
    """The validations of the selected and reserve matters, in the order of the portfolio.

    [{'kind', 'matter_id', 'client', 'message'}]: `message` is the complete question, in Spanish,
    written by the application."""
    package = package or {}
    order = {d.get('matter_id'): (i, d.get('disposition')) for i, d in enumerate((strategy or {}).get('matters', []))}
    matters = [m for m in package.get('matters', []) if not order or order.get(m.get('id'), (0, 'excluded'))[1] in ('core', 'reserve')]
    matters.sort(key=lambda m: (order.get(m.get('id'), (0, ''))[1] != 'core', order.get(m.get('id'), (0, ''))[0]))
    items = []

    def add(kind, matter, message):
        items.append({'kind': kind, 'matter_id': matter.get('id'), 'client': _label(matter), 'message': message})
    for matter in matters:
        label = _label(matter)
        for conflict in matter.get('contested_facts') or []:
            add('contested_fact', matter, _contested(label, conflict))
        for where, versions in role_conflicts(matter):
            add('role_conflict', matter, _roles(label, where, versions))
        for point in matter.get('points_to_clarify') or []:
            add('point_to_clarify', matter, label + ': el expediente contiene dos pasajes que no relaciona entre sí: «'
                + _clean(point.get('quote_a')) + '» y «' + _clean(point.get('quote_b')) + '». Confirme cómo se relacionan (para un '
                'procedimiento: su naturaleza y base jurídica, la institución que lo administra y su sede). Ninguno se retira '
                'del Submission mientras tanto.')
        if matter.get('cross_border_doubt'):
            add('form_answer', matter, label + ': el formulario responde que el asunto no es transfronterizo, pero el expediente '
                'dice: «' + _clean(matter['cross_border_doubt']) + '». Confirme si debe marcarse como transfronterizo y qué '
                'jurisdicciones intervienen.')
        for where, text in confidential_marks(package, matter):
            add('confidential_mark', matter, label + ': ' + where + ' lleva una marca de confidencialidad junto al dato («'
                + _clean(text) + '») y el asunto está en la sección publicable. Confirme si ese dato puede publicarse; si no, '
                'indique cómo debe figurar (por ejemplo, solo «Confidential») o si el asunto pasa a la sección confidencial. '
                'Hasta su respuesta el campo se conserva como la firma lo escribió y la narrativa no menciona el dato.')
    return items


def actions(items):
    """The validations as questions of the Audit (same shape as the model's next_actions)."""
    return [{'message': PREFIX + item['message'], 'kind': 'matters'} for item in items]


def count(actions):
    """How many of these questions are validations the application itself asks."""
    return sum(1 for action in actions or [] if isinstance(action, dict) and str(action.get('message') or '').startswith(PREFIX))


def keep(previous, current):
    """The questions after a correction of the Audit: the validations the application asked
    stay, word for word and first. They are the application's text, derived from facts of the
    case, and a rewrite of the Audit's questions neither drops nor rewords nor adds one."""
    owned = [action for action in previous or [] if isinstance(action, dict) and str(action.get('message') or '').startswith(PREFIX)]
    rest = [action for action in current or [] if not (isinstance(action, dict) and str(action.get('message') or '').startswith(PREFIX))]
    return owned + rest


def heading(items):
    """The delivery is provisional while a validation is pending. items: the validations, or their number."""
    count = items if isinstance(items, int) else len(items or [])
    if not count:
        return ''
    return ('Entrega provisional: ' + (f'quedan {count} validaciones' if count != 1 else 'queda 1 validación')
            + ' de la firma antes de la versión definitiva (' + ('las ' + str(count) + ' primeras preguntas' if count != 1 else 'la primera pregunta')
            + '). No bloquean esta entrega; cada una dice qué confirmar y qué evidencia recuperaría.')


def summary(items):
    kinds = {}
    for item in items:
        kinds[item['kind']] = kinds.get(item['kind'], 0) + 1
    return {'version': VERSION, 'pending': len(items), 'by_kind': kinds, 'matters': sorted({i['client'] for i in items})}
