// Original MIT test fixtures; every transaction runs on a fresh local EDR chain.
// No wallet secrets, RPC URL, public deployment, or Aevum payment is used.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');
const { execFileSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const requireTools = createRequire(path.resolve('integrations/aevum/package.json'));
const solc = requireTools('solc');
const { ethers } = requireTools('ethers');
const ASSET_ADDRESS = '0x456569838f1d43009A91ebA4263147Afd7233483';
const source = fs.readFileSync('integrations/aevum/contracts/QDayInvoicePayments.sol', 'utf8');
const mock = `// SPDX-License-Identifier: MIT
pragma solidity 0.8.39;
contract TestToken {
 mapping(address=>uint256) public balanceOf;
 mapping(address=>mapping(address=>uint256)) public allowance;
 uint256 public mode;
 event Transfer(address indexed from,address indexed to,uint256 amount);
 function mint(address a,uint256 n) external {balanceOf[a]+=n;}
 function setMode(uint256 n) external {mode=n;}
 function approve(address a,uint256 n) external returns(bool){allowance[msg.sender][a]=n;return true;}
 function transferFrom(address a,address b,uint256 n) external returns(bool){
  if(mode==1)return false;
  if(mode==6)return true; // dishonest success without moving tokens
  if(mode==7){assembly {mstore(0,1) return(31,1)}} // malformed ABI return
  require(mode!=2,"test revert");
  require(allowance[a][msg.sender]>=n,"test allowance");
  allowance[a][msg.sender]-=n;
  balanceOf[a]-=n;
  uint256 credit=mode==3?n-1:n;
  balanceOf[b]+=credit;
  emit Transfer(a,b,credit);
  if(mode==4){assembly {return(0,0)}}
  if(mode==5){
   (bool ok,)=msg.sender.call(abi.encodeWithSignature("pay(bytes32,address,uint256,uint256)",bytes32(uint256(1)),b,n,block.timestamp+100));
   require(!ok,"reentrancy unexpectedly succeeded");
  }
  return true;
 }
}`;
const input = {language:'Solidity', sources:{'QDayInvoicePayments.sol':{content:source},'TestToken.sol':{content:mock}},
 settings:{evmVersion:'shanghai',optimizer:{enabled:true,runs:200},outputSelection:{'*':{'*':['abi','evm.bytecode.object','evm.deployedBytecode.object']}}}};
const out = JSON.parse(solc.compile(JSON.stringify(input), {import:name=>{
 const target = path.resolve('integrations/aevum/node_modules',name);
 if (!target.startsWith(path.resolve('integrations/aevum/node_modules')+path.sep)) return {error:'Import outside pinned dependencies'};
 try{return {contents:fs.readFileSync(target,'utf8')}}catch(e){return {error:e.message}}
}}));
const errors=(out.errors||[]).filter(e=>e.severity==='error');
if(errors.length)throw Error(errors.map(e=>e.formattedMessage).join('\n'));
const artifact=out.contracts['QDayInvoicePayments.sol'].QDayInvoicePayments;
const tokenArtifact=out.contracts['TestToken.sol'].TestToken;
const runtime='0x'+artifact.evm.deployedBytecode.object;
const runtimeHash=createHash('sha256').update(Buffer.from(runtime.slice(2),'hex')).digest('hex');
// The simulated chain clock is deliberately independent of host wall time.
const python=process.env.QDAY_TEST_PYTHON||'python';
function callPython(operation, payload){
 const code=`import json,sys\nfrom integrations.aevum.bound_invoices import Invoice\nfrom integrations.aevum.invoice_protocol import RouterPolicy,payment_plan,verify_router_payment\nx=json.load(sys.stdin)\ni=Invoice(**x['invoice'])\np=RouterPolicy(**x['policy'])\nclass RPC:\n def call(self,method,params):\n  return x['token_code'] if method=='eth_getCode' and params[0].lower()=='0x456569838f1d43009a91eba4263147afd7233483' else x['observations'][method]\nr=payment_plan(i,p,now=i.created_at) if '${operation}'=='plan' else verify_router_payment(i,x['tx_hash'],p,RPC())\nprint(json.dumps(r))`;
 return JSON.parse(execFileSync(python,['-c',code],{input:JSON.stringify(payload),encoding:'utf8',env:{...process.env,PYTHON_DOTENV_DISABLED:'1'}}));
}
async function main(){
 const edr=requireTools('@nomicfoundation/edr');
 const context=new edr.EdrContext();
 await context.registerProviderFactory(edr.GENERIC_CHAIN_TYPE,edr.genericChainProviderFactory());
 // Native test API is pinned to EDR0.26.0. Generated accounts are discarded
 // with this local process; nothing reads operator wallets or network config.
 const wallets=[ethers.Wallet.createRandom(),ethers.Wallet.createRandom()];
 const genesis=edr.l1GenesisState(edr.l1HardforkFromString('shanghai'));
 for(const wallet of wallets)genesis.push({address:ethers.getBytes(wallet.address),balance:10n**21n});
 const localChainId=process.env.QDAY_WRONG_CHAIN_TEST==='1'?1n:44005n;
 const native=await context.createProvider(edr.GENERIC_CHAIN_TYPE,{
  allowBlocksWithSameTimestamp:false,allowUnlimitedContractSize:false,
  bailOnCallFailure:true,bailOnTransactionFailure:true,chainId:localChainId,
  coinbase:new Uint8Array(20),genesisState:genesis,hardfork:'shanghai',
  initialBaseFeePerGas:1000000000n,minGasPrice:0n,
  mining:{autoMine:true,blockGasLimit:30000000n,memPool:{order:edr.MineOrdering.Fifo}},
  network:{genesisBlockGasLimit:30000000n,genesisBlockTime:1700000000n},networkId:localChainId,
  observability:{includeCallTraces:edr.IncludeTraces.None,recordStack:edr.StackSnapshotType.None},
  ownedAccounts:wallets.map(w=>w.privateKey),precompileOverrides:[],
 },{enable:false,decodeConsoleLogInputsCallback:()=>[],printLineCallback:()=>{}},
 {subscriptionCallback:()=>{}},new edr.ContractDecoder());
 let requestId=0;
 const conn={provider:{request:async({method,params=[]})=>{
  const response=await native.handleRequest(JSON.stringify({jsonrpc:'2.0',id:++requestId,method,params}));
  const data=typeof response.data==='string'?JSON.parse(response.data):response.data;
  if(data.error){const e=Error(data.error.message);e.code=data.error.code;e.data=data.error.data;throw e;}
  return data.result;
 }},close:async()=>{}};
 const rpc=(method,params=[])=>conn.provider.request({method,params});
 const provider=new ethers.BrowserProvider(conn.provider, undefined, {cacheTimeout:-1});
 const buyer=await provider.getSigner(0),merchant=await provider.getSigner(1);
 const factory=new ethers.ContractFactory(artifact.abi,artifact.evm.bytecode.object,buyer);
 if(process.env.QDAY_WRONG_CHAIN_TEST==='1'){
  await rpc('hardhat_setCode',[ASSET_ADDRESS,'0x'+tokenArtifact.evm.deployedBytecode.object]);
  await assert.rejects(factory.deploy());
  console.log('Wrong-chain deployment rejected on isolated local chain');return;
 }
 await assert.rejects(factory.deploy()); // official token code absent on fresh local chain
 await rpc('hardhat_setCode',[ASSET_ADDRESS,'0x'+tokenArtifact.evm.deployedBytecode.object]);
 const router=await factory.deploy();await router.waitForDeployment();
 const routerAddress=await router.getAddress();
 const token=new ethers.Contract(ASSET_ADDRESS,tokenArtifact.abi,buyer);
 const payer=await buyer.getAddress(),recipient=await merchant.getAddress();
 const now=Number((await rpc('eth_getBlockByNumber',['latest',false])).timestamp);
 const terms={invoice:{id:'local-evm-invoice',merchant:recipient.toLowerCase(),payer:payer.toLowerCase(),actor:'local-test',amount:100,chain:44005,created_at:now,expires_at:now+3600,status:'pending',tx_hash:null},policy:{router:routerAddress,runtime_sha256:runtimeHash,token_runtime_sha256:createHash('sha256').update(Buffer.from(tokenArtifact.evm.deployedBytecode.object,'hex')).digest('hex')}};
 const plan=callPython('plan',terms);
 assert.equal(router.interface.getFunction('pay').selector,plan.payment.data.slice(0,10));
 assert.equal(router.interface.getEvent('InvoicePaid').topicHash,'0x5750acb766d3d301b91a38c8ae946360ee4b39eb7762323a03f9426c35a4a138');
 assert.equal(await router.invoiceKey(plan.nonce,payer,recipient,100,plan.deadline),plan.commitment);
 assert.equal(router.interface.encodeFunctionData('pay',[plan.nonce,recipient,100,plan.deadline]),plan.payment.data);
 await(await token.mint(payer,1000)).wait();
 const args=[plan.nonce,recipient,100,plan.deadline];
 await assert.rejects(router.pay(...args)); // no allowance; no consumed commitment
 assert.equal(await router.paid(plan.commitment),false);
 await(await token.approve(routerAddress,100)).wait();
 await assert.rejects(router.pay(plan.nonce,payer,100,plan.deadline));
 await assert.rejects(router.pay(plan.nonce,ethers.ZeroAddress,100,plan.deadline));
 await assert.rejects(router.pay(plan.nonce,routerAddress,100,plan.deadline));
 await assert.rejects(router.pay(plan.nonce,recipient,0,plan.deadline));
 await assert.rejects(router.pay(ethers.ZeroHash,recipient,100,plan.deadline));
 await assert.rejects(router.pay(plan.nonce,recipient,100,now-1));
 for(const mode of [1,2,3,6,7]){
  await(await token.setMode(mode)).wait();
  await assert.rejects(router.pay(...args));
  assert.equal(await router.paid(plan.commitment),false);
  assert.equal(await token.balanceOf(recipient),0n);
 }
 await(await token.setMode(0)).wait();
 const paid=await(await buyer.sendTransaction(plan.payment)).wait();
 assert.equal(await router.paid(plan.commitment),true);
 assert.equal(await token.balanceOf(recipient),100n);
 assert.equal(await token.balanceOf(payer),900n);
 await assert.rejects(router.pay(...args));
 const decoded=paid.logs.flatMap(log=>{try{const e=router.interface.parseLog(log);return e?.name==='InvoicePaid'?[e]:[]}catch{return[]}});
 assert.equal(decoded.length,1);assert.equal(decoded[0].args.commitment,plan.commitment);
 await rpc('hardhat_mine',['0xb']);
 const receipt=await rpc('eth_getTransactionReceipt',[paid.hash]);
 const tx=await rpc('eth_getTransactionByHash',[paid.hash]);
 const block=await rpc('eth_getBlockByNumber',[receipt.blockNumber,false]);
 const observations={eth_chainId:await rpc('eth_chainId'),eth_getTransactionReceipt:receipt,eth_getTransactionByHash:tx,eth_getBlockByNumber:block,eth_blockNumber:await rpc('eth_blockNumber'),eth_getCode:runtime};
 const proof=callPython('verify',{...terms,tx_hash:paid.hash,observations,token_code:'0x'+tokenArtifact.evm.deployedBytecode.object});
 assert.equal(proof.status,'verified_observation');assert.equal(proof.settlement_journaled,false);
 assert.equal(proof.commitment,plan.commitment);
 for(const mode of [4,5]){
  await(await token.setMode(mode)).wait();await(await token.approve(routerAddress,100)).wait();
  const nonce=ethers.sha256(ethers.toUtf8Bytes('local-'+mode));
  await(await router.pay(nonce,recipient,100,plan.deadline)).wait(); // no-return safely accepted; reentry blocked
 }
 await assert.rejects(buyer.sendTransaction({...plan.payment,value:1}));
 execFileSync(process.execPath,[__filename],{env:{...process.env,QDAY_WRONG_CHAIN_TEST:'1'},stdio:'pipe'});
 const artifactDir='integrations/aevum/artifacts';fs.mkdirSync(artifactDir,{recursive:true});
 fs.writeFileSync(path.join(artifactDir,'QDayInvoicePayments.json'),JSON.stringify({compiler:solc.version(),evmVersion:'shanghai',optimizer:{enabled:true,runs:200},runtime_sha256:runtimeHash,...artifact},null,2)+'\n');
 console.log(JSON.stringify({environment:'local EDR only',compiler:solc.version(),runtime_sha256:runtimeHash,abi_python_solidity_agree:true,local_receipt_verified:true,replay_and_failure_atomicity:true,public_deployment:false,genuine_aevum_payment:false}));
 await conn.close();
}
main().catch(e=>{console.error(e);process.exitCode=1});
