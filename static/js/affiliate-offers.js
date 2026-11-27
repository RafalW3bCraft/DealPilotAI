// A page left open must not keep displaying an expired provider price.
// This never calls a provider, runs inference or changes a payment state.
function expireOffers() {
  let removed = false;
  document.querySelectorAll('[data-offer-expires]').forEach(card => {
    const expires = Number(card.dataset.offerExpires);
    if (!Number.isSafeInteger(expires) || expires * 1000 <= Date.now()) {
      card.remove();
      removed = true;
    }
  });
  if (removed && !document.querySelector('[data-offer-expires]')) {
    document.getElementById('affiliate-expired-message').hidden = false;
  }
}
expireOffers();
setInterval(expireOffers, 1000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) expireOffers(); });
