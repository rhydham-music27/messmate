(function(){
  function getCookie(name){
    if (typeof document === 'undefined') return undefined;
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(';').shift();
    return undefined;
  }
  function getCsrfToken(){
    // Prefer cookie set by Django's CsrfViewMiddleware
    let token = getCookie('csrftoken');
    if (!token){
      // Fallback: look for hidden input rendered by {% csrf_token %}
      const el = document.querySelector('input[name="csrfmiddlewaretoken"]');
      if (el && el.value) token = el.value;
    }
    return token;
  }
  function csrfHeaders(){
    const headers = {'X-Requested-With': 'XMLHttpRequest'};
    const token = getCsrfToken();
    if (token && (token.length === 32 || token.length === 64)){
      headers['X-CSRFToken'] = token;
    }
    return headers;
  }
  window.getCsrfToken = getCsrfToken;
  window.csrfHeaders = csrfHeaders;
  window.csrfToken = getCsrfToken();
  document.addEventListener('visibilitychange', ()=>{ if (!document.hidden) window.csrfToken = getCsrfToken(); });
  document.addEventListener('DOMContentLoaded', ()=>{ window.csrfToken = getCsrfToken(); });
})();

// Bootstrap components init and alerts auto-dismiss
document.addEventListener('DOMContentLoaded', function(){
  // Auto-dismiss alerts after 5 seconds
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(a => {
    setTimeout(()=>{
      if (a.classList.contains('show')) {
        const bsAlert = new bootstrap.Alert(a);
        bsAlert.close();
      }
    }, 5000);
  });
});

// Orders/Cart helpers
async function postJSON(url, data){
  const res = await fetch(url, {
    method: 'POST',
    headers: Object.assign({}, window.csrfHeaders ? window.csrfHeaders() : {}, {}),
    body: new URLSearchParams(data||{})
  });
  return res;
}

async function updateCartQuantity(itemId, qty){
  try{
    const res = await postJSON(`/orders/update/${itemId}/`, {quantity: qty});
    const data = await res.json();
    if(!res.ok || !data.ok) throw new Error('Failed');
    const subtotalEl = document.getElementById(`item-subtotal-${itemId}`);
    const totalEl = document.getElementById('cart-total');
    const subtotalWrap = document.getElementById('cart-subtotal');
    if(subtotalEl) subtotalEl.innerText = `₹${parseFloat(data.subtotal).toFixed(2)}`;
    if(totalEl) totalEl.innerText = `₹${parseFloat(data.total).toFixed(2)}`;
    if(subtotalWrap) subtotalWrap.innerText = `₹${parseFloat(data.total).toFixed(2)}`;
    updateCartCountBadge();
  }catch(e){ console.warn(e); alert('Unable to update cart.'); }
}

function incrementQuantity(itemId){
  const row = document.querySelector(`[data-item-id="${itemId}"]`);
  if(!row) return false;
  const input = row.querySelector('.quantity-input');
  input.value = Math.min(99, parseInt(input.value||1)+1);
  updateCartQuantity(itemId, input.value);
  return false;
}

function decrementQuantity(itemId){
  const row = document.querySelector(`[data-item-id="${itemId}"]`);
  if(!row) return false;
  const input = row.querySelector('.quantity-input');
  input.value = Math.max(1, parseInt(input.value||1)-1);
  updateCartQuantity(itemId, input.value);
  return false;
}

function confirmRemoveItem(itemId, name){
  return confirm(`Remove ${name} from cart?`);
}

function updateCartCountBadge(){
  // Simple update by summing inputs on cart page
  const badge = document.getElementById('cart-count');
  if(!badge) return;
  const inputs = document.querySelectorAll('.quantity-input');
  let total = 0; inputs.forEach(i=> total += parseInt(i.value||0));
  badge.textContent = String(total || 0);
}

function updateOrderStatusBadges(){
  document.querySelectorAll('.badge').forEach(b=>{
    const t = (b.textContent||'').trim().toUpperCase();
    b.classList.remove('badge-placed','badge-preparing','badge-ready','badge-out-for-delivery','badge-delivered','badge-cancelled');
    if(t==='PLACED') b.classList.add('badge-placed');
    else if(t==='PREPARING') b.classList.add('badge-preparing');
    else if(t==='READY') b.classList.add('badge-ready');
    else if(t==='OUT_FOR_DELIVERY') b.classList.add('badge-out-for-delivery');
    else if(t==='DELIVERED') b.classList.add('badge-delivered');
    else if(t==='CANCELLED') b.classList.add('badge-cancelled');
    // Tooltip title
    b.setAttribute('title', t.replaceAll('_',' '));
    // Simple change animation
    b.classList.add('fade-in');
    setTimeout(()=> b.classList.remove('fade-in'), 400);
  });
}

document.addEventListener('DOMContentLoaded', function(){
  updateOrderStatusBadges();
  updateCartCountBadge();
});

// Wallet/Payments helpers
function formatCurrency(amount){
  const n = Number(amount||0);
  return '₹' + n.toLocaleString('en-IN', {minimumFractionDigits:2, maximumFractionDigits:2});
}

function setupQuickAmountButtons(){
  const buttons = document.querySelectorAll('.quick-amount-btn');
  const input = document.querySelector('input[name="amount"]');
  if(!buttons.length || !input) return;
  buttons.forEach(btn=>{
    if(!btn.classList.contains('btn')) btn.classList.add('btn','btn-outline-secondary');
    btn.addEventListener('click', ()=>{
      buttons.forEach(b=>b.classList.remove('selected'));
      btn.classList.add('selected');
      input.value = parseFloat(btn.dataset.amount||0).toFixed(2);
      const evt = new Event('input');
      input.dispatchEvent(evt);
    });
  });
}

function checkWalletBalanceOnCheckout(){
  const warning = document.getElementById('wallet-warning');
  const submitBtn = document.querySelector('button[type="submit"]');
  const totalEl = document.querySelector('.checkout-summary strong:last-child');
  const total = totalEl ? parseFloat((totalEl.textContent||'').replace(/[^0-9.]/g,'')) : NaN;
  const balEl = document.querySelector('.wallet-balance-info strong');
  const balance = balEl ? parseFloat((balEl.textContent||'').replace(/[^0-9.]/g,'')) : NaN;
  function run(){
    const sel = document.querySelector('input[name="payment_method"]:checked');
    if(sel && sel.value === 'WALLET' && !isNaN(total) && !isNaN(balance)){
      const ok = balance >= total;
      if(warning) warning.style.display = ok ? 'none' : 'block';
      if(submitBtn) submitBtn.disabled = !ok;
    }else{
      if(warning) warning.style.display = 'none';
      if(submitBtn) submitBtn.disabled = false;
    }
  }
  document.querySelectorAll('input[name="payment_method"]').forEach(r=> r.addEventListener('change', run));
  run();
}

document.addEventListener('DOMContentLoaded', ()=>{
  setupQuickAmountButtons();
  checkWalletBalanceOnCheckout();
});

// Phase 6: Order Tracking / Status helpers
function requestNotificationPermission(){
  try{
    if(!('Notification' in window)) return;
    if(Notification.permission === 'default') Notification.requestPermission();
  }catch(e){/* noop */}
}

function setupOrderTracking(){
  const timeline = document.querySelector('.order-status-timeline');
  if(!timeline) return;
  const statusEl = document.querySelector('.current-status-text .badge') || document.querySelector('.badge');
  const status = (statusEl && statusEl.textContent || '').trim().toUpperCase();
  if(!status || status==='DELIVERED' || status==='CANCELLED') return;
  const note = document.createElement('div');
  note.className = 'text-muted small mb-2';
  let remain = 30;
  function tick(){ note.textContent = `Auto-refreshing in ${remain}s...`; remain--; if(remain<0){ window.location.reload(); } }
  const container = timeline.parentElement;
  if(container) container.insertBefore(note, timeline);
  tick();
  const iv = setInterval(tick, 1000);
  window.addEventListener('beforeunload', ()=> clearInterval(iv));
  try{
    const last = sessionStorage.getItem('mm_last_status');
    if(last && last!==status && 'Notification' in window && Notification.permission==='granted'){
      new Notification(`Your order status is now ${status.replaceAll('_',' ')}`);
    }
    sessionStorage.setItem('mm_last_status', status);
  }catch(e){/* ignore */}
}

function animateTimeline(){
  const steps = document.querySelectorAll('.timeline-step');
  if(!steps.length) return;
  steps.forEach((s,i)=>{
    s.style.opacity = '0';
    s.style.transform = 'translateY(8px)';
    setTimeout(()=>{ s.style.transition = 'all .4s'; s.style.opacity='1'; s.style.transform='none'; }, 60*i);
  });
}

function confirmStatusUpdate(newStatus){
  return confirm(`Are you sure you want to update order status to ${String(newStatus||'this value')}?`);
}

function confirmDeliveryAction(kind, orderNumber){
  if(kind==='start') return confirm(`Start delivery for order #${orderNumber}?`);
  if(kind==='complete') return confirm(`Confirm delivery completion for order #${orderNumber}?`);
  return true;
}

document.addEventListener('DOMContentLoaded', ()=>{
  requestNotificationPermission();
  setupOrderTracking();
  animateTimeline();
});

// Print Order helper (hide certain elements during print if needed)
function printOrder(){
  try{
    window.print();
  }catch(e){ console.warn(e); }
}

// Phase 7: Reviews & Ratings JS helpers
function renderStars(rating){
  const r = Math.max(0, Math.min(5, parseInt(rating||0)));
  return '★★★★★'.slice(0, r) + '☆☆☆☆☆'.slice(0, 5-r);
}

function updateStarDisplays(){
  document.querySelectorAll('.rating-stars').forEach(el=>{
    const r = parseInt(el.getAttribute('data-rating')||0);
    el.textContent = renderStars(r);
  });
}

function setupStarRating(){
  const wrap = document.querySelector('.star-rating-input');
  if(!wrap) return;
  const labels = Array.from(wrap.querySelectorAll('label'));
  const inputs = Array.from(wrap.querySelectorAll('input[type="radio"]'));
  const selected = document.getElementById('rating-selected');
  function highlight(value){
    labels.forEach((lab, idx)=>{
      const val = 5-idx; // because row-reverse
      lab.style.color = (val <= value) ? '#ffc107' : '#dee2e6';
    });
    if(selected) selected.textContent = value ? `${value} out of 5 stars` : '';
  }
  labels.forEach((lab, idx)=>{
    const val = 5-idx;
    lab.addEventListener('mouseenter', ()=> highlight(val));
    lab.addEventListener('click', ()=>{
      const input = wrap.querySelector(`#r${val}`);
      if(input){ input.checked = true; highlight(val); }
    });
  });
  wrap.addEventListener('mouseleave', ()=>{
    const checked = inputs.find(i=> i.checked);
    highlight(checked ? parseInt(checked.value) : 0);
  });
  const checked = inputs.find(i=> i.checked);
  highlight(checked ? parseInt(checked.value) : 0);
}

function setupCharacterCounter(){
  const ta = document.querySelector('textarea[name="comment"]');
  const ctr = document.querySelector('.character-counter');
  const submitBtn = document.querySelector('button[type="submit"]');
  if(!ta || !ctr) return;
  const max = parseInt(ctr.getAttribute('data-max')||'1000');
  function run(){
    const len = (ta.value||'').length;
    ctr.textContent = `${len}/${max} characters`;
    ctr.classList.remove('warning','error');
    if(len > max){ ctr.classList.add('error'); }
    else if(len > max - 100){ ctr.classList.add('warning'); }
    if(submitBtn){ submitBtn.disabled = len < 10 || len > max; }
  }
  ta.addEventListener('input', run);
  run();
}

function validateReviewForm(){
  const form = document.querySelector('form');
  if(!form) return true;
  const rating = form.querySelector('input[name="rating"]:checked');
  const comment = form.querySelector('textarea[name="comment"]');
  const isEdit = form.getAttribute('data-is-edit') === 'true';
  let ok = true;
  if(!rating){ alert('Please select a rating.'); ok = false; }
  const txt = (comment && comment.value || '').trim();
  if(txt.length < 10){ alert('Please write at least 10 characters.'); ok = false; }
  if(txt.length > 1000){ alert('Please keep your review under 1000 characters.'); ok = false; }
  if(ok && isEdit){ return confirm('Are you sure you want to update your review? This will replace your previous review.'); }
  return ok;
}

function setupOwnerResponseForm(){
  const area = document.querySelector('textarea[name="owner_response"]');
  if(!area) return;
  const max = 500;
  function run(){
    const len = (area.value||'').length;
    if(len < 10 || len > max){ area.setCustomValidity('Response must be between 10 and 500 characters.'); }
    else{ area.setCustomValidity(''); }
  }
  area.addEventListener('input', run);
  run();
}

function confirmReviewDelete(){
  return confirm('Are you sure you want to delete your review? This action cannot be undone.');
}

function animateRatingBars(){
  document.querySelectorAll('.rating-bar-fill-inner').forEach(el=>{
    const target = parseFloat(el.getAttribute('data-width')||'0');
    el.style.width = '0%';
    requestAnimationFrame(()=>{ el.style.width = `${Math.max(0, Math.min(100, target))}%`; });
  });
}

document.addEventListener('DOMContentLoaded', function(){
  updateStarDisplays();
  setupStarRating();
  setupCharacterCounter();
});

// Phase 8: UI/UX polish
function showLoading(){
  try{
    const overlay = document.getElementById('loadingOverlay');
    if(overlay){ overlay.style.display = 'flex'; }
  }catch(e){}
}

function hideLoading(){
  try{
    const overlay = document.getElementById('loadingOverlay');
    if(overlay){ overlay.style.display = 'none'; }
  }catch(e){}
}

function setButtonLoading(button, isLoading){
  if(!button) return;
  if(isLoading){
    button.classList.add('btn-loading');
    button.disabled = true;
    if(!button.querySelector('.loading-spinner')){
      const sp = document.createElement('span');
      sp.className = 'loading-spinner ms-2 align-middle';
      sp.style.width='18px'; sp.style.height='18px'; sp.style.borderWidth='2px';
      button.appendChild(sp);
    }
  }else{
    button.classList.remove('btn-loading');
    button.disabled = false;
    const sp = button.querySelector('.loading-spinner');
    if(sp) sp.remove();
  }
}

// Smooth scrolling and Back-to-top
function smoothScrollTo(el){ if(el && el.scrollIntoView){ el.scrollIntoView({behavior:'smooth', block:'start'}); } }
function setupBackToTop(){
  const btn = document.getElementById('backToTop');
  if(!btn) return;
  window.addEventListener('scroll', ()=>{
    btn.style.display = window.scrollY > 300 ? 'block' : 'none';
  });
  btn.addEventListener('click', ()=> window.scrollTo({top:0, behavior:'smooth'}));
}

// Form validation helpers
function validateEmail(v){ return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(v||'').trim()); }
function validatePhone(v){ return /^\+?[0-9\-\s]{10,15}$/.test(String(v||'').trim()); }
function validateForm(form){
  let ok = true;
  const required = form.querySelectorAll('[required]');
  required.forEach(f=>{
    const val = (f.value||'').trim();
    if(!val){ f.classList.add('is-invalid'); ok=false; }
    else{ f.classList.remove('is-invalid'); f.classList.add('is-valid'); }
    if(f.type==='email' && !validateEmail(val)){ f.classList.add('is-invalid'); ok=false; }
    if(f.name && f.name.toLowerCase().includes('phone') && !validatePhone(val)){ f.classList.add('is-invalid'); ok=false; }
  });
  return ok;
}
function setupFormValidation(){
  document.querySelectorAll('form').forEach(form=>{
    form.addEventListener('submit', (e)=>{
      showLoading();
      if(!validateForm(form)){
        e.preventDefault();
        hideLoading();
      }
    });
    form.querySelectorAll('input,textarea,select').forEach(inp=>{
      inp.addEventListener('blur', ()=> validateForm(form));
    });
  });
}

// Tooltips and Popovers
function initTooltips(){
  try{
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    [...tooltipTriggerList].map(el => new bootstrap.Tooltip(el));
  }catch(e){}
}
function initPopovers(){
  try{
    const triggerList = document.querySelectorAll('[data-bs-toggle="popover"]');
    [...triggerList].map(el => new bootstrap.Popover(el));
  }catch(e){}
}

// Lazy loading images
function lazyLoadImages(){
  const imgs = document.querySelectorAll('img[data-src]');
  if(!imgs.length) return;
  const io = new IntersectionObserver((entries)=>{
    entries.forEach(en=>{
      if(en.isIntersecting){
        const img = en.target; img.src = img.getAttribute('data-src'); img.removeAttribute('data-src'); io.unobserve(img);
      }
    });
  }, {rootMargin:'200px'});
  imgs.forEach(i=> io.observe(i));
}

// Accessibility helpers
function announceToScreenReader(message){
  let region = document.getElementById('sr-live');
  if(!region){ region = document.createElement('div'); region.id='sr-live'; region.className='sr-only'; region.setAttribute('aria-live','polite'); document.body.appendChild(region); }
  region.textContent=''; setTimeout(()=> region.textContent = message, 50);
}

// Global error handlers
function handleGlobalError(ev){ console.warn('GlobalError:', ev.message||ev); }
window.addEventListener('error', handleGlobalError);

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', ()=>{
  hideLoading();
  initTooltips();
  initPopovers();
  setupFormValidation();
  setupBackToTop();
  lazyLoadImages();
});
