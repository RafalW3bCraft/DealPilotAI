// Offline deployment planning. Actual compiler/library; no provider, keys or RPC.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const path = require('node:path');
const { createRequire } = require('node:module');
const tools = createRequire(path.resolve('integrations/reactive/package.json'));
const { ethers } = tools('ethers');
const library = process.env.REACTIVE_LIB;
if (!library) throw Error('Set REACTIVE_LIB to the pinned Omni library');
const load = () => require('../../integrations/reactive/deployment.cjs');
let verified;
function artifact() {
  if (!verified) {
    const record = require('../../scripts/build_reactive.cjs').compileArtifact({library});
    verified = load().verifyArtifact(record, {library});
  }
  return verified;
}
const actor = '0x1111111111111111111111111111111111111111';
const steps = ['deploy-origin','deploy-reactive','deploy-callback','set-destination','fund-reactive','fund-callback'];
function options() {
  return {artifact: artifact(), actor, nonces: {'84532':'7','5318007':'2','1301':'4'},
    gas: Object.fromEntries(steps.map(step => [step,{gasLimit:'3000000',maxFeePerGas:'1000000000',maxPriorityFeePerGas:'100000000'}])),
    funding: {reactiveWei:'10000000000000000',callbackWei:'10000000000000000',
      maxCostWei:{'84532':'100000000000000000','5318007':'100000000000000000','1301':'100000000000000000'}}};
}

test('compiler emits immutable AST identities and planner accepts only reproduced artifacts', () => {
  const record = require('../../scripts/build_reactive.cjs').compileArtifact({library});
  for (const contract of record.contracts) {
    const refs=contract.runtime_template.immutable_references;
    assert.deepEqual(Object.keys(contract.runtime_template.immutable_identifiers).sort(), Object.keys(refs).sort());
    for (const desc of Object.values(contract.runtime_template.immutable_identifiers)) {
      assert.ok(desc.source && desc.contract && desc.name && desc.type);
    }
  }
  assert.equal(load().verifyArtifact(record,{library}).artifact_kind,'offline-compiler-output');
  const changed=structuredClone(record); changed.contracts[0].creation_bytecode='0x00';
  assert.throws(()=>load().verifyArtifact(changed,{library}));
});

test('six deterministic intents preserve deployment ordering, direct EOA owner and exact funding targets', () => {
  const plan=load().buildPlan(options());
  assert.deepEqual(plan,load().buildPlan(options()));
  assert.deepEqual(plan.intents.map(x=>x.step),steps);
  const origin=ethers.getCreateAddress({from:actor,nonce:7});
  const reactive=ethers.getCreateAddress({from:actor,nonce:2});
  const callback=ethers.getCreateAddress({from:actor,nonce:4});
  assert.deepEqual(plan.addresses,{origin,reactive,callback});
  assert.deepEqual(plan.intents.map(x=>x.chainId),['84532','5318007','1301','5318007','5318007','1301']);
  assert.deepEqual(plan.intents.map(x=>x.nonce),['7','2','4','3','4','5']);
  for (const tx of plan.intents) assert.equal(tx.from,actor);
  for (const tx of plan.intents.slice(0,3)) { assert.equal(tx.to,null); assert.equal(tx.value,'0'); }
  const setter=new ethers.Interface(['function setDestination(uint256,address)']);
  assert.equal(plan.intents[3].to,reactive);
  assert.equal(plan.intents[3].data,setter.encodeFunctionData('setDestination',[1301,callback]));
  const deposit=new ethers.Interface(['function depositTo(address) payable']);
  assert.equal(plan.intents[4].to,'0x8888888888888888888888888888888888888888');
  assert.equal(plan.intents[4].data,deposit.encodeFunctionData('depositTo',[reactive]));
  assert.equal(plan.intents[5].to,ethers.getAddress('0x775c9B990ADe401060B78D0e98684eEf8d2466C1'));
  assert.equal(plan.intents[5].data,deposit.encodeFunctionData('depositTo',[callback]));
  assert.equal(plan.intents[4].value,options().funding.reactiveWei);
  assert.equal(plan.intents[5].value,options().funding.callbackWei);
  assert.equal(plan.broadcast,false); assert.equal(plan.chain_verified,false);
});

test('predicted runtimes patch every immutable including publisher/owner/provider/constructor origin', () => {
  const plan=load().buildPlan(options());
  for (const runtime of Object.values(plan.runtimes)) {
    assert.equal(runtime.runtime_hash,ethers.keccak256(runtime.bytecode));
    assert.equal(runtime.predicted,true); assert.equal(runtime.deployed_verified,false);
  }
  const contracts=artifact().contracts;
  for (const [role,name] of [['origin','PriceGuardOrigin'],['reactive','PriceGuardReactive'],['callback','PriceGuardCallback']]) {
    assert.notEqual(plan.runtimes[role].runtime_hash,ethers.keccak256(contracts.find(c=>c.name===name).runtime_template.bytecode));
  }
  const signal=new ethers.Interface(contracts.find(c=>c.name==='PriceGuardOrigin').abi);
  assert.ok(signal.getFunction('publisher'));
});

test('unverified copied artifacts cannot bypass repository verification', () => {
  const input=options(); input.artifact=structuredClone(artifact());
  assert.throws(()=>load().buildPlan(input));
});

for (const value of ['01','1e3','-1',' 1','1.0',1,true,'1'.repeat(100)]) {
  test(`noncanonical nonce rejected: ${JSON.stringify(value)}`, () => {
    const input=options(); input.nonces['84532']=value;
    assert.throws(()=>load().buildPlan(input));
  });
}

test('unknown/missing chains or gas steps and zero reserve fail closed', () => {
  for (const mutate of [x=>{x.nonces['1']='0';},x=>{delete x.nonces['1301'];},
    x=>{x.gas.extra=x.gas['deploy-origin'];},x=>{delete x.gas['fund-reactive'];},
    x=>{x.funding.reactiveWei='0';},x=>{x.gas['deploy-origin'].gasLimit='30000001';},
    x=>{x.gas['deploy-origin'].maxPriorityFeePerGas='1000000001';},
    x=>{x.nonces['5318007']='18446744073709551614';},
    x=>{x.actor=ethers.ZeroAddress;},x=>{x.actor='not-an-address';},x=>{x.actor='0x'+'11'.repeat(32);},
    x=>{x.gas['deploy-origin'].gasLimit=3000000;}]) {
    const input=options(); mutate(input); assert.throws(()=>load().buildPlan(input));
  }
});

test('value plus worst-case gas is checked per chain, inclusive cap and no partial plan', () => {
  const input=options();
  const expected={'84532':'3000000000000000','5318007':'19000000000000000','1301':'16000000000000000'};
  input.funding.maxCostWei=expected;
  assert.deepEqual(load().buildPlan(input).maximumCostWei,expected);
  input.funding.maxCostWei={...expected,'1301':'15999999999999999'};
  assert.throws(()=>load().buildPlan(input));
});

test('runtime patcher rejects unknown immutables, overlap, nonword layout and out-of-range spans', () => {
  const good=artifact().contracts.find(c=>c.name==='PriceGuardOrigin');
  const id=Object.keys(good.runtime_template.immutable_references)[0];
  const values={'PriceGuardOrigin.sol:PriceGuardOrigin.publisher':BigInt(actor)};
  for(const mutate of [x=>{x.runtime_template.immutable_identifiers[id].name='unknown';},
    x=>{x.runtime_template.immutable_references[id].push({...x.runtime_template.immutable_references[id][0]});},
    x=>{x.runtime_template.immutable_references[id][0].length=31;},
    x=>{x.runtime_template.immutable_references[id][0].start=9999999;},
    x=>{x.runtime_template.immutable_identifiers.extra=x.runtime_template.immutable_identifiers[id];}]) {
    const changed=structuredClone(good); mutate(changed);
    assert.throws(()=>load().patchRuntime(changed,values));
  }
  assert.throws(()=>load().patchRuntime(good,{}));
  assert.throws(()=>load().patchRuntime(good,{...values,unknown:1n}));
});

test('all three patched runtimes match genuine local EVM creation, including inherited immutables', async () => {
  // One isolated EVM with consecutive nonces suffices to check constructor and
  // immutable bytes. This does not simulate cross-chain delivery or deployment.
  const chain=await require('../support/local_evm.cjs')(tools,ethers,{chainId:84532n,accountCount:1});
  try {
    const provider=new ethers.BrowserProvider(chain.provider,undefined,{cacheTimeout:-1});
    const signer=await provider.getSigner(0);
    const input=options(); input.actor=await signer.getAddress();
    input.nonces={'84532':'0','5318007':'1','1301':'2'};
    // subscribe has no return value; STOP is an explicit local system double.
    await provider.send('hardhat_setCode',['0x8888888888888888888888888888888888888888','0x00']);
    const plan=load().buildPlan(input);
    for(const [index,role] of ['origin','reactive','callback'].entries()) {
      const intent=plan.intents[index];
      const receipt=await (await signer.sendTransaction({data:intent.data,nonce:Number(intent.nonce),gasLimit:3000000n})).wait();
      assert.equal(receipt.contractAddress,plan.addresses[role]);
      const actual=await provider.getCode(receipt.contractAddress);
      assert.equal(actual,plan.runtimes[role].bytecode);
      assert.equal(ethers.keccak256(actual),plan.runtimes[role].runtime_hash);
    }
    const origin=new ethers.Contract(plan.addresses.origin,artifact().contracts.find(c=>c.name==='PriceGuardOrigin').abi,provider);
    assert.equal(await origin.publisher(),input.actor);
  } finally { await chain.close(); }
});
