'use strict';
document.querySelectorAll('.community-form').forEach(form => {
  form.addEventListener('submit',event => {event.preventDefault();platformWork(form,() =>
    platformPost(form.dataset.endpoint,Object.fromEntries(new FormData(form))));});
});
document.querySelectorAll('.community-action').forEach(button => {
  button.addEventListener('click',async () => {
    button.disabled=true;const output=document.getElementById('community-status');
    try {await platformPost(button.dataset.endpoint,{});output.textContent='Updated. Reload to see the latest discussion.';}
    catch(error) {output.textContent=error.message;}
    finally {button.disabled=false;}
  });
});
document.querySelectorAll('.moderation-form').forEach(form => {
  form.addEventListener('submit',event => {event.preventDefault();platformWork(form,() =>
    platformPost(form.dataset.endpoint,{hidden:form.dataset.hidden==='true',reason:form.elements.reason.value}));});
});
document.querySelectorAll('.support-open').forEach(button => {
  const key=crypto.randomUUID();
  button.addEventListener('click',async () => {
    button.disabled=true;const output=document.getElementById('support-open-status');
    try {const data={request_key:key};if(button.dataset.sku)data.product_sku=button.dataset.sku;
      const result=await platformPost(button.dataset.endpoint,data);
      window.location.assign('/messenger?conversation='+encodeURIComponent(result.id));}
    catch(error) {output.textContent=error.message;button.disabled=false;}
  });
});
const conversation=document.getElementById('support-conversation');
if (conversation) {
  const identifier=encodeURIComponent(conversation.dataset.id);
  const output=document.getElementById('support-status');
  const list=document.getElementById('support-messages');
  let cursor=0,delay=5000,timer=null,inflight=false;
  const seen=new Set();
  async function poll() {
    if (document.hidden || inflight) return;
    inflight=true;
    try {
      const response=await fetch('/api/support/'+identifier+'/messages?after='+cursor,{credentials:'same-origin',cache:'no-store'});
      if (!response.ok) throw new Error(response.status===401?'Your session expired. Sign in again.':'Messages are unavailable. Retrying shortly.');
      const body=await response.json();
      for (const message of body.messages) {
        if (seen.has(message.id)) continue;
        seen.add(message.id);cursor=Math.max(cursor,message.id);
        const article=document.createElement('article');article.className='dp-card';
        const heading=document.createElement('strong');heading.textContent=message.mine?'You':message.sender;
        const text=document.createElement('p');text.className='dp-message-text';text.textContent=message.text;
        article.append(heading,text);list.append(article);
        if (!message.mine) {
          const report=document.createElement('button');report.type='button';report.className='dp-btn dp-btn-secondary';report.textContent='Report this message';
          report.addEventListener('click',async () => {
            report.disabled=true;
            try {await platformPost('/api/support/'+identifier+'/report',{message_id:message.id,reason:'Participant requested review'});
              output.textContent='This message has been shared with the platform owner for review.';}
            catch(error) {output.textContent=error.message;report.disabled=false;}
          });article.append(report);
        }
      }
      if (cursor) await platformPost('/api/support/'+identifier+'/read',{message_id:cursor});
      output.textContent=cursor?'':'No messages yet.';delay=5000;
    } catch(error) {output.textContent=error.message;delay=Math.min(delay*2,60000);}
    finally {inflight=false;timer=setTimeout(poll,delay);}
  }
  document.addEventListener('visibilitychange',() => {clearTimeout(timer);if (!document.hidden) poll();});
  poll();
  const form=document.getElementById('support-message-form');
  if (form) {
    let pending=null;
    form.addEventListener('submit',async event => {
      event.preventDefault();const button=form.querySelector('button');button.disabled=true;
      const text=form.elements.text.value;
      if (!pending || pending.text!==text) pending={client_key:crypto.randomUUID(),text:text};
      try {await platformPost('/api/support/'+identifier+'/messages',pending);pending=null;form.reset();clearTimeout(timer);await poll();}
      catch(error) {output.textContent=error.message;}
      finally {button.disabled=false;}
    });
  }
  const close=document.getElementById('support-close');
  if (close) close.addEventListener('click',async () => {
    close.disabled=true;
    try {await platformPost('/api/support/'+identifier+'/close',{});window.location.reload();}
    catch(error) {output.textContent=error.message;close.disabled=false;}
  });
}
