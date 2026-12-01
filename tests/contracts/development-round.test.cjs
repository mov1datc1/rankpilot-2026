require('../../docs/reviews/review-loader.cjs');
const {test}=require('node:test'),assert=require('node:assert/strict');
const {developmentRound}=require('../../src/lib/editorial/development-round.ts');

// v1.0.133: a real job spent its single delivery guarantee in the first pass; the repair
// round the final review ordered had none left and the job ended as failed although its
// documents were available. The guarantee is counted inside the current round.
const asked=ledger=>developmentRound(ledger).some(e=>e.status==='delivery_observations_requested');

test('the first pass is one round',()=>{
  const ledger=[{stage:'selection'},{stage:'development'},{stage:'development',status:'delivery_observations_requested'},{stage:'development'}];
  assert.equal(asked(ledger),true);
  assert.equal(developmentRound(ledger).length,4);
});

test('the repair round after the final review starts with its own guarantee',()=>{
  const ledger=[{stage:'development',status:'delivery_observations_requested'},{stage:'audit'},{stage:'artifact'},{stage:'artifact'},
    {stage:'development',issue:{code:'DEVELOPMENT_REJECTED'}},{stage:'development',issue:{code:'DEVELOPMENT_REJECTED'}}];
  assert.equal(asked(ledger),false);
  assert.equal(developmentRound(ledger).length,2);
});

test('inside one round it is still asked only once',()=>{
  const ledger=[{stage:'artifact'},{stage:'development'},{stage:'development',status:'delivery_observations_requested'},{stage:'development'}];
  assert.equal(asked(ledger),true);
});

test('an empty or missing ledger is an empty round',()=>{
  assert.deepEqual(developmentRound(null),[]);
  assert.deepEqual(developmentRound([]),[]);
});
