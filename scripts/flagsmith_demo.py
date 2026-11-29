#!/usr/bin/env python3
"""Record one additional synthetic browser walkthrough; never forces a variant."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import shutil
import time

from playwright.sync_api import sync_playwright


def prepare_artifacts(output):
    """Preserve existing recordings/evidence and describe the real container."""
    if output.suffix.lower() != '.webm':
        raise ValueError('The browser records webm; choose a .webm output')
    evidence = output.parent / 'evidence' / (output.stem + '-browser.json')
    if any(path.exists() or path.is_symlink() for path in (output, evidence)):
        raise ValueError('Recording or evidence already exists; preserved')
    evidence.parent.mkdir(parents=True, exist_ok=True)
    return evidence


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    try:
        evidence = prepare_artifacts(args.output)
    except ValueError as error:
        parser.error(str(error))
    private=Path(__file__).resolve().parents[1]/'flagsmith/private/demo-video'
    private.mkdir(mode=0o700,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        context=browser.new_context(viewport={'width':1280,'height':900},record_video_dir=str(private),
                                   record_video_size={'width':1280,'height':900})
        page=context.new_page();page.set_default_timeout(15000)
        page.goto('http://127.0.0.1:5058/shop')
        page.wait_for_timeout(3000)
        page.locator('#dp-ai-query').fill('desk lamp')
        page.locator('#dp-ai-budget').fill('30.00')
        with page.expect_response(lambda r:r.url.endswith('/api/ai/recommend')) as rec:
            with page.expect_response(lambda r:r.url.endswith('/api/shop/experiment/exposure')) as ack:
                page.locator('#dp-ai-form button[type=submit]').click()
        data=rec.value.json();assert data['experiment']['enrolled']
        assert ack.value.json()['status']=='submitted_to_sdk'
        page.wait_for_timeout(5000)
        page.locator('#dp-ai-results button').first.click()
        with page.expect_response(lambda r:r.url.endswith('/cart/quote')) as quote:
            page.locator('#dp-quote-form button[type=submit]').click()
        assert quote.value.status==200
        page.wait_for_url('**/cart?quote_id=*')
        page.locator('.dp-order-summary').wait_for(state='visible')
        assert data['items'][0]['sku'] in page.locator('.dp-cart-item-sku').all_text_contents()
        artifact={'synthetic':True,'purpose':'one additional recorded walkthrough, always quote independent of variant',
                  'observed_at_utc':datetime.now(UTC).isoformat(),'variant':data['experiment']['variant'],
                  'exposures':1,'quote_conversions':1,'payments':0,'report_included':False}
        with evidence.open('x') as file:
            file.write(json.dumps(artifact,indent=2)+'\n')
        print('DEMO_QUOTE_CREATED_WAITING_FOR_REPORT',flush=True)
        deadline=time.monotonic()+240
        while not args.report.exists() and time.monotonic()<deadline:time.sleep(1)
        if not args.report.exists():raise RuntimeError('Report was not ready within four minutes; no video completion claimed')
        page.goto(args.report.resolve().as_uri())
        page.wait_for_timeout(15000)
        page.mouse.wheel(0,600);page.wait_for_timeout(8000)
        video=page.video;context.close()
        args.output.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(video.path(),args.output)
        browser.close()
        artifact['report_included']=True
        evidence.write_text(json.dumps(artifact,indent=2)+'\n')
        print('Actual browser recording saved:',args.output,flush=True)


if __name__=='__main__':main()
