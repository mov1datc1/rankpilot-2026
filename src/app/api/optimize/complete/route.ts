import { wordXmlText, wordTableProfiles } from '@/lib/docx/xml-text';
import {editorialPreparationIssues} from '@/lib/audit/preparation-input';
import { unrepairedGeneratedClaims } from '@/lib/editorial/repair-progress';
import { bindGeneratedFindings, renderedSubmissionFindings } from '@/lib/editorial/artifact-findings';
import { supportedDevelopment } from '@/lib/editorial/development';
import { savedScopeIssues } from '@/lib/audit/analysis-scope';
import { normalizeLetterSections } from '@/lib/audit/letter-sections';
import { engineFetch } from '@/lib/editorial/engine';
import { randomUUID } from 'node:crypto';
import JSZip from 'jszip';
import { reviewPackage, reviewInputHash, REVIEW_POLICY_VERSION } from '@/lib/audit/review-checkpoint';
import { processingFeedback } from '@/lib/ux/processing-feedback';
import { NextRequest, NextResponse } from 'next/server';
import { Packer } from 'docx';
import prisma from '@/lib/prisma';
import { editorialUser } from '@/lib/editorial/identity';
import { getDeliveryState } from '@/lib/audit/delivery-state';
import { artifactHash, deliveryInputHash, draftInputHash, RENDERER_VERSION, ARTIFACT_REVIEW_VERSION } from '@/lib/audit/artifact-binding';
import { buildAuditDoc } from '@/app/api/generate-docx/audit-builder';
import { buildSubmissionDoc } from '@/app/api/generate-docx/submission-builder';

export const maxDuration = 300;

const reviewOutputHash = (review:any) => reviewInputHash({strategy:review.strategy,letter:review.letter,judge:review.judge,ranking_verification:review.ranking_verification,selection_validated:review.selection_validated,selection_review:review.selection_review,selection_review_validated:review.selection_review_validated,development:review.development,development_validated:review.development_validated,development_delivery_ready:review.development_delivery_ready,development_observations:review.development_observations,field_review_observations:review.field_review_observations,writer_observations:review.writer_observations,release_verdict:review.release_verdict,render_gate:review.render_gate});

/** One completion authority: source register → bounded editorial review → exact artifact. */
export async function POST(request: NextRequest) {
  const started=Date.now();
  const remaining=()=>Math.max(1,270000-(Date.now()-started));
  let receivedTrace:any=null;
  let savingArtifact=false;
  try {
    const user = await editorialUser(request);
    if (!user) return NextResponse.json({error:'Not authenticated'}, {status:401});
    const account = user.email ? await prisma.user.findUnique({where:{email:user.email}}) : null;
    const body = await request.json();
    if (!body.submissionId) return NextResponse.json({error:'Missing submissionId'}, {status:400});
    const submission = await prisma.submission.findUnique({where:{id:body.submissionId},include:{matters:true}});
    if (!submission || ![user.id,account?.id].includes(submission.userId)) return NextResponse.json({error:'Not found'}, {status:404});
    const previous = {...(submission.chambersData as any || {}), firm_name: (submission.chambersData as any)?.firm_name || (submission as any).firmName, practice_area: (submission.chambersData as any)?.practice_area || submission.practiceArea};
    const inputIssues=editorialPreparationIssues(previous,previous.matters || submission.matters || []);
    if(inputIssues.length) return NextResponse.json({code:'INPUT_REQUIRED',error:'Resuelve los datos pendientes antes de preparar los documentos.',issues:inputIssues},{status:422});
    const scopeProblems=savedScopeIssues(submission,previous);
    if(scopeProblems.length) return NextResponse.json({code:scopeProblems[0].code,error:scopeProblems.map(i=>i.message).join(' '),issues:scopeProblems},{status:422});
    const stored = Array.isArray(previous.matters) ? previous.matters : submission.matters;
    const draft = Array.isArray(body.matters) ? body.matters : stored;
    const ids = draft.map((m:any) => m.id);
    if (!draft.length || ids.some((id:any)=>!id) || new Set(ids).size !== ids.length) return NextResponse.json({error:'El expediente debe contener asuntos con IDs únicos.'}, {status:422});
    // Completion edits prose, never changes the evidence universe or source facts.
    if (draft.length !== stored.length || draft.some((m:any)=>!stored.some((s:any)=>s.id===m.id))) return NextResponse.json({error:'El registro cambió. Guarda y revisa los asuntos antes de completar.'}, {status:409});
    const draftsById = new Map(draft.map((m:any)=>[m.id,m]));
    const matters = stored.map((m:any) => {
      const proposed:any=draftsById.get(m.id);
      return {...m, optimizedText:proposed.optimizedText || proposed.optimized_text || m.optimizedText || '', optimized_text:proposed.optimizedText || proposed.optimized_text || m.optimized_text || ''};
    });
    if (draft.some((m:any)=>{
      const saved:any=stored.find((s:any)=>s.id===m.id);
      return (m.optimizedText || m.optimized_text || '') !== (saved?.optimizedText || saved?.optimized_text || '');
    })) return NextResponse.json({error:'La versión optimizada cambió. Guarda o recarga el borrador antes de revisar.'},{status:409});
    const b10 = typeof body.b10Text === 'string' ? body.b10Text : previous.enhanced_b7 || previous.original_b10 || '';
    if (previous.enhanced_b7 && b10 !== previous.enhanced_b7) return NextResponse.json({error:'La narrativa cambió. Guarda o recarga antes de completar.'},{status:409});
    const inputHash = reviewInputHash(reviewPackage(submission, previous, stored));
    const checkpoint = previous.review_checkpoint;
    const cachedReview = checkpoint?.input_hash === inputHash && checkpoint.stage === 'done' ? checkpoint.state : null;
    const sameReview = previous.completed_review_policy_version === REVIEW_POLICY_VERSION && previous.completed_renderer_version === RENDERER_VERSION && previous.completed_artifact_review_version === ARTIFACT_REVIEW_VERSION && (!cachedReview || previous.completed_review_result_hash === reviewOutputHash(cachedReview));
    if (sameReview && previous.approved_artifact?.input_hash === deliveryInputHash(submission, previous) && previous.release_verdict?.passed) {
      return NextResponse.json({success:true,status:submission.status,submission,chambersData:previous,matters:stored,b10,release:previous.release_verdict,cached:true});
    }
    if (body.checkpoint && !cachedReview) return NextResponse.json({code:'DRAFT_CONFLICT',error:'Completa las etapas de revisión del borrador actual antes de generar el Word.'},{status:409});
    if (sameReview && previous.completed_review_input_hash === inputHash && previous.final_artifact_review?.judge) {
      return NextResponse.json({success:true,status:submission.status,submission,chambersData:previous,matters:stored,b10,release:previous.release_verdict,cached:true});
    }
    if (body.checkpoint) {
      if (checkpoint.lease_until > Date.now()) return NextResponse.json({success:true,pending:true,message:'La revisión del Word ya está en curso.'},{status:202});
      const claimed = {...checkpoint,lease_until:Date.now()+330000,lease_id:randomUUID()};
      const lock = await prisma.submission.updateMany({where:{id:submission.id,updatedAt:submission.updatedAt},data:{updatedAt:new Date(),chambersData:{...previous,review_checkpoint:claimed}}});
      if (lock.count !== 1) throw new Error('DRAFT_CONFLICT');
      const latest = await prisma.submission.findUnique({where:{id:submission.id}});
      if (!latest || (latest.chambersData as any)?.review_checkpoint?.lease_id !== claimed.lease_id) throw new Error('DRAFT_CONFLICT');
      submission.updatedAt = latest.updatedAt;
      previous.review_checkpoint = claimed;
    }
    let review:any;
    if (cachedReview) {
      review = {success:true,...cachedReview};
    } else {
      return NextResponse.json({code:'EDITORIAL_PIPELINE_REQUIRED',error:'Prepara el Submission y Audit para completar la elaboración y revisión del expediente.'},{status:409});
    }
    if (!review.success || !review.release_verdict) return NextResponse.json({error:'Respuesta de revisión incompleta. El borrador se conserva.'}, {status:502});
    if(review.selection_validated && !review.selection_review_validated) return NextResponse.json({code:'EDITORIAL_PIPELINE_REQUIRED',error:'Falta contrastar la interpretación y selección con las fuentes antes de preparar los documentos.'},{status:409});
    if(review.selection_validated && (!(review.development_validated || review.development_delivery_ready) || !supportedDevelopment(review.development))) return NextResponse.json({code:'EDITORIAL_PIPELINE_REQUIRED',error:'Falta desarrollar y validar el Submission completo antes de aprobar la entrega.'},{status:409});
    const originalReviewHash = reviewOutputHash(review);
    review = {...review,letter:normalizeLetterSections(review.letter)};
    const decisions = review.strategy?.matters || [];
    const selectionValidated = review.selection_validated === true;
    const data:any = {
      ...previous,restricted_delivery_policy:'restricted-unconfirmed-v1',completed_review_policy_version:REVIEW_POLICY_VERSION,completed_renderer_version:RENDERER_VERSION,completed_artifact_review_version:ARTIFACT_REVIEW_VERSION,matters,enhanced_b7:b10,enhanced_b10:b10,completed_review_input_hash:inputHash,completed_review_result_hash:originalReviewHash,
      ...(previous.review_checkpoint ? {review_checkpoint:{...previous.review_checkpoint,lease_until:0}} : {}),
      cloned_docx_b64:null,approved_artifact:null,available_artifact:null,draft_artifact:null,final_artifact_review:null,final_review_stale:false,review_responses:[],
      draft_revision:Number(previous.draft_revision || 0)+1,
      canonical_matter_selection:selectionValidated ? {core_matter_ids:decisions.filter((d:any)=>d.disposition==='core').map((d:any)=>d.matter_id),reserve_matter_ids:decisions.filter((d:any)=>d.disposition==='reserve').map((d:any)=>d.matter_id),excluded_matter_ids:decisions.filter((d:any)=>d.disposition==='excluded').map((d:any)=>d.matter_id),hero_matter_id:review.strategy?.hero_matter_id || null} : null,
      hero_matter_id:selectionValidated ? review.strategy?.hero_matter_id || null : null,
      editorial_development:review.development || previous.editorial_development,
      editorial_review:{...review,selection_validated:selectionValidated},ranking_verification:review.ranking_verification,ranking_claim:submission.currentBand || null,
      analysis:{summary:review.letter?.executive_assessment || '',score:null,matter_evaluations:decisions},
      judgeScore:null,judgeFeedback:(review.release_verdict.errors || []).join(' '),judgeVerdict:review.judge,
      release_verdict:review.release_verdict,
    };
    if(data.review_checkpoint) data.review_checkpoint.input_hash=reviewInputHash(reviewPackage(submission,data,matters));
    data.completed_review_input_hash=reviewInputHash(reviewPackage(submission,data,matters));
    // Deterministic gates permit rendering; only the exact-artifact judge can
    // approve delivery. Never persist a provisional approval before that judge.
    const readiness=getDeliveryState(review.render_gate ? {...data,release_verdict:review.render_gate} : data,matters);
    data.release_verdict={passed:false,status:'needs_review',errors:readiness.errors};
    if (readiness.approved || (review.development_delivery_ready && (review.writer_validated || review.writer_delivery_ready))) {
      let buffer: Buffer | null = null;
      let auditBuffer: Buffer | null = null;
      try {
        const doc=buildSubmissionDoc(previous.firm_name || previous.firmName || '',submission.practiceArea,data,{...submission,chambersData:data,matters},'optimized');
        buffer=await Packer.toBuffer(doc);
        const auditDoc=buildAuditDoc(previous.firm_name || previous.firmName || '',submission.practiceArea,data.analysis,{},review.letter,{...submission,chambersData:{...data,artifact_pair_revision:inputHash},matters});
        auditBuffer=await Packer.toBuffer(auditDoc);
        const auditArchive=await JSZip.loadAsync(auditBuffer);
        // v1.0.109: section 6 is a deterministic checklist for the user, not generated
        // prose. A false positive there became critical findings no repair could fix
        // and bought an extra judge round (Ramos Real Estate). The judge reviews the
        // five written sections; the checklist stays in the delivered Word.
        const renderedAudit=wordXmlText(await auditArchive.file('word/document.xml')!.async('string')).split('6. Verificaciones antes de presentar')[0].trimEnd();
        const archive=await JSZip.loadAsync(buffer);
        const parts=Object.keys(archive.files).filter(name=>/^word\/(document|header\d+|footer\d+)\.xml$/.test(name));
        const rendered=(await Promise.all(parts.map(async name=>`${name}: ${wordXmlText(await archive.files[name].async('string'))}`))).join('\n');
        const renderedCandidateBios=wordTableProfiles(await archive.file('word/document.xml')!.async('string'),(data.editorial_development?.candidates || []).map((c:any)=>c.name));
        const priorFindings=previous.completed_review_input_hash===inputHash && !previous.final_review_stale ? previous.final_artifact_review?.judge?.defects || [] : [];
        const unrepaired=[...renderedSubmissionFindings(rendered,data.editorial_development,matters),...unrepairedGeneratedClaims([...(review.repair_feedback || []),...priorFindings],rendered,renderedAudit)];
        let finalReview:any;
        if(unrepaired.length && !review.development_delivery_ready) {
          // Deterministic preflight of prior findings, not a new model verdict.
          // Repair first; the changed exact DOCX pair still needs the full judge.
          finalReview={success:false,verification_gate:'unapplied_editorial_correction',judge:{passed:false,defects:unrepaired},trace:[]};
        } else {
          // v1.0.137: the reviewer receives the development this Word was rendered from (data).
          // The last writing stage rewrites B9 and C2 after the development was saved, so the
          // saved copy (previous) is older: with it the first review of every case failed in
          // seconds («expected output field absent from exact artifact») and spent a retry.
          const finalResponse=await engineFetch(`${process.env.PYTHON_API_URL || 'http://127.0.0.1:8000'}/verify-rendered-package`,{
            method:'POST',headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(remaining()),
            body:JSON.stringify({package:{...reviewPackage(submission,data,matters),field_review_receipts:review.field_review_receipts || [],judge_receipts:previous.final_artifact_review?.judge?.judge_receipts || [],ranking_verification:review.ranking_verification,rendered_artifact:rendered,rendered_audit:renderedAudit,rendered_candidate_bios:renderedCandidateBios},strategy:review.strategy,letter:review.letter,allow_repair:false,output_recovery:body.outputRecovery===true})
          });
          finalReview=await finalResponse.json();
          receivedTrace=finalReview.trace || null;
          if([401,403].includes(finalResponse.status)) {
            const released=await prisma.submission.updateMany({where:{id:submission.id,updatedAt:submission.updatedAt},data:{updatedAt:new Date(),chambersData:{...previous,review_checkpoint:{...previous.review_checkpoint,lease_until:0}}}});
            if(released.count!==1) throw new Error('DRAFT_CONFLICT');
            return NextResponse.json({success:false,code:'ENGINE_AUTH_FAILED',retryable:false,error:'No se pudo conectar con el servicio de revisión. Tus datos y redacciones se conservan. Comparte la referencia del expediente con soporte para recuperar la operación.',trace:receivedTrace},{status:503});
          }
          if(!finalResponse.ok && ['AI_OUTPUT_LIMIT','AI_REVIEW_INVALID'].includes(finalReview.code)) {
            // The provider returned a terminal response, so this lease can safely
            // be released. Timeouts with unknown outcomes retain their lease.
            // Retain the SAME candidate pair and strategy as an explicitly
            // unapproved draft. A diagnostic failure must not replace the
            // generated executive letter with the source-inventory fallback.
            const retained:any={...data,approved_artifact:null,final_artifact_review:null,
              release_verdict:{passed:false,status:'awaiting_artifact_review',errors:['Falta una revisión final válida.']}};
            retained.draft_artifact={base64:buffer.toString('base64'),sha256:artifactHash(buffer),
              audit_base64:auditBuffer.toString('base64'),audit_sha256:artifactHash(auditBuffer),
              revision_id:inputHash,directory:submission.targetDirectory};
            retained.draft_artifact.input_hash=draftInputHash(submission,retained);
            retained.available_artifact={...retained.draft_artifact,review_revision:retained.draft_revision,
              observation_status:'with_observations',reviewed:false,input_hash:deliveryInputHash(submission,retained)};
            // v1.0.104 (Ramos Castillo 19-11): the rendered pair is available
            // with observations even when the final review could not finish;
            // the status must say so, never leave the case as a Draft.
            const released=await prisma.submission.updateMany({where:{id:submission.id,updatedAt:submission.updatedAt},data:{updatedAt:new Date(),status:'DocumentsAvailable',chambersData:retained}});
            if(released.count!==1) throw new Error('DRAFT_CONFLICT');
            return NextResponse.json({success:false,code:finalReview.code,...(finalReview.retryable===false?{retryable:false}:{}),error:finalReview.code==='AI_REVIEW_INVALID'?'RankPilot está comprobando una observación interna. Tus documentos guardados se conservan.':'La revisión necesita recuperar una respuesta incompleta. Tus documentos guardados se conservan.',trace:finalReview.trace || null},{status:502});
          }
          if(!finalResponse.ok) throw new Error(processingFeedback(finalReview,finalResponse.status,'review'));
        }
        if(finalReview.judge) finalReview.judge.defects=bindGeneratedFindings(finalReview.judge.defects || [],data.editorial_development);
        data.final_artifact_review=finalReview;
        if(!readiness.approved || !finalReview.success || !finalReview.judge?.passed || finalReview.judge.defects?.some((d:any)=>d.severity==='critical')) throw new Error(finalReview.judge?.defects?.map((d:any)=>d.message).join('; ') || 'El archivo final requiere correcciones.');
        data.release_verdict={passed:true,status:'passed',errors:[]};
        data.judgeVerdict=finalReview.judge;
        // Persist only the pair whose exact text was independently reviewed.
        // Repairs run through the durable worker, re-render and return here.
        data.approved_artifact={base64:buffer.toString('base64'),sha256:artifactHash(buffer),audit_base64:auditBuffer.toString('base64'),audit_sha256:artifactHash(auditBuffer),revision_id:inputHash,input_hash:deliveryInputHash(submission,data),directory:submission.targetDirectory};
      } catch (error:any) {
        data.release_verdict={passed:false,status:'needs_review',errors:[...readiness.errors,...(data.final_artifact_review?.judge?.defects?.filter((d:any)=>d.severity==='critical').map((d:any)=>d.message) || [`No se completó la revisión automática: ${error.message}`])]};
        // Always provide the working draft so the user can inspect progress and is not blocked from reviewing their draft
        if (buffer && auditBuffer) {
          data.draft_artifact = {
            base64: buffer.toString('base64'),
            sha256: artifactHash(buffer),
            audit_base64: auditBuffer.toString('base64'),
            audit_sha256: artifactHash(auditBuffer),
            revision_id: inputHash,
            directory: submission.targetDirectory,
          };
          data.draft_artifact.input_hash=draftInputHash(submission,data);
        }
      }
    }
    const candidatePair=data.approved_artifact || data.draft_artifact;
    if(candidatePair?.base64 && candidatePair?.audit_base64) {
      data.available_artifact={...candidatePair,review_revision:data.draft_revision,
        observation_status:data.release_verdict.passed && !(data.final_artifact_review?.judge?.defects || []).length ? 'without_observations':'with_observations',
        reviewed:!!data.final_artifact_review?.judge, input_hash:deliveryInputHash(submission,data)};
      data.available_artifact.observation_status=getDeliveryState(data,matters,true).hasObservations?'with_observations':'without_observations';
    }
    // The paid review and exact DOCX bytes stay outside the transaction. Retry
    // only a known rollback, using the same in-memory result and version guard.
    savingArtifact=true;
    if(typeof (prisma as any).$queryRaw==='function') await (prisma as any).$queryRaw`SELECT 1`.catch(()=>{});
    const save=()=>prisma.$transaction(async tx=>{
      const lock=await tx.submission.updateMany({where:{id:submission.id,updatedAt:submission.updatedAt},data:{updatedAt:new Date()}});
      if(lock.count!==1) throw new Error('DRAFT_CONFLICT');
      for(const m of matters) await tx.matter.updateMany({where:{id:m.id,submissionId:submission.id},data:{optimizedText:m.optimizedText,status:'Optimized'}});
      return tx.submission.update({where:{id:submission.id},data:{status:data.available_artifact?'DocumentsAvailable':'Preparing',chambersData:data},include:{matters:true}});
    },{timeout:30000,maxWait:5000});
    let updated;
    try { updated=await save(); }
    catch(error:any) {
      const transient=error.code==='P2028' || error.code==='P2034' || /Connection terminated|Unable to start a transaction/i.test(String(error.message));
      if(!transient) throw error;
      if(typeof (prisma as any).$queryRaw==='function') await (prisma as any).$queryRaw`SELECT 1`.catch(()=>{});
      updated=await save();
    }
    return NextResponse.json({success:true,status:updated.status,submission:updated,chambersData:data,matters,b10,c2:data.enhanced_c2 || '',judgeScore:null,judgeFeedback:data.judgeFeedback,repairsCount:0,repairsLog:[],release:data.release_verdict});
  } catch(error:any) {
    console.error('[Editorial completion]',error);
    if(savingArtifact && error.message!=='DRAFT_CONFLICT') return NextResponse.json({success:false,code:'ARTIFACT_SAVE_FAILED',retryable:false,error:'No se pudo guardar la comprobación final. El borrador se conserva.',trace:receivedTrace},{status:503});
    return NextResponse.json({error:error.message==='DRAFT_CONFLICT'?'El borrador cambió durante la revisión. Recarga antes de reintentar.':'No se pudo completar la revisión; el borrador se conserva.'},{status:error.message==='DRAFT_CONFLICT'?409:500});
  }
}
