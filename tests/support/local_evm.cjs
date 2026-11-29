// Local, ephemeral EDR chain; never reads wallets or opens an RPC network.
module.exports = async function localEvm(requireTools, ethers, {chainId, accountCount=2}) {
 const edr=requireTools('@nomicfoundation/edr');
 const context=new edr.EdrContext();
 await context.registerProviderFactory(edr.GENERIC_CHAIN_TYPE,edr.genericChainProviderFactory());
 // Native test API is pinned to EDR0.26.0. Generated accounts are discarded
 // with this local process; nothing reads operator wallets or network config.
 const wallets=Array.from({length:accountCount},()=>ethers.Wallet.createRandom());
 const genesis=edr.l1GenesisState(edr.l1HardforkFromString('shanghai'));
 for(const wallet of wallets)genesis.push({address:ethers.getBytes(wallet.address),balance:10n**21n});
 const localChainId=chainId;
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
 return conn;
};
