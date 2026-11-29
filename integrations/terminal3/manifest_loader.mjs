/** Killable manifest lookup: SDK has no fetch cancellation option. No secrets. */
import {Worker} from 'node:worker_threads';
const script=new URL('./manifest_worker.mjs',import.meta.url);
const unavailable=()=>new Error('Terminal 3 signed manifest unavailable');
const spawn=(url,options)=>new Worker(url,options);
// A worker's SDK cache dies with it. Preserve a parent-process high-water too;
// isolated synthetic factories cannot poison the real SDK floor.
const floors=new WeakMap();
export function readTrustedManifest(minimumManifestVersion,{workerFactory=spawn}={}) {
  if(!Number.isSafeInteger(minimumManifestVersion)||minimumManifestVersion<=0)return Promise.reject(unavailable());
  return new Promise((resolve,reject)=>{
    const requiredFloor=Math.max(minimumManifestVersion,floors.get(workerFactory)??0);
    const worker=workerFactory(script,{workerData:{minimumManifestVersion:requiredFloor},env:{},execArgv:[],
      stdout:true,stderr:true,resourceLimits:{maxOldGenerationSizeMb:128,stackSizeMb:4}});
    // Do not forward SDK console/error output into operator logs.
    worker.stdout?.resume();worker.stderr?.resume();
    let settled=false;
    const finish=(error,anchor)=>{
      if(settled)return;
      settled=true;clearTimeout(timer);
      void worker.terminate().catch(()=>{});
      if(error)reject(unavailable());else resolve(anchor);
    };
    const timer=setTimeout(()=>finish(true),10000);
    worker.once('message',message=>{
      if(settled)return;
      const version=message?.anchor?.source?.manifest_version;
      if(message?.ok!==true || !Number.isSafeInteger(version)
          || version<Math.max(requiredFloor,floors.get(workerFactory)??0))return finish(true);
      floors.set(workerFactory,version);
      finish(false,message.anchor);
    });
    worker.once('error',()=>finish(true));
    worker.once('exit',()=>finish(true));
  });
}
