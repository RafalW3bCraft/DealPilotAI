// Offline EVM checks. See integrations/reactive/README.md for pinned setup.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const solc = require('solc');
const { createRequire } = require('node:module');
const requireTools = createRequire(path.resolve('integrations/reactive/package.json'));
const { ethers } = require('ethers');

const revision = '3ade0dcf1d27e67e5783ef807e73a1b9e0c0cce8';
if (!process.env.REACTIVE_LIB) throw Error('Set REACTIVE_LIB to the pinned Omni library checkout');
const git = (...args) => execFileSync('git', ['-C', process.env.REACTIVE_LIB, ...args], {encoding:'utf8'}).trim();
if (git('rev-parse', 'HEAD') !== revision || git('status', '--porcelain', '--', 'src')) {
  throw Error('Omni library checkout must have the pinned revision and a clean src directory');
}

const sourceDir = 'integrations/reactive/contracts';
const files = ['PriceGuardReactive.sol', 'PriceGuardCallback.sol', 'PriceGuardOrigin.sol'];
const sources = Object.fromEntries(files.map(f => [f, {content: fs.readFileSync(path.join(sourceDir, f), 'utf8')}]));
sources['MockSystem.sol'] = {content: `pragma solidity ^0.8.29;
contract MockSystem {
  event Requested(uint256 chainId, address recipient, uint64 gasLimit, bytes payload);
  struct Config { uint256 chainId; address recipient; uint64 gasLimit; bytes payload; }
  function subscribe(uint256,address,uint256,uint256,uint256,uint256) external {}
  function requestCallbackV_1_0(Config calldata c) external { emit Requested(c.chainId,c.recipient,c.gasLimit,c.payload); }
  function forward(address target, bytes calldata data) external { (bool ok,) = target.call(data); require(ok); }
}`};
const input = {language:'Solidity', sources, settings:{evmVersion:'shanghai', outputSelection:{'*':{'*':['abi','evm.bytecode.object','evm.deployedBytecode.object']}}}};
const out = JSON.parse(solc.compile(JSON.stringify(input), {import: (name) => {
  try { return {contents: fs.readFileSync(path.join(process.env.REACTIVE_LIB, name.replace('@reactive/', '')), 'utf8')}; }
  catch (e) { return {error: e.message}; }
}}));
const errors = (out.errors || []).filter(x => x.severity === 'error');
if (errors.length) throw Error(errors.map(x=>x.formattedMessage).join('\n'));
function artifact(file, name) { return out.contracts[file][name]; }
async function main() {
  const chain = await require('../support/local_evm.cjs')(requireTools, ethers, {chainId:84532n, accountCount:3});
  const provider = new ethers.BrowserProvider(chain.provider, undefined, {cacheTimeout:-1});
  const owner = await provider.getSigner(0), stranger = await provider.getSigner(1), proxy = await provider.getSigner(2);
  const systemAddress = '0x8888888888888888888888888888888888888888';
  const mock = artifact('MockSystem.sol','MockSystem');
  await provider.send('hardhat_setCode', [systemAddress, '0x' + mock.evm.deployedBytecode.object]);
  const system = new ethers.Contract(systemAddress, mock.abi, owner);
  async function deploy(file, name, args) { const a=artifact(file,name); const c=await new ethers.ContractFactory(a.abi,a.evm.bytecode.object,owner).deploy(...args); await c.waitForDeployment(); return c; }
  const signal = await deploy('PriceGuardOrigin.sol','PriceGuardOrigin',[]);
  const sku = ethers.id('DEMO-CABLE-001');
  await assert.rejects(signal.connect(stranger).trip(sku,100,150));
  await assert.rejects(signal.trip(ethers.ZeroHash,100,150));
  await assert.rejects(signal.trip(sku,100,100));
  const initial = await (await signal.trip(sku,100,150)).wait();
  const published = signal.interface.parseLog(initial.logs[0]);
  assert.equal(published.name,'PriceGuardTripped');
  assert.equal(published.args.sku,sku);
  assert.equal(await signal.publisher(),await owner.getAddress());
  assert.equal(await signal.COOLDOWN_SECONDS(),60n);
  await assert.rejects(signal.trip(sku,100,160));
  // A different SKU has its own clock; Base block counts are not elapsed time.
  await (await signal.trip(ethers.id('DEMO-CABLE-002'),100,150)).wait();
  const start = (await provider.getBlock(initial.blockNumber)).timestamp;
  await provider.send('evm_setNextBlockTimestamp',[start+59]);
  await assert.rejects(signal.trip(sku,100,160,{gasLimit:500000}));
  await provider.send('evm_setNextBlockTimestamp',[start+60]);
  const cooled = await (await signal.trip(sku,100,160,{gasLimit:500000})).wait();
  assert.equal(cooled.logs.length,1);
  assert.equal(await signal.lastPublishedAt(sku),BigInt(start+60));
  const origin = await stranger.getAddress();
  const reactive = await deploy('PriceGuardReactive.sol','PriceGuardReactive',[84532,origin,42]);
  const callback = await deploy('PriceGuardCallback.sol','PriceGuardCallback',[await proxy.getAddress(),await reactive.getAddress()]);
  await assert.rejects(reactive.connect(stranger).setDestination(1301,await callback.getAddress()));
  await assert.rejects(reactive.setDestination(0,await callback.getAddress()));
  await (await reactive.setDestination(1301,await callback.getAddress())).wait();
  const data = ethers.AbiCoder.defaultAbiCoder().encode(['uint256','uint256'],[100,150]);
  const log = [84532,origin,42,123,0,0,data,100,2,1000,2000,1];
  await assert.rejects(reactive.connect(stranger).react(log));
  const call = reactive.interface.encodeFunctionData('react',[log]);
  const one = await (await system.forward(await reactive.getAddress(),call)).wait();
  const two = await (await system.forward(await reactive.getAddress(),call)).wait();
  const parse = receipt => receipt.logs.flatMap(l=>{try {const x=system.interface.parseLog(l);return x&&x.name==='Requested'?[x]:[];}catch {return [];}});
  assert.equal(parse(one).length,1); assert.equal(parse(two).length,0);
  const payload = parse(one)[0].args.payload;
  const decoded = callback.interface.decodeFunctionData('onPriceGuard',payload);
  const eventId = decoded.eventId;
  await assert.rejects(callback.connect(stranger).onPriceGuard(await reactive.getAddress(),eventId,decoded.sku,100,150));
  await assert.rejects(callback.connect(proxy).onPriceGuard(await stranger.getAddress(),eventId,decoded.sku,100,150));
  const first = await (await callback.connect(proxy).onPriceGuard(await reactive.getAddress(),eventId,decoded.sku,100,150)).wait();
  const second = await (await callback.connect(proxy).onPriceGuard(await reactive.getAddress(),eventId,decoded.sku,100,150)).wait();
  assert.equal(first.logs.length,1); assert.equal(second.logs.length,0); assert.equal(await callback.handled(eventId),true);
  const distinct = [...log]; distinct[11] = 2;
  const three = await (await system.forward(await reactive.getAddress(),reactive.interface.encodeFunctionData('react',[distinct]))).wait();
  assert.equal(parse(three).length,1);
  console.log('Reactive contracts: owner, authenticated caller, event identity and callback deduplication passed on local EVM');
  await chain.close();
}
main().catch(e=>{console.error(e);process.exitCode=1});
