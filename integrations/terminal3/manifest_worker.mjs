/** Credential-free, fixed Testnet signed-manifest lookup. Parent owns lifetime. */
import {parentPort,workerData} from 'node:worker_threads';
import {fetchTrustedManifest} from '@terminal3/t3n-sdk';
import {publicManifestFetch} from './manifest_fetch.mjs';
// This global belongs exclusively to this credential-free, killable worker.
globalThis.fetch=publicManifestFetch();
try {
  const floor=workerData.minimumManifestVersion;
  if(!Number.isSafeInteger(floor)||floor<=0)throw Error('floor');
  const anchor=await fetchTrustedManifest('testnet',{minVersion:floor});
  if(JSON.stringify(anchor).length>65536)throw Error('manifest too large');
  parentPort.postMessage({ok:true,anchor});
} catch {parentPort.postMessage({ok:false});}
