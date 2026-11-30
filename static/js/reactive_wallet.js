/* Private operator-only wallet requests. Never stores keys, signs on server or retries. */
'use strict';
(() => {
  const root=document.querySelector('[data-reactive-wallet]');
  if(!root) return;
  const id=root.dataset.reactiveWallet;
  const endpoint='/api/workspace/reactive/wallet/'+encodeURIComponent(id);
  const status=document.getElementById('wallet-status');
  const details=document.getElementById('wallet-intent');
  const reviewed=document.getElementById('wallet-reviewed');
  const send=document.getElementById('wallet-send');
  const connect=document.getElementById('wallet-connect');
  let state=null, busy=false, locked=false, connected=false, activeStep=null;
  function message(text) {status.textContent=text;}
  function disable() {locked=true;send.disabled=true;connect.disabled=true;reviewed.disabled=true;reviewed.checked=false;}
  async function responseJSON(response) {
    if(!response.ok) throw Error('Operator request did not complete');
    return await response.json();
  }
  async function readState() {return responseJSON(await fetch(endpoint,{credentials:'same-origin',cache:'no-store'}));}
  async function write(path,body) {
    const csrf=await responseJSON(await fetch('/api/csrf',{credentials:'same-origin',cache:'no-store'}));
    return responseJSON(await fetch(endpoint+path,{method:'POST',credentials:'same-origin',cache:'no-store',
      headers:{'Content-Type':'application/json','X-CSRF-Token':csrf.csrf_token},body:JSON.stringify(body)}));
  }
  function quantity(value) {
    if(typeof value!=='string'||!/^(0|[1-9][0-9]{0,77})$/.test(value)) throw Error('Invalid intent quantity');
    return '0x'+BigInt(value).toString(16);
  }
  function requestFor(intent) {
    const tx={chainId:quantity(intent.chainId),nonce:quantity(intent.nonce),from:intent.from,data:intent.data,
      value:quantity(intent.value),gas:quantity(intent.gasLimit),maxFeePerGas:quantity(intent.maxFeePerGas),
      maxPriorityFeePerGas:quantity(intent.maxPriorityFeePerGas)};
    if(intent.to!==null) tx.to=intent.to;
    return tx;
  }
  async function lock(reason,text) {
    disable();
    try {await write('/lock',{reason});} catch(_) { /* UNKNOWN already persists if a prompt began. */ }
    message(text+' Do not resend. Ask the operator to inspect the recorded intent and chain.');
  }
  async function identity(provider,expected) {
    const accounts=await provider.request({method:'eth_accounts'});
    const chain=await provider.request({method:'eth_chainId'});
    if(!Array.isArray(accounts)||accounts.length!==1||typeof accounts[0]!=='string'
       ||accounts[0].toLowerCase()!==expected.from.toLowerCase()) throw Error('account-changed');
    if(typeof chain!=='string'||BigInt(chain)!==BigInt(expected.chainId)) throw Error('network-changed');
  }
  async function boot() {
    try {
      state=await readState();
      const intent=state.plan.intents.find(item=>item.step===state.next_step);
      if(intent) details.value=JSON.stringify(requestFor(intent),null,2);
      if(!state.signing_enabled||!intent) {disable();return;}
      activeStep=intent.step;
      reviewed.disabled=true;connect.disabled=false;
      const provider=window.ethereum;
      if(provider&&typeof provider.on==='function') {
        provider.on('accountsChanged',()=>{if(connected) void lock('account-changed','The connected wallet account changed.');});
        provider.on('chainChanged',()=>{if(connected) void lock('network-changed','The wallet network changed.');});
      }
    } catch(_) {disable();message('Private wallet state is unavailable. No transaction was requested.');}
  }
  document.getElementById('wallet-review-form').addEventListener('submit',event=>event.preventDefault());
  connect.addEventListener('click',async()=>{
    if(locked||busy||!state||!state.signing_enabled) return;
    const provider=window.ethereum;
    if(!provider||typeof provider.request!=='function') {message('Open a compatible browser wallet, select the displayed network, and try connecting again. No transaction was requested.');return;}
    connect.disabled=true;
    try {
      await provider.request({method:'eth_requestAccounts'});
      const intent=state.plan.intents.find(item=>item.step===activeStep);
      await identity(provider,requestFor(intent));
      if(locked) return;
      connected=true;reviewed.disabled=false;
      message('Reviewed account and network connected. Check the exact transaction and its approval box before continuing.');
    } catch(_) {await lock('account-changed','Wallet connection was rejected or differs from the reviewed account/network.');}
  });
  reviewed.addEventListener('change',()=>{send.disabled=locked||busy||!reviewed.checked;});
  send.addEventListener('click',async()=>{
    if(busy||locked||!connected||!reviewed.checked||!state||!state.signing_enabled) return;
    busy=true;send.disabled=true;
    const provider=window.ethereum;
    if(!provider||typeof provider.request!=='function') {
      busy=false;message('Open a compatible browser wallet, connect only the reviewed account, then reload. No transaction was requested.');return;
    }
    try {
      const intent=state.plan.intents.find(item=>item.step===activeStep);
      const expected=requestFor(intent);
      await identity(provider,expected);
      if(locked) return;
      // The durable UNKNOWN transition precedes every eth_sendTransaction prompt.
      const prepared=await write('/begin',{step:activeStep});
      if(JSON.stringify(prepared.transaction)!==JSON.stringify(expected)) {
        // Server serialization order is not semantic; compare field/value sets.
        const keys=Object.keys(expected).sort();
        if(JSON.stringify(Object.keys(prepared.transaction).sort())!==JSON.stringify(keys)
           ||keys.some(key=>prepared.transaction[key]!==expected[key])) throw Error('preflight-failed');
      }
      if(locked) return;
      const nonce=await provider.request({method:'eth_getTransactionCount',params:[expected.from,'pending']});
      const balance=await provider.request({method:'eth_getBalance',params:[expected.from,'latest']});
      const gas=await provider.request({method:'eth_estimateGas',params:[expected]});
      const chain=String(BigInt(expected.chainId));
      const remainingBudget=BigInt(state.plan.approvedMaximumCostWei[chain])-BigInt(state.spent_wei[chain]);
      if(remainingBudget<0n||BigInt(nonce)!==BigInt(expected.nonce)||BigInt(balance)<remainingBudget
         ||BigInt(gas)>BigInt(expected.gas)) throw Error('preflight-failed');
      await identity(provider,expected);
      if(locked) return;
      message('Wallet approval is pending. An unknown intent is retained; do not reload or resend.');
      const hash=await provider.request({method:'eth_sendTransaction',params:[expected]});
      if(typeof hash!=='string'||!/^0x[0-9a-fA-F]{64}$/.test(hash)||/^0x0{64}$/.test(hash)) throw Error('malformed-wallet-response');
      await write('/submitted',{step:activeStep,tx_hash:hash});
      disable();
      message('Transaction hash recorded as unverified. The next step stays locked until independent receipt inspection. Do not resend.');
    } catch(error) {
      const reason=error&&error.code===4001?'wallet-rejected':
        ['account-changed','network-changed','preflight-failed','malformed-wallet-response'].includes(error&&error.message)?error.message:'unknown-send';
      await lock(reason,reason==='wallet-rejected'?'The wallet request was rejected.':'The wallet outcome needs review.');
    } finally {busy=false;send.disabled=true;}
  });
  void boot();
})();
