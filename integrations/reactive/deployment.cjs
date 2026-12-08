// Pure unsigned planning after explicit offline artifact verification. No RPC,
// environment loading, wallet, signing, retries, broadcast or deployment occurs.
'use strict';
const crypto = require('node:crypto');
const path = require('node:path');
const {createRequire} = require('node:module');
const tools = createRequire(path.join(__dirname, 'package.json'));
const {ethers} = tools('ethers');
const verifiedArtifacts = new WeakSet();
const CHAINS = ['84532','5318007','1301'];
const STEPS = ['deploy-origin','deploy-reactive','deploy-callback','set-destination','fund-reactive','fund-callback'];
const SYSTEM = '0x8888888888888888888888888888888888888888';
const PROXY = ethers.getAddress('0x775c9B990ADe401060B78D0e98684eEf8d2466C1');
const MAX_UINT = (1n << 256n) - 1n;
const MAX_NONCE = (1n << 64n) - 2n;
const PAYER = '@reactive/src/base/AbstractPayer.sol:AbstractPayer._SERVICE_PROVIDER';
const SENDER = '@reactive/src/base/AbstractCallback.sol:AbstractCallback._CALLBACK_SENDER';
const KEYS = {
  PriceGuardOrigin: {'PriceGuardOrigin.sol:PriceGuardOrigin.publisher':'address'},
  PriceGuardReactive: {
    'PriceGuardReactive.sol:PriceGuardReactive.owner':'address',
    'PriceGuardReactive.sol:PriceGuardReactive.originChainId':'uint256',
    'PriceGuardReactive.sol:PriceGuardReactive.originContract':'address',
    'PriceGuardReactive.sol:PriceGuardReactive.topic0':'uint256', [PAYER]:'contract IPayable',
  },
  PriceGuardCallback: {[PAYER]:'contract IPayable', [SENDER]:'address'},
};
function canonical(value) {
  if (Array.isArray(value)) return value.map(canonical);
  if (value && typeof value === 'object') return Object.fromEntries(Object.keys(value).sort().map(k=>[k,canonical(value[k])]));
  return value;
}
const encode = value => JSON.stringify(canonical(value));
const digest = value => crypto.createHash('sha256').update(encode(value)).digest('hex');
function freeze(value) {
  if (value && typeof value === 'object') { Object.values(value).forEach(freeze); Object.freeze(value); }
  return value;
}
function keys(value, expected) {
  if (!value || typeof value !== 'object' || Array.isArray(value)
      || Object.keys(value).sort().join('\0') !== [...expected].sort().join('\0')) throw Error('Exact planner fields required');
}
function uint(value, {minimum=0n,maximum=MAX_UINT}={}) {
  if (typeof value !== 'string' || value.length>78 || !/^(0|[1-9][0-9]*)$/.test(value)) throw Error('Canonical decimal string required');
  const number=BigInt(value);
  if (number<minimum || number>maximum) throw Error('Integer outside planner limits');
  return number;
}
function address(value) {
  if (typeof value !== 'string' || !ethers.isAddress(value)) throw Error('Exact EVM address required');
  const normalized=ethers.getAddress(value);
  if (normalized===ethers.ZeroAddress) throw Error('Nonzero address required');
  return normalized;
}
function verifyArtifact(record, {library}) {
  // Recompilation authenticates ABIs, bytecode, AST locations, source/import hashes,
  // compiler bytes/settings and pinned library. Supplied hashes alone prove none of these.
  const reproduced = require('../../scripts/build_reactive.cjs').compileArtifact({library});
  if (encode(record)!==encode(reproduced)) throw Error('Artifact differs from current pinned compilation');
  const snapshot=freeze(JSON.parse(encode(reproduced)));
  verifiedArtifacts.add(snapshot);
  return snapshot;
}
function patchRuntime(contract, values) {
  if (!contract || !Object.hasOwn(KEYS,contract.name)) throw Error('Unknown compiled contract');
  const expected=KEYS[contract.name];
  keys(values,Object.keys(expected));
  const template=contract.runtime_template;
  if (!template || typeof template.bytecode!=='string' || !/^0x(?:[0-9a-f]{2}){1,65536}$/.test(template.bytecode)
      || encode(template.link_references)!=='{}') throw Error('Unlinked bounded runtime template required');
  const refs=template.immutable_references, ids=template.immutable_identifiers;
  if (!refs || !ids || typeof refs!=='object' || Array.isArray(refs)) throw Error('Immutable layout required');
  keys(ids,Object.keys(refs));
  const output=Buffer.from(template.bytecode.slice(2),'hex'), occupied=new Set(), seen=new Set();
  for (const [id,spans] of Object.entries(refs)) {
    const info=ids[id]; keys(info,['source','contract','name','type']);
    if (!/^(0|[1-9][0-9]*)$/.test(id)) throw Error('Invalid immutable AST id');
    const key=`${info.source}:${info.contract}.${info.name}`;
    if (!Object.hasOwn(expected,key) || expected[key]!==info.type || seen.has(key)) throw Error('Unknown immutable source identity');
    seen.add(key);
    const value=values[key];
    if (typeof value!=='bigint' || value<=0n || value>MAX_UINT
        || (info.type!=='uint256' && value>=(1n<<160n))) throw Error('Invalid immutable value');
    if (!Array.isArray(spans) || !spans.length || spans.length>4096) throw Error('Bounded immutable spans required');
    for (const span of spans) {
      keys(span,['start','length']);
      if (!Number.isSafeInteger(span.start) || span.start<0 || span.length!==32 || span.start+32>output.length) throw Error('Invalid immutable span');
      for(let offset=span.start;offset<span.start+32;offset++) {
        if (occupied.has(offset) || output[offset]!==0) throw Error('Overlapping or nonzero immutable placeholder');
        occupied.add(offset);
      }
      Buffer.from(value.toString(16).padStart(64,'0'),'hex').copy(output,span.start);
    }
  }
  if(seen.size!==Object.keys(expected).length) throw Error('Incomplete immutable layout');
  const bytecode='0x'+output.toString('hex');
  return {bytecode,runtime_hash:ethers.keccak256(bytecode),predicted:true,deployed_verified:false};
}
function buildPlan(input) {
  keys(input,['artifact','actor','nonces','gas','funding']);
  const {artifact,nonces,gas,funding}=input;
  if (!verifiedArtifacts.has(artifact)) throw Error('Verify artifact before planning');
  const actor=address(input.actor);
  keys(nonces,CHAINS); keys(gas,STEPS);
  keys(funding,['reactiveWei','callbackWei','maxCostWei']); keys(funding.maxCostWei,CHAINS);
  const starting=Object.fromEntries(CHAINS.map(c=>[c,uint(nonces[c],{maximum:MAX_NONCE})]));
  if(starting['5318007']+2n>MAX_NONCE || starting['1301']+1n>MAX_NONCE) throw Error('Nonce range exhausted');
  const limits={};
  for(const step of STEPS) {
    keys(gas[step],['gasLimit','maxFeePerGas','maxPriorityFeePerGas']);
    const limit=uint(gas[step].gasLimit,{minimum:21000n,maximum:30000000n});
    const fee=uint(gas[step].maxFeePerGas,{minimum:1n});
    const tip=uint(gas[step].maxPriorityFeePerGas,{minimum:1n});
    if(tip>fee || limit*fee>MAX_UINT) throw Error('Gas fee caps invalid');
    limits[step]={gasLimit:limit.toString(),maxFeePerGas:fee.toString(),maxPriorityFeePerGas:tip.toString()};
  }
  const reserve=uint(funding.reactiveWei,{minimum:1n}), callbackReserve=uint(funding.callbackWei,{minimum:1n});
  const addresses={origin:ethers.getCreateAddress({from:actor,nonce:starting['84532']}),
    reactive:ethers.getCreateAddress({from:actor,nonce:starting['5318007']}),
    callback:ethers.getCreateAddress({from:actor,nonce:starting['1301']})};
  const topic=ethers.id('PriceGuardTripped(bytes32,uint256,uint256)');
  const args={origin:[],reactive:['84532',addresses.origin,topic],callback:[PROXY,addresses.reactive]};
  const contracts=Object.fromEntries(artifact.contracts.map(c=>[c.name,c]));
  const roles={origin:'PriceGuardOrigin',reactive:'PriceGuardReactive',callback:'PriceGuardCallback'};
  const values={origin:{'PriceGuardOrigin.sol:PriceGuardOrigin.publisher':BigInt(actor)},
    reactive:{'PriceGuardReactive.sol:PriceGuardReactive.owner':BigInt(actor),
      'PriceGuardReactive.sol:PriceGuardReactive.originChainId':84532n,
      'PriceGuardReactive.sol:PriceGuardReactive.originContract':BigInt(addresses.origin),
      'PriceGuardReactive.sol:PriceGuardReactive.topic0':BigInt(topic),[PAYER]:BigInt(SYSTEM)},
    callback:{[PAYER]:BigInt(PROXY),[SENDER]:BigInt(addresses.reactive)}};
  const runtimes=Object.fromEntries(Object.entries(roles).map(([role,name])=>[role,patchRuntime(contracts[name],values[role])]));
  const data=Object.fromEntries(Object.entries(roles).map(([role,name])=>{
    const contract=contracts[name];
    if(encode(contract.creation_link_references)!=='{}' || !/^0x(?:[0-9a-f]{2}){1,131072}$/.test(contract.creation_bytecode)) throw Error('Unlinked creation bytecode required');
    return [role,contract.creation_bytecode+new ethers.Interface(contract.abi).encodeDeploy(args[role]).slice(2)];
  }));
  const setter=new ethers.Interface(contracts.PriceGuardReactive.abi);
  const deposit=new ethers.Interface(['function depositTo(address) payable']);
  const tx=(step,chainId,nonce,to,callData,value='0')=>({step,chainId,nonce:nonce.toString(),from:actor,to,data:callData,value,...limits[step]});
  const intents=[tx(STEPS[0],'84532',starting['84532'],null,data.origin),
    tx(STEPS[1],'5318007',starting['5318007'],null,data.reactive),
    tx(STEPS[2],'1301',starting['1301'],null,data.callback),
    tx(STEPS[3],'5318007',starting['5318007']+1n,addresses.reactive,setter.encodeFunctionData('setDestination',['1301',addresses.callback])),
    tx(STEPS[4],'5318007',starting['5318007']+2n,SYSTEM,deposit.encodeFunctionData('depositTo',[addresses.reactive]),reserve.toString()),
    tx(STEPS[5],'1301',starting['1301']+1n,PROXY,deposit.encodeFunctionData('depositTo',[addresses.callback]),callbackReserve.toString())];
  const totals=Object.fromEntries(CHAINS.map(c=>[c,0n]));
  for(const intent of intents) totals[intent.chainId]+=BigInt(intent.value)+BigInt(intent.gasLimit)*BigInt(intent.maxFeePerGas);
  for(const chain of CHAINS) if(totals[chain]>uint(funding.maxCostWei[chain],{minimum:1n})) throw Error('Per-chain maximum spend exceeded');
  const plan={format_version:1,kind:'offline-unsigned-deployment-plan',actor,addresses,constructorArguments:args,
    artifact_sha256:digest(artifact),runtimes,intents,maximumCostWei:Object.fromEntries(CHAINS.map(c=>[c,totals[c].toString()])),
    approvedMaximumCostWei:{...funding.maxCostWei},broadcast:false,chain_verified:false,
    requirements:['Preflight chain IDs, empty EOA code, current nonces, balances, gas estimates, trusted proxy/system and zero debts.',
      'Verify every prior receipt and expected deployed runtime before approving the next dependent transaction.',
      'Obtain explicit per-transaction wallet approval; retain unknown submissions and never automatically resend.',
      'Predicted CREATE addresses require direct deployment from this actor with exactly these per-chain nonces.',
      'These fee maxima do not prove current fees, L2 data surcharges, deployment success, source audit or available funds.']};
  return freeze({...plan,plan_sha256:digest(plan)});
}
module.exports={verifyArtifact,buildPlan,patchRuntime};
