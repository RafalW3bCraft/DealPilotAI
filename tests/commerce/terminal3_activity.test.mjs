import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash, createHmac} from 'node:crypto';
import {reviewActivity} from '../../integrations/terminal3/activity_review.mjs';

const did = n => 'did:t3n:' + n.repeat(40);
const actor = did('1'), org = did('2'), owner = did('3'), reviewer = did('4');
const key = Buffer.alloc(32, 19);
const contract = 'z:' + org.slice(8) + ':procurement';
const settings = {actor, org, reviewer, contract, start:100, end:200};
const entry = {actor, org, contract, on_behalf_of:owner, seq_no:14, timestamp_ms:123456,
  caller_type:'agent', outcome:'success', function:'check', hash:'d'.repeat(64)};
const evidence = {activity_digest:createHash('sha256').update(entry.hash).digest('hex'),
  subject_hmac:createHmac('sha256',key).update(owner).digest('hex'),executed_at:123};
const page = (rows, next_seq=null) => ({entries:rows,next_seq});
function fixture(pages) {
  const calls = [];
  const client = {isAuthenticated:()=>true, getSessionId:()=>({value:'pinned'}),
    getDid:()=>({value:reviewer}), getActivityLog: async opts => {
      calls.push({...opts});
      return pages.shift();
    }};
  return {client,calls};
}

test('pinned SDK method exists and a scoped review walks empty pages to completion', async () => {
  const {client,calls}=fixture([page([],22),page([entry],7),page([])]);
  const result=await reviewActivity(client,settings,key,[evidence]);
  assert.deepEqual(result,{matched_checks:1, publishable:false, credits_verified:false});
  assert.deepEqual(calls.map(x=>x.before_seq),[undefined,22,7]);
  for(const call of calls) assert.deepEqual({...call,before_seq:undefined},
    {from_ms:100000,to_ms:199999,limit:200,caller_type:'agent',outcome:'success',
      did:actor,contract,function:'check',before_seq:undefined});
  assert.equal(key[0],19);
});

for (const [field,value] of Object.entries({actor:owner,org:reviewer,on_behalf_of:actor,
  contract:contract+'-extra',function:'check-extra',caller_type:'human',outcome:'denied',
  timestamp_ms:200000,seq_no:-1,hash:'x'.repeat(64),origin:'node-started'})) {
  test('reject a mismatch in '+field, async () => {
    const {client}=fixture([page([{...entry,[field]:value}])]);
    await assert.rejects(reviewActivity(client,settings,key,[evidence]),/^Error: Activity review unavailable$/);
  });
}
test('unrelated entries cannot count toward the supplied matches',async () => {
  const other={...entry,seq_no:12,hash:'e'.repeat(64),on_behalf_of:did('9')};
  const {client}=fixture([page([entry,other])]);
  assert.equal((await reviewActivity(client,settings,key,[evidence])).matched_checks,1);
});
test('incomplete reports, replayed proofs, wrong owners and changed seconds fail closed', async () => {
  for (const pages of [[page([])],[page([],19),page([],19)],[page([entry],14)],
    [page([entry,{...entry,seq_no:13}])],[page([{...entry,on_behalf_of:did('5')}])],
    [page([{...entry,timestamp_ms:124000}])],[page([entry],12),page([{...entry,seq_no:13}])]]) {
    await assert.rejects(reviewActivity(fixture(pages).client,settings,key,[evidence]),/review unavailable/);
  }
});
test('no disclosure when a session changes in flight, records conflict or private inputs are invalid',async () => {
  const {client,calls}=fixture([page([entry])]);
  for(const rows of [[],[evidence,evidence],[{...evidence,executed_at:200}],[{...evidence,subject_hmac:owner}]])
    await assert.rejects(reviewActivity(client,settings,key,rows));
  await assert.rejects(reviewActivity(client,settings,Buffer.alloc(8),[evidence]));
  await assert.rejects(reviewActivity(client,{...settings,contract:'*'},key,[evidence]));
  await assert.rejects(reviewActivity(client,{...settings,reviewer:owner},key,[evidence]));
  assert.equal(calls.length,0);
  client.getActivityLog=async()=>{client.getSessionId=()=>({value:'replaced'});return page([entry]);};
  await assert.rejects(reviewActivity(client,settings,key,[evidence]),/review unavailable/);
});
test('redact SDK exceptions and enforce a page limit even when all pages are empty',async () => {
  const {client}=fixture([]);
  client.getActivityLog=async()=>{throw Error('sensitive provider payload');};
  await assert.rejects(reviewActivity(client,settings,key,[evidence]),/^Error: Activity review unavailable$/);
  let count=0;
  client.getActivityLog=async()=>page([],10000- ++count);
  await assert.rejects(reviewActivity(client,settings,key,[evidence]));
  assert.equal(count,50);
});

test('SDK cursor is inclusive, distinct from the previous page, and filters repeat',async () => {
  const second={...entry,seq_no:8,hash:'e'.repeat(64),timestamp_ms:199999};
  const secondClaim={...evidence,activity_digest:createHash('sha256').update(second.hash).digest('hex'),executed_at:199};
  const {client}=fixture([page([entry],8),page([second])]);
  const result=await reviewActivity(client,settings,key,[evidence,secondClaim]);
  assert.equal(result.matched_checks,2);
  assert.ok(Object.isFrozen(result));
});

test('no result on a deadline or a late session loss, even after an earlier match',async t => {
  t.mock.timers.enable({apis:['setTimeout']});
  const {client}=fixture([]);
  let calls=0;
  client.getActivityLog=async()=> ++calls === 1 ? page([entry],10) : new Promise(()=>{});
  const reading=reviewActivity(client,settings,key,[evidence]);
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(calls,2);
  t.mock.timers.tick(30001);
  await assert.rejects(reading,/review unavailable/);
  client.isAuthenticated=()=>false;
  await assert.rejects(reviewActivity(client,settings,key,[evidence]),/review unavailable/);
  assert.equal(calls,2);
});
