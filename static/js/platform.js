'use strict';
document.querySelectorAll('.goods-order-prepare').forEach(form => form.addEventListener('submit', event => {
  event.preventDefault();
  if(!form.elements.consent.checked) return;
  platformWork(form, async () => {
    const order=await platformPost(form.dataset.endpoint,{consent:true});
    window.location.assign('/goods-orders/' + encodeURIComponent(order.id));
  });
}));
document.querySelectorAll('.goods-order-action').forEach(form => form.addEventListener('submit', event => {
  event.preventDefault();
  const payment=['dispatch','capture'].includes(form.dataset.action);
  if(payment && !form.elements.consent.checked) return;
  platformWork(form, async () => {
    await platformPost(form.dataset.endpoint, payment ? {consent:true} : {});
    window.location.reload();
  });
}));
document.querySelectorAll('.goods-fulfillment-form').forEach(form => form.addEventListener('submit', event => {
  event.preventDefault();
  platformWork(form, async () => {
    await platformPost(form.dataset.endpoint,{state:form.elements.state.value,
      version:Number(form.dataset.version),reason:form.elements.reason.value});
    window.location.reload();
  });
}));
document.querySelectorAll('time[data-unix-seconds]').forEach(element => {
  const date = new Date(Number(element.dataset.unixSeconds) * 1000);
  if (!Number.isNaN(date.getTime())) {element.dateTime=date.toISOString();element.textContent=date.toLocaleString();}
});
document.querySelectorAll('.goods-quote-form').forEach(form => {
  let previousQuantity = null;
  let key = null;
  form.addEventListener('submit', event => {
    event.preventDefault();
    const quantity=Number(form.elements.quantity.value);
    if (quantity !== previousQuantity) {key=crypto.randomUUID();previousQuantity=quantity;}
    platformWork(form, async () => {
      const quote=await platformPost(form.dataset.endpoint,{sku:form.dataset.sku,quantity,request_key:key});
      window.location.assign('/reservations/' + encodeURIComponent(quote.id));
    });
  });
});
for (const [selector, body] of [['.goods-hold-form', {consent:true}], ['.goods-cancel-form', {}]]) {
  document.querySelectorAll(selector).forEach(form => form.addEventListener('submit', event => {
    event.preventDefault();
    platformWork(form, async () => {await platformPost(form.dataset.endpoint,body);window.location.reload();});
  }));
}
async function platformPost(endpoint, data) {
  const csrf = await fetch('/api/csrf', {credentials:'same-origin', cache:'no-store'});
  if (!csrf.ok) throw new Error('Could not verify your session. Reload and try again.');
  const token = await csrf.json();
  const response = await fetch(endpoint, {method:'POST', credentials:'same-origin',
    headers:{'Content-Type':'application/json', 'X-CSRF-Token':token.csrf_token}, body:JSON.stringify(data)});
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || 'Request failed. Please try again.');
  return body;
}
async function platformWork(form, work) {
  const status = form.querySelector('[role="status"]');
  const buttons = Array.from(form.querySelectorAll('button'));
  buttons.forEach(button => {button.disabled=true;});
  if (status) status.textContent='Saving…';
  try { await work(); if (status) status.textContent='Saved. Reload this page to see the latest state.'; }
  catch (error) { if (status) status.textContent=error.message; }
  finally {buttons.forEach(button => {button.disabled=false;});}
}
document.querySelectorAll('.platform-json-form').forEach(form => {
  form.addEventListener('submit', event => {event.preventDefault();
    platformWork(form, () => platformPost(form.dataset.endpoint, Object.fromEntries(new FormData(form))));});
});
const productForm = document.getElementById('platform-product-form');
if (productForm) {
  const kind = productForm.elements.offering_type;
  const syncOfferingFields = () => {
    productForm.querySelectorAll('[data-offering-fields]').forEach(group => {
      const selected = group.dataset.offeringFields === kind.value;
      group.hidden = !selected;
      group.disabled = !selected;
    });
  };
  kind.addEventListener('change', syncOfferingFields);
  syncOfferingFields();
}
if (productForm) productForm.addEventListener('submit', event => {event.preventDefault();
  platformWork(productForm, async () => {
    const data=Object.fromEntries(new FormData(productForm));
    data.stock=Number(data.stock ?? '0'); data.version=1; data.active=productForm.elements.active.checked;
    data.accepting_orders=productForm.elements.accepting_orders.checked;
    await platformPost(productForm.dataset.endpoint, {product:data});
  });
});
document.querySelectorAll('.service-request-form').forEach(form => {
  const key=crypto.randomUUID();
  form.addEventListener('submit',event => {event.preventDefault();platformWork(form,async () => {
    await platformPost(form.dataset.endpoint,{request_key:key,requirements:form.elements.requirements.value});
  });});
});
document.querySelectorAll('.service-state-form').forEach(form => {
  form.addEventListener('submit',event => {event.preventDefault();platformWork(form,() =>
    platformPost(form.dataset.endpoint,{state:form.elements.state.value,version:Number(form.dataset.version)}));});
});
document.querySelectorAll('.product-edit-form').forEach(form => {
  form.addEventListener('submit',event => {event.preventDefault();platformWork(form,() => {
    const product=JSON.parse(form.dataset.product);
    Object.assign(product,Object.fromEntries(new FormData(form)));
    product.active=form.elements.active.checked;
    if(form.elements.accepting_orders)product.accepting_orders=form.elements.accepting_orders.checked;
    return platformPost(form.dataset.endpoint,{products:[product]});
  });});
});
document.querySelectorAll('.stock-adjust-form').forEach(form => {
  form.addEventListener('submit',event => {event.preventDefault();platformWork(form,() =>
    platformPost(form.dataset.endpoint,{delta:Number(form.elements.delta.value),reason:form.elements.reason.value,
      version:Number(form.dataset.version)}));});
});
const importForm = document.getElementById('platform-import-form');
if (importForm) {
  let preview=null;
  const confirm=document.getElementById('platform-import-confirm');
  importForm.elements.csv.addEventListener('change', () => {preview=null;confirm.hidden=true;});
  importForm.addEventListener('submit', event => {event.preventDefault(); preview=null;confirm.hidden=true;
    platformWork(importForm, async () => {
      const file=importForm.elements.csv.files[0];
      if (!file || file.size>1024*1024) throw new Error('Choose a CSV file of at most 1 MiB.');
      const result=await platformPost(importForm.dataset.preview,{csv:await file.text()});
      preview=result.products; document.getElementById('platform-import-preview').textContent=JSON.stringify(preview,null,2);
      confirm.hidden=false;
    });
  });
  confirm.addEventListener('click', () => platformWork(importForm, async () => {
    if (!preview) throw new Error('Validate the file first.');
    await platformPost(importForm.dataset.endpoint,{products:preview});preview=null;confirm.hidden=true;
  }));
}
const aiForm=document.getElementById('store-ai-form');
if (aiForm) aiForm.addEventListener('submit', async event => {
  event.preventDefault(); const output=document.getElementById('store-ai-result');
  const button=aiForm.querySelector('button'); button.disabled=true;output.textContent='Checking the merchant catalog…';
  try {
    const result=await platformPost(aiForm.dataset.endpoint,{query:aiForm.elements.query.value});
    output.replaceChildren();
    for (const item of result.items || []) {const paragraph=document.createElement('p');
      paragraph.textContent=item.sku+' · '+item.currency+' '+item.price+' · '+item.reason;output.append(paragraph);}
    const detail=document.createElement('p');detail.textContent=result.tradeoffs || 'No matching offerings. Try a different description.';output.append(detail);
  } catch(error) {output.textContent=error.message;}
  finally {button.disabled=false;}
});

const privateChoice = document.getElementById('t3-choice');
if (privateChoice) {
  const button = privateChoice.querySelector('button');
  const status = privateChoice.querySelector('[role="status"]');
  privateChoice.addEventListener('submit', async event => {
    event.preventDefault();
    if (button.disabled) return;
    const review = privateChoice.dataset.review;
    const body = review ? {review, consent: privateChoice.elements.consent.checked} : {};
    button.disabled = true;
    status.textContent = 'Saving your choice…';
    try {
      const result = await platformPost(privateChoice.dataset.endpoint, body);
      if (result.consent !== (review ? 'recorded' : 'withdrawn') || result.invocation_authorized !== false) {
        throw new Error('Unexpected response');
      }
      window.location.reload();
    } catch {
      status.textContent = 'We could not confirm the change. Reload this page to check your choice before trying again.';
    }
  });
  button.disabled = false;
}
