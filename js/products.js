/* =========================================================
   VERVE — Product catalog & API client.
   Fetches products from GET /api/products and maintains
   backwards compatibility with synchronous shop helpers.
========================================================= */
let PRODUCTS = [
  { id:'p1', name:'Halcyon Over-Ear', category:'Headphones', price:69720, oldPrice:83720, rating:4.8, reviews:214, stock:18,
    tag:'Bestseller', colors:['#D4A537','#3A2C4A','#1B1523'],
    image:'https://images.unsplash.com/photo-1583394838336-acd977736f90?q=80&w=900&auto=format&fit=crop',
    gallery:['https://images.unsplash.com/photo-1583394838336-acd977736f90?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1546435770-a3e426bf472b?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1487215078519-e21cc028cb29?q=80&w=900&auto=format&fit=crop'],
    desc:'Closed-back over-ear headphones tuned for warmth and detail, with 40-hour battery life and adaptive noise cancellation.' },
  { id:'p2', name:'Driftwood Earbuds', category:'Earbuds', price:36120, oldPrice:null, rating:4.6, reviews:342, stock:40,
    tag:'New', colors:['#F3ECE4','#1B1523'],
    image:'https://images.unsplash.com/photo-1590658268037-6bf12165a8df?q=80&w=900&auto=format&fit=crop',
    gallery:['https://images.unsplash.com/photo-1590658268037-6bf12165a8df?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1590658006821-08e1c47fcd0a?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1600294037681-c80b4cb5b434?q=80&w=900&auto=format&fit=crop'],
    desc:'True-wireless earbuds with a woven-case charging dock, 7mm dynamic drivers, and IPX5 sweat resistance.' },
  { id:'p3', name:'Monolith Speaker', category:'Speakers', price:111720, oldPrice:null, rating:4.9, reviews:98, stock:9,
    tag:'Studio', colors:['#1B1523','#7C6E8F'],
    image:'https://images.unsplash.com/photo-1545454675-3531b543be5d?q=80&w=900&auto=format&fit=crop',
    gallery:['https://images.unsplash.com/photo-1545454675-3531b543be5d?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1508700115892-45ecd05ae2ad?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1516820595535-1a5b4b7f5e9c?q=80&w=900&auto=format&fit=crop'],
    desc:'A room-filling bookshelf speaker with a solid walnut enclosure and a hand-tuned bass reflex port.' },
  { id:'p4', name:'Nightline Clip-On', category:'Earbuds', price:24920, oldPrice:30520, rating:4.4, reviews:76, stock:52,
    tag:null, colors:['#D4A537','#E15B4F'],
    image:'https://images.unsplash.com/photo-1590658165737-15a047b7ec97?q=80&w=900&auto=format&fit=crop',
    gallery:['https://images.unsplash.com/photo-1590658165737-15a047b7ec97?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1608156639585-b3a032ef9689?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1618366712010-f4ae9c647dcb?q=80&w=900&auto=format&fit=crop'],
    desc:'Open-ear clip design that keeps you aware of your surroundings, with 10-hour battery and USB-C fast charge.' },
  { id:'p5', name:'Aura Studio Headset', category:'Headphones', price:89320, oldPrice:null, rating:4.7, reviews:53, stock:14,
    tag:'Pro', colors:['#1B1523'],
    image:'https://images.unsplash.com/photo-1487215078519-e21cc028cb29?q=80&w=900&auto=format&fit=crop',
    gallery:['https://images.unsplash.com/photo-1487215078519-e21cc028cb29?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1583394838336-acd977736f90?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1546435770-a3e426bf472b?q=80&w=900&auto=format&fit=crop'],
    desc:'Reference-grade studio headphones with flat frequency response, detachable cable, and memory-foam ear cups.' },
  { id:'p6', name:'Ember Mini Speaker', category:'Speakers', price:27720, oldPrice:null, rating:4.3, reviews:167, stock:63,
    tag:null, colors:['#D4A537','#5FB49C','#1B1523'],
    image:'https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?q=80&w=900&auto=format&fit=crop',
    gallery:['https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1589003077984-894e133dabab?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1545454675-3531b543be5d?q=80&w=900&auto=format&fit=crop'],
    desc:'Pocketable Bluetooth speaker with 12-hour playtime and a woven strap for clipping to a bag.' },
  { id:'p7', name:'Cascade ANC Buds', category:'Earbuds', price:50120, oldPrice:55720, rating:4.5, reviews:121, stock:31,
    tag:'Sale', colors:['#F3ECE4','#1B1523','#D4A537'],
    image:'https://images.unsplash.com/photo-1600294037681-c80b4cb5b434?q=80&w=900&auto=format&fit=crop',
    gallery:['https://images.unsplash.com/photo-1600294037681-c80b4cb5b434?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1590658268037-6bf12165a8df?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1590658006821-08e1c47fcd0a?q=80&w=900&auto=format&fit=crop'],
    desc:'Active noise-cancelling earbuds with adaptive transparency mode and multipoint pairing.' },
  { id:'p8', name:'Fathom Bass Cans', category:'Headphones', price:52920, oldPrice:null, rating:4.2, reviews:44, stock:22,
    tag:null, colors:['#1B1523','#E15B4F'],
    image:'https://images.unsplash.com/photo-1546435770-a3e426bf472b?q=80&w=900&auto=format&fit=crop',
    gallery:['https://images.unsplash.com/photo-1546435770-a3e426bf472b?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1487215078519-e21cc028cb29?q=80&w=900&auto=format&fit=crop',
             'https://images.unsplash.com/photo-1583394838336-acd977736f90?q=80&w=900&auto=format&fit=crop'],
    desc:'Bass-forward closed-back headphones built for late-night listening sessions, with plush leather cups.' }
];

async function loadProductsFromAPI(){
  try {
    const res = await fetch('/api/products');
    if (res.ok){
      const data = await res.json();
      if (Array.isArray(data) && data.length > 0){
        PRODUCTS = data;
        document.dispatchEvent(new CustomEvent('products:loaded'));
      }
    }
  } catch(e) {
    console.warn('Could not fetch products from API, falling back to local dataset.', e);
  }
}

// Automatically initiate product fetch
loadProductsFromAPI();

function getProductById(id){ return PRODUCTS.find(p => p.id === id); }
function getFeatured(n=4){ return PRODUCTS.slice(0, n); }
function getRelated(product, n=4){
  return PRODUCTS.filter(p => p.category === product.category && p.id !== product.id).slice(0, n);
}
function filterProducts({ category, maxPrice, sort } = {}){
  let list = [...PRODUCTS];
  if (category && category !== 'all') list = list.filter(p => p.category === category);
  if (maxPrice) list = list.filter(p => p.price <= maxPrice);
  if (sort === 'price-asc') list.sort((a,b) => a.price - b.price);
  if (sort === 'price-desc') list.sort((a,b) => b.price - a.price);
  if (sort === 'rating') list.sort((a,b) => b.rating - a.rating);
  return list;
}
function stars(rating){
  const full = Math.round(rating);
  return '★★★★★'.slice(0, full) + '☆☆☆☆☆'.slice(0, 5 - full);
}
