/* =========================================================
   VERVE — shared cart, auth, navbar & UI behaviour.
   Interacts with Flask backend API for server-side cart & auth.
========================================================= */
const JWT_KEY = 'verve_jwt';
const CART_ID_KEY = 'verve_cart_id';

let currentCartState = {
  items: [],
  count: 0,
  subtotal: 0,
  shipping: 0,
  tax: 0,
  total: 0
};

function getAuthToken(){
  return localStorage.getItem(JWT_KEY) || '';
}

function getCartId(){
  return localStorage.getItem(CART_ID_KEY) || '';
}

function getApiHeaders(){
  const headers = { 'Content-Type': 'application/json' };
  const token = getAuthToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;
  const cartId = getCartId();
  if (cartId) headers['X-Cart-ID'] = cartId;
  return headers;
}

const Cart = {
  get(){
    return currentCartState.items.map(i => ({
      id: i.id,
      qty: i.qty,
      color: i.color || '',
      price: i.product?.price || 0,
      name: i.product?.name || '',
      image: i.product?.image || ''
    }));
  },
  totals(){
    return {
      subtotal: currentCartState.subtotal || 0,
      shipping: currentCartState.shipping || 0,
      tax: currentCartState.tax || 0,
      total: currentCartState.total || 0,
      count: currentCartState.count || 0
    };
  },
  async sync(){
    try {
      const res = await fetch('/api/cart', { headers: getApiHeaders() });
      if (res.ok){
        const data = await res.json();
        if (data.cart_id) localStorage.setItem(CART_ID_KEY, data.cart_id);
        currentCartState = data;
        renderCartUI();
      }
    } catch(e) {
      console.warn('Error syncing cart with backend:', e);
    }
  },
  async add(id, qty=1, opts={}){
    try {
      const res = await fetch('/api/cart/add', {
        method: 'POST',
        headers: getApiHeaders(),
        body: JSON.stringify({ id, qty, color: opts.color || '' })
      });
      if (res.ok){
        const data = await res.json();
        if (data.cart_id) localStorage.setItem(CART_ID_KEY, data.cart_id);
        currentCartState = data;
        renderCartUI();
        bumpCartBadge();
        const p = getProductById(id);
        showToast(`Added to cart — ${p?.name || 'item'}`);
      } else {
        const err = await res.json();
        showToast(err.message || 'Error adding to cart');
      }
    } catch(e) {
      showToast('Network error adding to cart');
    }
  },
  async updateQty(id, color, qty){
    try {
      const res = await fetch('/api/cart/item', {
        method: 'PATCH',
        headers: getApiHeaders(),
        body: JSON.stringify({ id, color: color || '', qty })
      });
      if (res.ok){
        const data = await res.json();
        currentCartState = data;
        renderCartUI();
      }
    } catch(e) {
      console.warn('Error updating item quantity:', e);
    }
  },
  async remove(id, color){
    try {
      const res = await fetch('/api/cart/item', {
        method: 'DELETE',
        headers: getApiHeaders(),
        body: JSON.stringify({ id, color: color || '' })
      });
      if (res.ok){
        const data = await res.json();
        currentCartState = data;
        renderCartUI();
      }
    } catch(e) {
      console.warn('Error removing item from cart:', e);
    }
  },
  async clear(){
    try {
      const res = await fetch('/api/cart/clear', {
        method: 'POST',
        headers: getApiHeaders()
      });
      if (res.ok){
        const data = await res.json();
        currentCartState = data;
        renderCartUI();
      }
    } catch(e) {
      console.warn('Error clearing cart:', e);
    }
  }
};

function bumpCartBadge(){
  document.querySelectorAll('.cart-count').forEach(el => { el.classList.remove('pulse'); void el.offsetWidth; el.classList.add('pulse'); });
}

function showToast(msg){
  let toast = document.querySelector('.toast');
  if(!toast){
    toast = document.createElement('div');
    toast.className = 'toast';
    document.body.appendChild(toast);
  }
  toast.innerHTML = `<span>✓</span> ${msg}`;
  toast.classList.add('show');
  clearTimeout(toast._t);
  toast._t = setTimeout(() => toast.classList.remove('show'), 2600);
}

/* ---------- Cart drawer ---------- */
function ensureDrawer(){
  if (document.querySelector('.drawer')) return;
  const overlay = document.createElement('div'); overlay.className = 'overlay';
  const drawer = document.createElement('div'); drawer.className = 'drawer';
  drawer.innerHTML = `
    <div class="drawer-head">
      <h3>Your Bag</h3>
      <button class="icon-btn" data-close-drawer aria-label="Close cart">✕</button>
    </div>
    <div class="drawer-items"></div>
    <div class="drawer-foot">
      <div class="drawer-row"><span>Subtotal</span><span class="d-subtotal">Rs. 0.00</span></div>
      <div class="drawer-row total"><span>Total</span><span class="d-total">Rs. 0.00</span></div>
      <a href="checkout.html" class="btn btn-primary btn-block">Checkout</a>
      <a href="cart.html" class="btn btn-ghost btn-block">View Full Cart</a>
    </div>`;
  document.body.appendChild(overlay);
  document.body.appendChild(drawer);
  overlay.addEventListener('click', closeDrawer);
  drawer.querySelector('[data-close-drawer]').addEventListener('click', closeDrawer);
}
function openDrawer(){ ensureDrawer(); document.querySelector('.overlay').classList.add('open'); document.querySelector('.drawer').classList.add('open'); renderCartUI(); }
function closeDrawer(){ document.querySelector('.overlay')?.classList.remove('open'); document.querySelector('.drawer')?.classList.remove('open'); }

function renderCartUI(){
  const items = Cart.get();
  const { subtotal, total, count } = Cart.totals();

  document.querySelectorAll('.cart-count').forEach(el => { el.textContent = count; el.classList.toggle('show', count>0); });

  const drawerItems = document.querySelector('.drawer-items');
  if (drawerItems){
    if (!items.length){
      drawerItems.innerHTML = `<div class="drawer-empty">Your bag is empty.<br><a href="shop.html" class="btn btn-ghost btn-sm" style="margin-top:16px;">Browse Shop</a></div>`;
    } else {
      drawerItems.innerHTML = items.map(i => {
        const p = getProductById(i.id) || { name: i.name, image: i.image, price: i.price };
        return `<div class="drawer-item">
          <img src="${p.image}" alt="${p.name}">
          <div>
            <div class="name">${p.name}</div>
            <div class="meta">${i.color ? 'Color set · ' : ''}Rs. ${p.price.toLocaleString()}</div>
            <div class="qty-ctrl">
              <button data-qty-down data-id="${i.id}" data-color="${i.color}">−</button>
              <span>${i.qty}</span>
              <button data-qty-up data-id="${i.id}" data-color="${i.color}">+</button>
            </div>
            <div class="remove" data-remove data-id="${i.id}" data-color="${i.color}">Remove</div>
          </div>
          <div class="price">Rs. ${(p.price*i.qty).toLocaleString()}</div>
        </div>`;
      }).join('');
    }
    const subEl = document.querySelector('.d-subtotal');
    if (subEl) subEl.textContent = `Rs. ${subtotal.toLocaleString()}`;
    const totEl = document.querySelector('.d-total');
    if (totEl) totEl.textContent = `Rs. ${total.toLocaleString()}`;

    drawerItems.querySelectorAll('[data-qty-up]').forEach(b => b.addEventListener('click', () => {
      const items = Cart.get(); const it = items.find(i=>i.id===b.dataset.id && i.color===(b.dataset.color||''));
      Cart.updateQty(b.dataset.id, b.dataset.color||'', (it?.qty||1)+1);
    }));
    drawerItems.querySelectorAll('[data-qty-down]').forEach(b => b.addEventListener('click', () => {
      const items = Cart.get(); const it = items.find(i=>i.id===b.dataset.id && i.color===(b.dataset.color||''));
      Cart.updateQty(b.dataset.id, b.dataset.color||'', (it?.qty||1)-1);
    }));
    drawerItems.querySelectorAll('[data-remove]').forEach(b => b.addEventListener('click', () => Cart.remove(b.dataset.id, b.dataset.color||'')));
  }

  document.dispatchEvent(new CustomEvent('cart:updated'));
}

/* ---------- Navbar & Auth state ---------- */
function initNavbar(){
  const nav = document.querySelector('.nav');
  if (!nav) return;
  const onScroll = () => nav.classList.toggle('is-scrolled', window.scrollY > 30);
  onScroll(); window.addEventListener('scroll', onScroll, { passive:true });

  const toggle = document.querySelector('.menu-toggle');
  const links = document.querySelector('.nav-links');
  toggle?.addEventListener('click', () => links.classList.toggle('mobile-open'));

  document.querySelectorAll('[data-open-cart]').forEach(b => b.addEventListener('click', (e)=>{ e.preventDefault(); openDrawer(); }));

  const path = location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.nav-links a').forEach(a => {
    if (a.getAttribute('href') === path) a.classList.add('active');
  });

  // Check logged in user state for account button
  const token = getAuthToken();
  const accBtns = document.querySelectorAll('a[aria-label="Account"]');
  if (token){
    accBtns.forEach(btn => {
      btn.title = "Logged In";
      btn.addEventListener('click', (e) => {
        if (confirm("Sign out of your account?")){
          e.preventDefault();
          localStorage.removeItem(JWT_KEY);
          showToast("Signed out.");
          setTimeout(() => location.reload(), 600);
        }
      });
    });
  }
}

/* ---------- Scroll reveal ---------- */
function initReveal(){
  const els = document.querySelectorAll('.reveal');
  if (!('IntersectionObserver' in window)) { els.forEach(e=>e.classList.add('in')); return; }
  const io = new IntersectionObserver((entries) => {
    entries.forEach(en => { if (en.isIntersecting){ en.target.classList.add('in'); io.unobserve(en.target); } });
  }, { threshold:.15 });
  els.forEach(e => io.observe(e));
}

/* ---------- Waveform generator (hero + decorative) ---------- */
function initWaveforms(){
  document.querySelectorAll('.waveform').forEach(wf => {
    const bars = +(wf.dataset.bars || 28);
    wf.innerHTML = '';
    for (let i=0;i<bars;i++){
      const s = document.createElement('span');
      const h = 20 + Math.round(Math.random()*80);
      s.style.height = h + '%';
      s.style.animationDelay = (-Math.random()*1.6).toFixed(2)+'s';
      wf.appendChild(s);
    }
  });
}

document.addEventListener('DOMContentLoaded', () => {
  initNavbar();
  initReveal();
  initWaveforms();
  Cart.sync();

  document.querySelectorAll('[data-add-cart]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      Cart.add(btn.dataset.id, +(btn.dataset.qty || 1), { color: btn.dataset.color || '' });
    });
  });
});

document.addEventListener('products:loaded', () => {
  renderCartUI();
});
