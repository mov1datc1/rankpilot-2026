require('../../docs/reviews/review-loader.cjs');
const fs=require('node:fs'),path=require('node:path'),ts=require('typescript');
require.extensions['.tsx']=(mod,filename)=>mod._compile(ts.transpileModule(fs.readFileSync(filename,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020,esModuleInterop:true,jsx:ts.JsxEmit.ReactJSX}}).outputText,filename);
const {test}=require('node:test'),assert=require('node:assert/strict');
const React=require('react'),{renderToStaticMarkup}=require('react-dom/server');
const {VALIDATION_PREFIX,pendingValidations,provisionalNotice,availabilityLabel}=require('../../src/lib/audit/pending-validations.ts');
const {getDeliveryState}=require('../../src/lib/audit/delivery-state.ts');
const {REVIEW_CONTRACT}=require('../../src/lib/audit/review-versions.ts');
const {artifactHash,deliveryInputHash}=require('../../src/lib/audit/artifact-binding.ts');
const {editorialNextAction}=require('../../src/lib/editorial/next-action.ts');
const {PreparationBanner}=require('../../src/components/PreparationBanner.tsx');

// v1.0.137: a delivery with validations of the firm pending is provisional, and Studio says
// so. Until now only the Audit did: Studio showed the documents as available, as if they
// were definitive (the editorial owner's criterion: never present as definitive a document
// that still requires material validations).
const engine=fs.readFileSync(path.join(__dirname,'../../ai-engine/core/pending_validations.py'),'utf8');

function fixture(actions){
  const submission={practiceArea:'Tax',targetDirectory:'Chambers'};
  const data={draft_revision:4,firm_name:'Delta Legal',practice_area:'Tax',original_b10:'Tax disputes',matters:[{id:'m',rawNotes:'A pending appeal.',publish_status:'confidential'}],
    completed_review_policy_version:REVIEW_CONTRACT.policy,completed_renderer_version:REVIEW_CONTRACT.renderer,completed_artifact_review_version:REVIEW_CONTRACT.artifact,
    release_verdict:{passed:true,status:'passed',errors:[]},final_artifact_review:{judge:{passed:true,defects:[]}},
    editorial_review:{letter:{next_actions:actions}}};
  const bytes=Buffer.from('exact bytes fixture'),audit=Buffer.from('exact audit fixture');
  data.available_artifact={base64:bytes.toString('base64'),audit_base64:audit.toString('base64'),sha256:artifactHash(bytes),audit_sha256:artifactHash(audit),input_hash:deliveryInputHash(submission,data),observation_status:'without_observations',review_revision:4};
  return data;
}
const QUESTION={message:'Indiquen clientes de referencia.',kind:'references'};
const validation=text=>({message:VALIDATION_PREFIX+text,kind:'matters'});

test('the application and the engine mark a validation with the same words',()=>{
  assert.equal(engine.match(/^PREFIX = '([^']+)'/m)[1],VALIDATION_PREFIX);
});

test('the validations are the questions the engine marked, in the order of the Audit',()=>{
  const letter={next_actions:[validation('Omega Retail: confirme el estado.'),QUESTION,validation('Sigma Ports: confirme quién lidera.')]};
  assert.deepEqual(pendingValidations(letter),['Omega Retail: confirme el estado.','Sigma Ports: confirme quién lidera.']);
  assert.deepEqual(pendingValidations({next_actions:[QUESTION]}),[]);
  assert.deepEqual(pendingValidations(null),[]);
  assert.deepEqual(pendingValidations({next_steps:'1. '+VALIDATION_PREFIX+'texto de un Audit sin lista estructurada'}),[]);
});

test('a delivery with validations pending is provisional and can still be downloaded',()=>{
  const clean=getDeliveryState(fixture([QUESTION]),undefined,true);
  assert.equal(clean.available,true);assert.equal(clean.provisional,0);assert.equal(clean.label,availabilityLabel(clean.hasObservations,0));
  assert.doesNotMatch(clean.label+clean.warnings.join(' '),/provisional/);
  const state=getDeliveryState(fixture([validation('Omega Retail: confirme el estado.'),validation('Sigma Ports: confirme quién lidera.'),QUESTION]),undefined,true);
  assert.equal(state.available,true);
  assert.equal(state.provisional,2);
  assert.equal(state.label,'Documentos disponibles · entrega provisional · 2 validaciones de la firma');
  assert.equal(state.hasObservations,true);
  // The reviewer's verdict is another matter: the validations add no error and block nothing.
  assert.equal(state.approved,clean.approved);assert.deepEqual(state.errors,clean.errors);
  assert.ok(state.warnings.includes(provisionalNotice(2)));
  assert.match(provisionalNotice(2),/quedan 2 validaciones de la firma antes de la versión definitiva/);
  assert.match(provisionalNotice(1),/queda 1 validación .* Es la primera pregunta/);
  assert.equal(provisionalNotice(0),'');
});

test('every place that announces the documents says the same',()=>{
  assert.equal(availabilityLabel(false,0),'Documentos disponibles · sin observaciones');
  assert.equal(availabilityLabel(true,0),'Documentos disponibles · con observaciones');
  assert.equal(availabilityLabel(true,1),'Documentos disponibles · entrega provisional · 1 validación de la firma');
  const noop=()=>{};
  const html=renderToStaticMarkup(React.createElement(PreparationBanner,{approved:true,available:true,hasObservations:true,provisional:3,busy:false,needsReview:false,onPrepare:noop,onReview:noop,onAudit:noop}));
  assert.match(html,/Documentos disponibles · entrega provisional · 3 validaciones de la firma/);
  const action=editorialNextAction({status:'completed'},{documentsAvailable:true,hasObservations:true,provisional:3});
  assert.equal(action.title,'Documentos disponibles · entrega provisional · 3 validaciones de la firma');
  assert.equal(editorialNextAction({status:'completed'},{documentsAvailable:true,hasObservations:false}).title,'Documentos disponibles · sin observaciones');
});
