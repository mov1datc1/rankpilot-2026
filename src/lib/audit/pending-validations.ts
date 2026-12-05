/** What the firm must validate before the definitive version (v1.0.137).
 *
 * The engine derives these validations from facts of the case (two versions of one fact, a
 * datum marked confidential in a publishable matter, two versions of who leads a mandate),
 * writes each question itself and prints them first among the Audit's questions to the firm,
 * each starting with this prefix (ai-engine/core/pending_validations.py PREFIX; a contract
 * test keeps both equal). Until now only the Audit said that the delivery was provisional:
 * Studio showed the documents as available, as if they were definitive. */
export const VALIDATION_PREFIX = 'Validación pendiente. ';

/** The validations of the current Audit, in its order, without the prefix. */
export function pendingValidations(letter: any): string[] {
  const actions = Array.isArray(letter?.next_actions) ? letter.next_actions : [];
  return actions.map((action: any) => String(action?.message || ''))
    .filter((message: string) => message.startsWith(VALIDATION_PREFIX))
    .map((message: string) => message.slice(VALIDATION_PREFIX.length).trim());
}

/** One sentence for Studio; empty when nothing is pending. They never block the download. */
export function provisionalNotice(count: number): string {
  if (!count) return '';
  return `Entrega provisional: ${count === 1 ? 'queda 1 validación' : `quedan ${count} validaciones`} de la firma antes de la versión definitiva. `
    + `${count === 1 ? 'Es la primera pregunta' : `Son las ${count} primeras preguntas`} del apartado «Preguntas a la firma» del Audit; no bloquean la descarga.`;
}

/** The one status line of a pair of documents that can be downloaded. A provisional delivery
 * is said first: it is what the reader must know before presenting the documents. */
export function availabilityLabel(hasObservations: boolean, provisional = 0): string {
  const state = provisional ? `entrega provisional · ${provisional === 1 ? '1 validación' : `${provisional} validaciones`} de la firma`
    : hasObservations ? 'con observaciones' : 'sin observaciones';
  return `Documentos disponibles · ${state}`;
}
