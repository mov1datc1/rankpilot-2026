require('../../docs/reviews/review-loader.cjs');
const {test}=require('node:test'),assert=require('node:assert/strict');
const {targetedRepair}=require('../../src/lib/editorial/jobs.ts');
const {superviseArtifact}=require('../../src/lib/editorial/supervisor.ts');
const {fieldRecoveryPlan}=require('../../src/lib/editorial/field-recovery.ts');
const reg=require('../../src/lib/editorial/case-register.ts');

// v1.0.134 (norm, four dimensions). The editorial owner: "No todos los problemas se resuelven
// reescribiendo. Y no todos los problemas deben convertirse en preguntas al cliente." Until
// v1.0.133 every critical finding owned by the tool went to a paid rewrite, including what
// only research can resolve.
const dev={version:'editorial-development-v4',matters:[{matter_id:'m',text:'The firm advised on the financing.'}],candidates:[]};
const research={code:'EDITORIAL_OMISSION',severity:'critical',owner:'rankpilot',action:'research',retryable:false,scope:'letter',
  field_path:'executive_assessment',artifact_quote:'La comparación disponible es limitada.',message:'El Audit declara limitada la comparación sin haber agotado la búsqueda.'};
const rewrite={code:'UNSUPPORTED_CLAIM',severity:'critical',owner:'rankpilot',action:'retry',retryable:true,scope:'submission',matter_id:'m',
  field_path:'matters/0/text',source_quote:'Our team designed the security package.',artifact_quote:'The firm advised on the financing.',message:'Atribución indebida.'};

test('a finding that needs research is never sent to rewriting',()=>{
  assert.equal(targetedRepair({editorial_development:dev,final_artifact_review:{judge:{defects:[research]}}}),null);
  assert.deepEqual(fieldRecoveryPlan([],[research]).keys,[]);
});

test('a rewriting finding beside it is still repaired',()=>{
  assert.deepEqual(targetedRepair({editorial_development:dev,final_artifact_review:{judge:{defects:[research,rewrite]}}}).tasks,['development','audit','artifact']);
});

test('documents with only a research finding are delivered, not rewritten and not approved',()=>{
  const data={editorial_development:dev,final_artifact_review:{judge:{passed:false,defects:[research]}},release_verdict:{passed:false},
    available_artifact:{base64:'x',audit_base64:'y'}};
  const decision=superviseArtifact({ledger:[],cursor:3},data,'local');
  assert.equal(decision.action,'deliver');
  assert.notEqual(decision.action,'repair');
  assert.notEqual(decision.action,'complete');
});

test('the register is v3 and the earlier readings stay readable',()=>{
  assert.equal(reg.CASE_REGISTER_VERSION,'case-register-v4');
  assert.deepEqual(reg.READABLE_REGISTER_VERSIONS,['case-register-v1','case-register-v2','case-register-v3','case-register-v4']);
});
