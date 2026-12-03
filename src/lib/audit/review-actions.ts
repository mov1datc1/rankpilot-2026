export type ReviewDestination = 'period' | 'lawyers' | 'wizard' | 'ranking' | 'review' | 'retry-selection' | 'retry-review';
export type FocusedReviewScope = { lawyerNames: string[]; matterIds: string[]; message: string };

const reviewName = (value: unknown) => String(value || '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const mentions = (text: unknown, name: unknown) => {
  const normalized=reviewName(name);
  return normalized.length >= 4 && ` ${reviewName(text)} `.includes(` ${normalized} `);
};

/** Navigation only: match supplied identities; never infer or change a role. */
export function focusedReviewScope(message: string, lawyers: any[], matters: any[], defect?:any): FocusedReviewScope {
  const lawyerNames=lawyers.map(l=>l.name || l.fullName || '').filter(name=>mentions(message,name));
  const matterIds=matters.filter(m=>m.id===(defect?.matter_id || defect?.entity_id) || mentions(message,m.client) || mentions(message,m.name || m.title) || lawyerNames.some(name=>mentions(m.leadPartner || m.lead_partner,name) || mentions(m.teamMembers || m.team_members,name))).map(m=>m.id);
  return {lawyerNames,matterIds,message};
}
export function describeReviewIssue(message: string) {
  if (message === 'Falta una revisión final válida.') return {title:'Revisión automática sin completar',owner:'RankPilot',action:'Los documentos guardados se conservan. Consulta el estado del intento para continuar o solicitar su revisión; este aviso no pide corregir datos ni volver a cargar las fuentes.',destination:'retry-review' as ReviewDestination};
  if (message === 'Las correcciones están guardadas como borrador. Falta revisar independientemente esta pareja Word actual.') return {title:'Revisar los documentos corregidos',owner:'RankPilot',action:'La pareja Word corregida requiere revisión editorial. Las fuentes y las correcciones ya están guardadas; este pendiente no pide cambiar datos del cliente.',destination:'retry-review' as ReviewDestination};
  if (message === 'Source evidence changed; validation required.') return {title:'Revisión editorial pendiente',owner:'RankPilot',action:'Guarda la validación de los datos extraídos y prepara los documentos. Este aviso no pide modificar la fuente.',destination:'retry-review' as ReviewDestination};
  if (/^Los documentos guardados corresponden a una revisión anterior\./.test(message)) return {title:'Comprobar los documentos con la revisión actual',owner:'RankPilot',action:'Pulsa «Preparar documentos». Tus respuestas guardadas se conservan; no tienes que confirmarlas otra vez.',destination:'retry-review' as ReviewDestination};
  if (/^(Genera y revisa|Reintenta la revisión editorial|La revisión editorial|El documento no superó|Draft edited;|Borrador editado;|Contenido editado;)/.test(message)) return {title:'Revisar la entrega guardada',owner:'RankPilot',action:'Comprueba la versión guardada y sus documentos sin volver a capturar las respuestas.',destination:'retry-review' as ReviewDestination};
  if (/comprobación de la selección|Revisar la interpretación de|revisión de la selección|Strategy does not reconcile|conciliar la selección|vincular una cita de la selección|Core exceeds configured|No source-backed matter|Hero must belong/i.test(message)) return {title:'RankPilot debe rehacer la selección de asuntos',owner:'RankPilot',action:'La selección generada no pasó la comprobación de fuentes. Reintenta esta etapa: se conservan tus documentos, datos y redacciones. No necesitas corregir las fuentes por este error.',destination:'retry-selection' as ReviewDestination};
  if (/renderizador|registro canónico|basándose aparentemente|identidades obtenidas/i.test(message)) return {title:'Corregir los perfiles añadidos al Word',owner:'RankPilot',action:'El Word debe usar solo los abogados registrados y no inferir cargos desde los asuntos.',destination:'review' as ReviewDestination};
  if (/research_period|per[ií]odo (?:de investigaci[oó]n|aplicable)|elegibilidad temporal|fechas de/i.test(message)) return {title:'Confirmar el periodo y las fechas de los asuntos',owner:'Tu confirmación',action:'Indica las fechas de investigación y comprueba la actividad de cada asunto seleccionado dentro de ese intervalo.',destination:'period' as ReviewDestination};
  if (/Associate to Watch|categoría propuesta/i.test(message)) return {title:'Revisar la candidatura individual',owner:'Tu confirmación',action:'Confirma el cargo y corrige o retira la categoría propuesta. No se exportan candidaturas de asociado para un socio declarado.',destination:'lawyers' as ReviewDestination};
  if (/rankings individuales no verificados|Current ranking|Ranked.*N/i.test(message)) return {title:'Retirar afirmaciones de ranking sin verificar',owner:'RankPilot',action:'El Word deja el ranking sin afirmar cuando no existe verificación individual. Una consulta fallida no significa «Unranked».',destination:'review' as ReviewDestination};
  if (/\brol\b|cargo|seniority|lead partner/i.test(message)) return {title:'Resolver el cargo y la responsabilidad del abogado',owner:'Tu confirmación',action:'Confirma el cargo con fuente y fecha; revisa también quién debe figurar como socio responsable en los asuntos afectados.',destination:'lawyers' as ReviewDestination};
  if (/importe|moneda|monetario|valor|monto/i.test(message)) return {title:'Aclarar el importe y qué representa',owner:'Tu confirmación',action:'Indica importe, moneda y concepto con su fuente. Distingue valor del asunto, exposición y resultado.',destination:'wizard' as ReviewDestination};
  if (/ranking|posición declarada/i.test(message)) return {title:'Revisar la declaración de ranking',owner:'Revisión de fuente',action:'Comprueba persona o firma, práctica, país y edición. Conserva sin afirmar lo que la fuente no acredita.',destination:'ranking' as ReviewDestination};
  return {title:message.length>140 ? `${message.slice(0,137)}…` : message,owner:'Revisión pendiente',action:'Consulta el hallazgo completo y corrige los datos o el texto afectados antes de revisar la entrega.',destination:'wizard' as ReviewDestination};
}

/** Keep individual judge findings rather than the concatenated legacy error. */
export function reviewIsStale(data:any) {
  return !!data?.final_artifact_review && (data.final_review_stale === true ||
    (data.release_verdict?.errors || []).some((message:string)=>/^(Draft edited; validation required\.|(?:Borrador|Contenido) editado; requiere nueva revisión\.)$/.test(message)));
}

export function isStoppedSelection(job:any):boolean {
  return job?.sourceMatches!==false && job?.stage==='selection' && !['queued','running','completed'].includes(job.status)
    && ['SELECTION_REJECTED','AI_REVIEW_UNAVAILABLE','SELECTION_DIAGNOSTIC_INVALID'].includes(job.issue?.code);
}

export function reviewIssues(data:any, errors:string[], job?:any) {
  if(job?.canReplaySelectionRepair===true && job?.sourceMatches!==false) {
    return [{title:'Revisar la corrección guardada',owner:'RankPilot',destination:'retry-review' as ReviewDestination,
      message:'Hay una corrección ya redactada que puede comprobarse de nuevo con sus fuentes. No necesitas volver a subir el original ni repetir la reparación.',
      action:'Pulsa «Continuar preparación». Se reutilizará la corrección guardada y después se revisará la selección, conservando el consumo acumulado.'}];
  }

  if(job?.canRecheckDevelopment===true && job?.sourceMatches!==false) {
    return [{title:'Recomprobar la redacción guardada',owner:'RankPilot',destination:'retry-review' as ReviewDestination,
      message:'Hay una corrección disponible para comprobar de nuevo la redacción guardada. Esta comprobación no vuelve a redactarlo ni reinicia el consumo.',
      action:'Pulsa «Continuar preparación». Si la redacción supera la comprobación, continuará la preparación del Audit y la revisión de ambos documentos.'}];
  }

  if((job?.canResumeSelectionDiagnostic===true || job?.canResumeSelectionProgress===true) && job?.sourceMatches!==false) {
    return [{title:'Continuar la reparación de la selección',owner:'RankPilot',destination:'retry-review' as ReviewDestination,
      message:'Hay una corrección disponible para revisar los hallazgos guardados y reparar las decisiones afectadas. No necesitas cambiar ni volver a subir el original.',
      action:'Pulsa «Continuar preparación». Se conserva este intento, su avance y el consumo acumulado; después se comprobará de nuevo la selección.'}];
  }

  if(job?.canResumeConstructionPlan===true && job?.sourceMatches!==false) {
    return [{title:'Completar las comparaciones pendientes',owner:'RankPilot',destination:'retry-review' as ReviewDestination,
      message:'El análisis guardado conserva la selección y las comparaciones ya realizadas. RankPilot puede completar las que faltan y seguir preparando los documentos.',
      action:'Pulsa «Continuar preparación». No necesitas corregir tus datos ni volver a cargar el original; se conserva el consumo registrado.'}];
  }

  if(job?.canResumeResidual===true && job?.sourceMatches!==false) {
    return [{title:job.canRecheckFieldContext?'Comprobar el contexto de la redacción':'Continuar la corrección guardada',owner:'RankPilot',destination:'retry-review' as ReviewDestination,
      message:job.canRecheckFieldContext?'La revisión anterior no recibió todo el contexto de los asuntos seleccionados. Se puede contrastar la redacción guardada con esas fuentes.':'Hay campos pendientes que pueden corregirse conservando el avance guardado.',
      action:'Pulsa «Continuar preparación». Se conservan las fuentes, el avance y el consumo; después se revisarán los documentos antes de habilitar la entrega.'}];
  }

  // A rejected development has not produced the document pair. An old draft
  // invalidation marker must not describe this terminal attempt as ready.
  if(job?.sourceMatches!==false && job?.stage==='development' && job?.status==='failed'
    && job?.issue?.owner==='rankpilot' && job?.issue?.code==='DEVELOPMENT_REJECTED') {
    return [{title:'Preparación de archivos pendiente',owner:'RankPilot',
      destination:'retry-review' as ReviewDestination,
      message:'La reparación automática no pudo validar la redacción. Este intento no llegó a preparar el par final de Submission y Audit. El original y los datos extraídos se conservan.',
      action:'Copia la referencia de este intento y compártela con quien administra RankPilot. Esperar no lo reanudará; no necesitas volver a cargar el original ni corregir sus datos para resolver este fallo.'}];
  }
  // A current failed selection has never reached the Word reviewer. Do not
  // replace its concrete checks with an unrelated "draft ready" release marker.
  if(isStoppedSelection(job)) {
    const checks=data?.review_checkpoint?.state?.selection_review?.checks || {};
    const matters=new Map((data?.matters || []).map((matter:any)=>[matter.id,matter]));
    const findings=Object.entries(checks).filter(([,check]:any)=>check?.status==='repair_required').map(([id,check]:any)=>({
      title:`${check.evidence_bound===false ? 'Diagnóstico por comprobar' : 'Selección pendiente'}: ${(matters.get(id) as any)?.client || 'asunto del expediente'}`,
      owner:'Optimización editorial',destination:'retry-selection' as ReviewDestination,
      action:'Esta revisión terminó sin aprobar la selección. No hay una respuesta del cliente pendiente ni una continuación automática.',
      message:`${check.evidence_bound===false ? 'RankPilot no pudo vincular este diagnóstico con su evidencia. ' : ''}El revisor observó: ${check.explanation}${check.decision_quote ? `\nTexto cuestionado: ${check.decision_quote}` : ''}${check.source_quote ? `\nCita aportada: ${check.source_quote}` : ''}${check.rule_quote ? `\nRegla de RankPilot citada: ${check.rule_quote}` : ''}`,
    }));
    return findings.length ? findings : [{title:'Selección sin aprobar',owner:'Optimización editorial',destination:'retry-selection' as ReviewDestination,
      action:'Esta revisión terminó sin aprobar la selección. No hay una continuación automática.',message:'Todavía no se crearon los archivos Submission y Audit. El original y los datos extraídos se conservan.'}];
  }
  const allDefects = data?.final_artifact_review?.judge?.defects || [];
  const defects = allDefects.filter((d:any)=>
    !(d.code==='EDITORIAL_OMISSION' && String(d.message || '').startsWith('La aceptación editorial no está completa:') && !d.source_quote && !d.artifact_quote));
  const stale = reviewIsStale(data);
  const messages = defects.filter((d:any)=>d.severity==='critical' && (!stale || (d.owner!=='rankpilot' && !issueHasSavedResponse(data,d)))).map((d:any)=>String(d.message));
  for (const error of errors) {
    if (String(error).startsWith('La aceptación editorial no está completa:')) continue;
    if (stale && (/^(Draft edited;|Borrador editado;|Genera y revisa|Reintenta la revisión editorial)/.test(error) || defects.some((d:any)=>d.message===error))) continue;
    if (messages.length && (/^El documento no superó la validación final:/.test(error) || error === 'Genera y revisa el archivo final antes de descargar.')) continue;
    messages.push(error);
  }
  const issues=[...new Set<string>(messages)].map(message=>{
    const defect=defects.find((d:any)=>d.message===message);
    const presentation=describeReviewIssue(message);
    const localizedMessage = /^(Draft edited; validation required\.|(?:Borrador|Contenido) editado; requiere nueva revisión\.)$/.test(message)
      ? 'Tus cambios están guardados. Pulsa «Preparar documentos» para incorporarlos al Submission y al Audit.'
      : message;
    if(defect?.owner==='rankpilot' && defect?.action==='research') return {message:localizedMessage,...presentation,owner:'Investigación de Rankings Decoded',action:'Esta comprobación corresponde a Rankings Decoded, no a la firma. Tus documentos están disponibles; no necesitas modificar tus datos.',destination:'review' as ReviewDestination};
    if(defect?.owner==='rankpilot') return {message:localizedMessage,...presentation,owner:'Optimización editorial',action:'La optimización automática tiene ajustes pendientes. Pulsa «Preparar documentos» para reanudar el proceso editorial.',destination:'retry-review' as ReviewDestination};
    if (defect?.owner==='user' && presentation.destination==='review') return {message:localizedMessage,...presentation,owner:'Tu confirmación',destination:'wizard' as ReviewDestination};
    return {message:localizedMessage,...presentation};
  });
  if (stale) issues.unshift({message:'Tus respuestas están guardadas. Los hallazgos anteriores aún no se han comprobado contra estos cambios.',title:'Cambios guardados · revisión pendiente',owner:'RankPilot',action:'Pulsa «Preparar documentos» para revisar la versión guardada. No necesitas capturar otra vez las respuestas que ya confirmaste.',destination:'retry-review' as ReviewDestination});
  const selection=issues.filter(issue=>issue.destination==='retry-selection');
  const baseIssues = selection.length ? [{...selection[0],message:selection.map(issue=>issue.message).join('\n')},...issues.filter(issue=>issue.destination!=='retry-selection' && issue.message!=='Genera y revisa el archivo final antes de descargar.')] : issues;

  // Deduplicate issues by title to avoid presenting duplicate pending cards to the user
  const seenTitles = new Set<string>();
  const deduplicated: typeof baseIssues = [];
  for (const item of baseIssues) {
    const key = `${item.title}-${item.destination}`;
    if (seenTitles.has(key)) continue;
    seenTitles.add(key);
    deduplicated.push(item);
  }
  return deduplicated;
}

/** An answer is saved, not editorially approved. Bind it to the relevant current fields. */
function responseSignature(data:any, defect:any) {
  const scope=focusedReviewScope(defect.message,data.lawyers || [],data.matters || [],defect);
  const destination=describeReviewIssue(defect.message).destination;
  const payload=destination==='period' ? data.research_period : destination==='lawyers'
    ? {lawyers:(data.lawyers || []).filter((l:any)=>!scope.lawyerNames.length || scope.lawyerNames.includes(l.name || l.fullName)),matters:(data.matters || []).filter((m:any)=>scope.matterIds.includes(m.id))}
    : {matters:(data.matters || []).filter((m:any)=>!scope.matterIds.length || scope.matterIds.includes(m.id))};
  const stable=(value:any):any=>Array.isArray(value)?value.map(stable):value && typeof value==='object'?Object.fromEntries(Object.keys(value).sort().map(k=>[k,stable(value[k])])):value;
  return JSON.stringify(stable(payload));
}
export function issueHasSavedResponse(data:any, defect:any) {
  const saved=(data.review_responses || []).find((r:any)=>r.message===defect.message);
  if(saved) return saved.signature===responseSignature(data,defect);
  // Compatibility: role confirmations saved before per-issue answers existed.
  if(!reviewIsStale(data) || describeReviewIssue(defect.message).destination!=='lawyers') return false;
  const scope=focusedReviewScope(defect.message,data.lawyers || [],data.matters || [],defect);
  const people=(data.lawyers || []).filter((l:any)=>scope.lawyerNames.includes(l.name || l.fullName));
  return people.length>0 && people.every((l:any)=>l.roleResolution?.confirmed===true && l.roleResolution.reason?.trim() && l.roleResolution.role===l.role && l.isPartner===(l.role==='Partner'));
}
export function recordReviewResponse(before:any, after:any, message:string|undefined, userId:string) {
  const existing=before.review_responses || [];
  const defect=(before.final_artifact_review?.judge?.defects || []).find((d:any)=>d.message===message && d.severity==='critical' && d.owner!=='rankpilot');
  if(!defect || responseSignature(before,defect)===responseSignature(after,defect)) return existing;
  return [...existing.filter((r:any)=>r.message!==message),{message,signature:responseSignature(after,defect),savedAt:new Date().toISOString(),savedBy:userId,revision:after.draft_revision}];
}
