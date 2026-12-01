/** The ledger entries of the current development round: everything after the last
 * final-review (artifact) step. The first pass is one round; the repair the final
 * review orders is another. v1.0.133: the delivery guarantee is counted per round. */
export function developmentRound(ledger:any[]|null|undefined):any[] {
  const entries=Array.isArray(ledger)?ledger:[];
  let start=0;
  entries.forEach((entry:any,index:number)=>{if(entry?.stage==='artifact')start=index+1;});
  return entries.slice(start);
}
