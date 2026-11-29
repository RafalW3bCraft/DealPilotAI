#!/usr/bin/env python3
"""Bounded synthetic browser traffic through real app + local Flagsmith.

The quote decision is fixed before reading assignment. This proves integration,
not human preference or real commercial uplift. Never calls payment endpoints.
"""
import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import time
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url',default='http://127.0.0.1:5058')
    parser.add_argument('--sessions',type=int,default=200)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--record-last',type=Path)
    parser.add_argument('--wait-report',type=Path)
    parser.add_argument('--private-errors',type=Path,default=Path('flagsmith/private/traffic-errors.log'))
    args=parser.parse_args()
    origin=urlsplit(args.url)
    if origin.scheme!='http' or origin.hostname not in {'127.0.0.1','localhost'} or origin.path not in ('','/'):
        parser.error('Synthetic traffic is restricted to loopback evaluation')
    if not 1<=args.sessions<=300:parser.error('Sessions must be1..300')
    if args.output.exists():parser.error('Output already exists; preserve previous run evidence')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    counts=Counter();records=[];started=datetime.now(UTC).isoformat()
    def save(error=None):
        args.output.write_text(json.dumps({'synthetic':True,'started_at_utc':started,
            'observed_at_utc':datetime.now(UTC).isoformat(),'application_origin':args.url,
            'scenario':'Every identity requests desk lamp with30USD budget. Quote action selected before assignment by SHA256(toggle-wars-neutral-v1:index) firstbyte<140.',
            'limits':'Rendered DOM exposure, not proof of attention. Deterministic catalog ranking; synthetic goods; no payments.',
            'requested_sessions':args.sessions,'completed_sessions':len(records),
            'counts':dict(counts),'sessions':records,'error':error},indent=2)+'\n')
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        try:
            for i in range(args.sessions):
                will_quote=hashlib.sha256(f'toggle-wars-neutral-v1:{i}'.encode()).digest()[0]<140
                options={'viewport':{'width':375 if i%5==0 else 1280,'height':900}}
                recording=args.record_last and i==args.sessions-1
                if recording:options['record_video_dir']=str(args.record_last)
                context=browser.new_context(**options)
                page=context.new_page();page.set_default_timeout(15000)
                try:
                    page.goto(args.url+'/shop')
                    page.locator('#dp-ai-query').fill('desk lamp')
                    page.locator('#dp-ai-budget').fill('30.00')
                    with page.expect_response(lambda r:r.url.endswith('/api/ai/recommend')) as rec:
                        with page.expect_response(lambda r:r.url.endswith('/api/shop/experiment/exposure')) as ack:
                            page.locator('#dp-ai-form button[type=submit]').click()
                    response=rec.value.json();exposure=ack.value.json()
                    assert rec.value.status==200 and response['experiment']['enrolled'] is True
                    variant=response['experiment']['variant']
                    assert variant in {'control','transparent_budget'}
                    assert ack.value.status==200 and exposure['status']=='submitted_to_sdk'
                    count=page.locator('#dp-ai-results .dp-ai-card').count()
                    assert count>0
                    if variant=='transparent_budget':assert page.locator('#dp-ai-results .dp-budget-breakdown').is_visible()
                    else:assert page.locator('#dp-ai-results .dp-budget-breakdown').count()==0
                    if counts[variant+'_exposures']==0:
                        page.screenshot(path=str(args.output.parent/(args.output.stem+'-'+variant+'.png')),full_page=True)
                    if recording:page.wait_for_timeout(2000)
                    quote_created=False
                    if will_quote:
                        page.locator('#dp-ai-results button').first.click()
                        with page.expect_response(lambda r:r.url.endswith('/cart/quote')) as quote:
                            page.locator('#dp-quote-form button[type=submit]').click()
                        assert quote.value.status==200
                        # The application immediately navigates after fetch. CDP
                        # can evict the old response body; validate the actual
                        # owner-scoped cart document instead of rereading it.
                        page.wait_for_url('**/cart?quote_id=*')
                        page.locator('.dp-order-summary').wait_for(state='visible')
                        assert response['items'][0]['sku'] in page.locator('.dp-cart-item-sku').all_text_contents()
                        quote_created=True
                    counts[variant+'_exposures']+=1
                    counts[variant+'_conversions']+=int(quote_created)
                    records.append({'index':i,'variant':variant,'quote_created':quote_created})
                    save()
                    if (i+1)%20==0:print('Verified browser sessions:',i+1,flush=True)
                    if recording and args.wait_report:
                        print('TRAFFIC_COMPLETE_WAITING_FOR_RESULTS_REPORT',flush=True)
                        deadline=time.monotonic()+240
                        while not args.wait_report.exists() and time.monotonic()<deadline:time.sleep(1)
                        if args.wait_report.exists():
                            page.goto(args.wait_report.resolve().as_uri());page.wait_for_timeout(12000)
                except Exception as error:
                    # No tokens, cookies, raw requests, provider bodies or IDs in public evidence.
                    fd=os.open(args.private_errors,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
                    with os.fdopen(fd,'a') as file:
                        os.fchmod(file.fileno(),0o600)
                        file.write(f'Session{i}: {type(error).__name__}: {error}\n')
                    save(type(error).__name__)
                    raise RuntimeError(f'Browser session{i} failed ({type(error).__name__}); stopped without retry') from None
                finally:
                    context.close()
        finally:browser.close()
    print('Synthetic browser run complete:',json.dumps(dict(counts)),flush=True)


if __name__=='__main__':main()
