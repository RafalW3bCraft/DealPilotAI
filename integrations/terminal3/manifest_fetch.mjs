/** Credential-free bounded fetch for the isolated manifest worker only. */
const URL='https://cn-api.sg.testnet.t3n.terminal3.io/api/trust-manifest';
export function publicManifestFetch(fetchImpl=globalThis.fetch) {
  return async(input,options={})=>{
    if(input!==URL || (options.method && options.method!=='GET'))throw Error('Manifest transport refused');
    const response=await fetchImpl(URL,{method:'GET',redirect:'manual',
      headers:{accept:'application/json'},signal:AbortSignal.timeout(8000)});
    const reader=response.body?.getReader();
    if(!reader)throw Error('Manifest body unavailable');
    let length=0;const chunks=[];
    try {
      while(true){
        const {done,value}=await reader.read();if(done)break;
        length+=value.byteLength;if(length>65536)throw Error('Manifest body unavailable');
        chunks.push(value);
      }
      return new Response(new Blob(chunks),{status:response.status,headers:response.headers});
    } catch {
      void reader.cancel().catch(()=>{});throw Error('Manifest body unavailable');
    } finally {reader.releaseLock();}
  };
}
