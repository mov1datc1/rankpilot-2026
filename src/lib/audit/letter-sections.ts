/** The Audit's sections, in the order of the document (v1.0.136). The engine defines the
 * same list in ai-engine/core/audit_contract.py; a contract test keeps both equal.
 * `required` sections exist in every Audit; the others only in those written under the
 * consulting contract, and are printed when they have content. */
export const AUDIT_SECTIONS = [
  {key:'executive_assessment',heading:'Executive Verdict',title:'Evaluación ejecutiva',subtitle:'Conclusiones del Audit',required:true},
  {key:'competitive_position',heading:'Competitive Position',title:'Posición competitiva',subtitle:'La tabla del directorio y los competidores directos',required:false},
  {key:'portfolio',heading:'Recommended Portfolio',title:'Portafolio seleccionado',subtitle:'Qué prueba cada asunto y el estado de su evidencia',required:true},
  {key:'leadership',heading:'Individual Ranking Strategy',title:'Liderazgo y atribución',subtitle:'Evaluación de cada abogado',required:true},
  {key:'gap_analysis',heading:'Gap Analysis',title:'Brechas frente al objetivo',subtitle:'Qué separa el objetivo de lo que hoy muestra la presentación',required:false},
  {key:'evidence_gaps',heading:'Key Exclusions / Reserves',title:'Exclusiones y reservas',subtitle:'Comparación con los asuntos seleccionados',required:true},
  {key:'roadmap',heading:'Strategic Roadmap',title:'Hoja de ruta',subtitle:'Acciones por plazo, con responsable',required:false},
  {key:'next_steps',heading:'Questions for the Firm',title:'Preguntas a la firma',subtitle:'Lo que solo la firma puede responder',required:true},
] as const;
const keys = AUDIT_SECTIONS.filter(section=>section.required).map(section=>section.key);
const headings: Record<string,string> = {
  'evaluación ejecutiva':'executive_assessment', 'executive assessment':'executive_assessment',
  'cartera':'portfolio', 'cartera seleccionada':'portfolio', 'selected portfolio':'portfolio',
  'liderazgo':'leadership', 'liderazgo y atribución':'leadership', 'leadership and attribution':'leadership',
  'brechas de evidencia':'evidence_gaps', 'evidence gaps':'evidence_gaps',
  'próximos pasos':'next_steps', 'recommended next steps':'next_steps',
};

/** Recover explicitly labelled sections only when all five are unambiguous.
 * No inference, paraphrase or loss of content; partial/duplicate headings stay untouched. */
export function normalizeLetterSections(letter:any) {
  if (!letter || keys.some(key=>typeof letter[key] !== 'string')) return letter;
  const text=keys.map(key=>letter[key]).filter(Boolean).join('\n\n');
  const matches=[...text.matchAll(/^\*\*([^*\n]+)\*\*\s*$/gm)]
    .map(match=>({index:match.index!, end:match.index!+match[0].length,key:headings[match[1].trim().toLowerCase()]}))
    .filter(match=>match.key);
  if(matches.length!==5 || new Set(matches.map(match=>match.key)).size!==5 || text.slice(0,matches[0].index).trim()) return letter;
  const result={...letter};
  for(let i=0;i<matches.length;i++) {
    const content=text.slice(matches[i].end,matches[i+1]?.index ?? text.length).trim();
    if(!content) return letter;
    result[matches[i].key]=content;
  }
  return result;
}
