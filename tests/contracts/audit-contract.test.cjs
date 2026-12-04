require('../../docs/reviews/review-loader.cjs');
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {AUDIT_SECTIONS,normalizeLetterSections}=require('../../src/lib/audit/letter-sections.ts');

// v1.0.136: the Audit is a consulting product with eight sections (the editorial owner's
// blocks 9 to 15). The engine and the Word file read ONE list; until v1.0.135 the five
// section keys were written out in ten places.
const engine=fs.readFileSync(path.join(__dirname,'../../ai-engine/core/audit_contract.py'),'utf8');
const pairs=[...engine.slice(engine.indexOf('SECTIONS = ('),engine.indexOf('FIELDS = ')).matchAll(/\('([a-z_]+)', '([^']+)'\)/g)].map(m=>[m[1],m[2]]);
const required=[...engine.match(/REQUIRED = \(([^)]+)\)/)[1].matchAll(/'([a-z_]+)'/g)].map(m=>m[1]);

test('the application and the engine define the same sections in the same order',()=>{
  assert.equal(pairs.length,8);
  assert.deepEqual(AUDIT_SECTIONS.map(s=>[s.key,s.heading]),pairs);
  assert.deepEqual(AUDIT_SECTIONS.filter(s=>s.required).map(s=>s.key).sort(),[...required].sort());
});

const text=async letter=>{
  const {Packer}=require('docx'),JSZip=require('jszip');
  const {buildExecutiveAuditDoc}=require('../../src/app/api/generate-docx/audit-builder.ts');
  const bytes=await Packer.toBuffer(buildExecutiveAuditDoc('Delta Legal','Tax',{}, {},letter,{chambersData:{editorial_review:{letter}}}));
  const xml=await(await JSZip.loadAsync(bytes)).file('word/document.xml').async('string');
  return [...xml.matchAll(/<w:t[^>]*>([^<]*)<\/w:t>/g)].map(m=>m[1]).join('\n');
};
const old={executive_assessment:'Veredicto.',portfolio:'1. Omega Retail: asunto.',leadership:'Ana Ruiz Soto.',evidence_gaps:'Reserva.',next_steps:'1. Pregunta.'};

test('the Word prints the eight sections of a consulting Audit, numbered in order',async()=>{
  const letter={...old,competitive_position:'Tabla de referencia: Guide 2027.\n— Beta (Band 2): contraste.',
    gap_analysis:'1. Brecha. Base: hecho acreditado.',roadmap:'**Antes de presentar**\n1. Acción. Responsable: la firma. Cierra la brecha 1. Por qué importa: razón.'};
  const out=await text(letter);
  const order=['1. Executive Verdict','2. Competitive Position','3. Recommended Portfolio','4. Individual Ranking Strategy','5. Gap Analysis','6. Key Exclusions / Reserves','7. Strategic Roadmap','8. Questions for the Firm'];
  let at=-1;
  for(const heading of order){const next=out.indexOf(heading);assert.ok(next>at,heading);at=next;}
  assert.ok(out.includes('Cierra la brecha 1.'));
  assert.ok(out.includes('Antes de presentar') && !out.includes('**Antes de presentar**'));
  assert.equal(normalizeLetterSections(letter),letter);
});

test('an Audit written before the contract keeps its five sections and gains no empty ones',async()=>{
  const out=await text(old);
  for(const heading of ['1. Executive Verdict','2. Recommended Portfolio','3. Individual Ranking Strategy','4. Key Exclusions / Reserves','5. Questions for the Firm']) assert.ok(out.includes(heading),heading);
  for(const absent of ['Competitive Position','Gap Analysis','Strategic Roadmap','No assessment available.']) assert.ok(!out.includes(absent),absent);
});
