/** Testnet-only public TLS probe. No dotenv, accounts, agent keys or private inputs. */
import {pathToFileURL} from 'node:url';
import {createAttestedTlsFetch} from '@terminal3/t3n-sdk';
import {readTrustedManifest} from './manifest_loader.mjs';

const endpoint = 'https://cn-api.sg.testnet.t3n.terminal3.io/status';
export async function preflight(argv, {manifest=readTrustedManifest, transport=createAttestedTlsFetch}={}) {
  const report = {endpoint, timestamp_utc:new Date().toISOString(), credentials_sent:false,
    protected_invocations:0, tls_key_attestation_verified:false, cluster_membership_verified:false,
    source:manifest===readTrustedManifest && transport===createAttestedTlsFetch ? 'official-sdk' : 'controlled'};
  const floor = Number(argv[1]);
  if (argv.length!==2 || argv[0]!=='--allow-public-read' || !/^[1-9][0-9]*$/.test(argv[1])
      || !Number.isSafeInteger(floor) || floor<1795750395) return {...report, stage:'invalid_floor_or_permission'};
  try {
    const anchor = await manifest(floor);
    if (anchor.unsafe_trust_server===true || !Number.isSafeInteger(anchor.source?.manifest_version)
        || anchor.source.manifest_version<floor || !Array.isArray(anchor.rtmr1_allowlist)
        || !anchor.rtmr1_allowlist.length) return {...report,stage:'manifest_rejected'};
    report.manifest_version=anchor.source.manifest_version;
    const get = transport({trustAnchor:anchor,timeoutMs:5000});
    const response = await get(endpoint, {method:'GET',redirect:'manual',signal:AbortSignal.timeout(8000)});
    // An HTTP error on the public status read cannot enable any downstream action.
    void response.body?.cancel().catch(()=>{});
    if (response.status!==200) return {...report,stage:'status_unavailable'};
    return {...report,stage:'status_read',tls_key_attestation_verified:report.source==='official-sdk'};
  } catch {
    return {...report,stage:report.manifest_version ? 'attested_read_failed' : 'manifest_unavailable'};
  }
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  const report=await preflight(process.argv.slice(2));
  console.log(JSON.stringify(report));
  process.exitCode=report.tls_key_attestation_verified ? 0 : 1;
}
