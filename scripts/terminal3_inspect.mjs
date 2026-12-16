#!/usr/bin/env node
/** Explicit internal read-only T3 SDK command; no automatic .env loading. */
import { readFile,open } from 'node:fs/promises';
import { existsSync,realpathSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath,pathToFileURL } from 'node:url';
import path from 'node:path';
import { ReadOnlyT3Boundary } from '../integrations/terminal3/sdk_boundary.mjs';
import { createConfidentialTransport } from '../integrations/terminal3/confidential_transport.mjs';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');

// A downloaded archive may itself be inside an unrelated checkout. Never
// attribute those source bytes to the parent repository or an inherited index.
export function sourceHistory(root=ROOT) {
  const unknown={commit:null,tracked_changes:null,untracked_runtime_paths:null};
  if (!existsSync(path.join(root,'.git'))) return unknown;
  const git=(...args)=>execFileSync('git',args,{
    cwd:root,encoding:'utf8',stdio:['ignore','pipe','ignore'],
    env:{PATH:process.env.PATH,GIT_TERMINAL_PROMPT:'0'},
  });
  try {
    if (realpathSync(git('rev-parse','--show-toplevel').trim())!==realpathSync(root)) return unknown;
    const commit=git('rev-parse','--verify','HEAD').trim();
    const tracked_changes=!!git('diff','--no-ext-diff','--name-only',commit,'--').trim();
    const untracked_runtime_paths=git('ls-files','-z','--others','--exclude-standard','--',
      'integrations/terminal3','scripts/terminal3_inspect.mjs').split('\0').filter(Boolean);
    return {commit,tracked_changes,untracked_runtime_paths};
  } catch {
    return unknown;
  }
}

export async function main(argv=process.argv.slice(2), env=process.env, factory=null) {
  if(argv.length===1 && argv[0]==='--help') {
    console.log('Usage: node scripts/terminal3_inspect.mjs identity|inspect --policy PRIVATE_JSON --output NEW_PRIVATE_JSON --allow-remote');
    console.log('Requires T3N_AGENT_API_KEY and a persisted T3N_MIN_MANIFEST_VERSION. Official Node TLS attestation is mandatory; no plain fallback. Read-only; no invocation, grants or funds.');
    return 0;
  }
  let output;
  try {
    const [command,...options]=argv;
    if(!['identity','inspect'].includes(command)) throw Error('arguments');
    const values={};
    for(let i=0;i<options.length;i++) {
      const key=options[i];
      if(Object.hasOwn(values,key)) throw Error('duplicate argument');
      if(key==='--allow-remote') values[key]=true;
      else if(['--policy','--output'].includes(key) && options[i+1] && !options[i+1].startsWith('--')) values[key]=options[++i];
      else throw Error('arguments');
    }
    if(!values['--policy'] || !values['--output'] || !values['--allow-remote']) throw Error('arguments');
    const handle=await open(values['--policy'],'r');
    let bytes;
    try {
      const buffer=Buffer.alloc(16385);
      const result=await handle.read(buffer,0,buffer.length,0);
      if(result.bytesRead>16384) throw Error('policy size');
      bytes=buffer.subarray(0,result.bytesRead);
    } finally {await handle.close();}
    const policy=JSON.parse(bytes.toString('utf8'));
    const config={apiKey:env.T3N_AGENT_API_KEY,policy};
    const client=factory ? await factory(config) : new ReadOnlyT3Boundary(config,{
      fetchImpl:await createConfidentialTransport({minimumManifestVersion:Number(env.T3N_MIN_MANIFEST_VERSION)})});
    // Fail before any credentialed read if the output cannot be reserved privately.
    output=await open(values['--output'],'wx',0o600);
    const history=sourceHistory();
    const source_files=[];
    for(const file of ['integrations/terminal3/sdk_boundary.mjs','integrations/terminal3/confidential_transport.mjs','integrations/terminal3/manifest_fetch.mjs','integrations/terminal3/manifest_loader.mjs','integrations/terminal3/manifest_worker.mjs','integrations/terminal3/package-lock.json','scripts/terminal3_inspect.mjs']) {
      source_files.push({path:file,sha256:sha(await readFile(path.join(ROOT,file)))});
    }
    const result=await client[command==='identity'?'identity':'inspect']();
    const record={command,timestamp_utc:new Date().toISOString(),
      source:{...history,source_files},
      policy_file_sha256:sha(bytes),result,remote_contract_executed:false,funds_moved:false};
    await output.writeFile(JSON.stringify(record,null,2)+'\n');
    return 0;
  } catch {
    // No response, credential, manifest, raw exception or private path enters logs.
    console.error('Terminal 3 inspection did not complete. Check the private configuration, credential and access gates.');
    return 1;
  } finally { if(output) await output.close(); }
}

if(process.argv[1] && import.meta.url===pathToFileURL(path.resolve(process.argv[1])).href) {
  process.exitCode=await main();
}
