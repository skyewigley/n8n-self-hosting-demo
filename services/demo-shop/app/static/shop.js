// Content is loaded after the page arrives, like most modern shops.
// A plain HTTP request only ever sees the empty HTML shell.
//
// The scraping demos read .product-name, .product-price and .product-stock and
// wait for ".product-name:not(:empty)", so those elements stay empty in the
// HTML and appear exactly once on a product page.

const RENDER_DELAY_MS = 400
const SKELETON_CARDS = 8

const CATEGORY_STYLES = {
  Headphones: { tile: 'from-violet-100 to-fuchsia-100 text-violet-500', icon: '<path d="M4 15v-3a8 8 0 0 1 16 0v3"/><rect x="3" y="14" width="4" height="7" rx="1.5"/><rect x="17" y="14" width="4" height="7" rx="1.5"/>' },
  Keyboards: { tile: 'from-sky-100 to-cyan-100 text-sky-500', icon: '<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>' },
  Monitors: { tile: 'from-indigo-100 to-blue-100 text-indigo-500', icon: '<rect x="2" y="3" width="20" height="13" rx="2"/><path d="M8 21h8M12 16v5"/>' },
  Webcams: { tile: 'from-emerald-100 to-teal-100 text-emerald-500', icon: '<circle cx="12" cy="10" r="7"/><circle cx="12" cy="10" r="3"/><path d="M8 21h8M12 17v4"/>' },
  Microphones: { tile: 'from-rose-100 to-orange-100 text-rose-500', icon: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4M8 22h8"/>' },
  'Desk Lamps': { tile: 'from-amber-100 to-yellow-100 text-amber-500', icon: '<path d="M8 3h8l3 7H5z"/><path d="M12 10v8M7 21h10"/>' },
}

const DESCRIPTIONS = {
  Headphones: 'Closed-back drivers tuned for long listening sessions, with memory-foam cushions that stay comfortable all day.',
  Keyboards: 'Hot-swappable switches, a solid aluminium frame and keycaps that will not shine after a month of use.',
  Monitors: 'A sharp, colour-accurate panel with a slim bezel and a stand that tilts, swivels and adjusts in height.',
  Webcams: 'Crisp video in any light, a wide field of view and a privacy shutter you can feel click into place.',
  Microphones: 'Broadcast-quality sound over USB, with a built-in pop filter and zero-latency headphone monitoring.',
  'Desk Lamps': 'Even, flicker-free light with adjustable colour temperature and a touch dimmer built into the base.',
}

const formatPrice = (price) => `€${price.toFixed(2)}`
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

async function fetchJson(url) {
  const [response] = await Promise.all([fetch(url), wait(RENDER_DELAY_MS)])
  return response.json()
}

// Ratings are decoration only, so they are derived from the id rather than served by the API.
function ratingFor(product) {
  const seed = (product.id * 2654435761) % 1000
  return { stars: 3.6 + (seed % 14) / 10, reviews: 12 + (seed % 480) }
}

function productImage(product, size) {
  const style = CATEGORY_STYLES[product.category]
  return `
    <div class="flex aspect-square items-center justify-center rounded-2xl bg-gradient-to-br ${style.tile}">
      <svg viewBox="0 0 24 24" class="${size}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${style.icon}</svg>
    </div>`
}

function starRating(product) {
  const { stars, reviews } = ratingFor(product)
  const filled = Math.round(stars)
  const icons = [1, 2, 3, 4, 5].map((n) => `
    <svg viewBox="0 0 20 20" class="h-4 w-4 ${n <= filled ? 'text-amber-400' : 'text-stone-200'}" fill="currentColor">
      <path d="M10 1.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L10 14.9l-5.2 2.7 1-5.8L1.5 7.7l5.9-.9z"/>
    </svg>`).join('')
  return `
    <div class="flex items-center gap-1.5">
      <div class="flex">${icons}</div>
      <span class="text-xs text-stone-500">${stars.toFixed(1)} (${reviews})</span>
    </div>`
}

function productCard(product) {
  const badge = product.in_stock
    ? ''
    : '<span class="absolute left-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-xs font-medium text-rose-600 shadow-sm">Sold out</span>'
  return `
    <li>
      <a href="/products/${product.id}" class="product-link group block">
        <div class="relative overflow-hidden rounded-2xl transition duration-300 group-hover:-translate-y-1 group-hover:shadow-lg">
          ${productImage(product, 'h-20 w-20 transition duration-300 group-hover:scale-110')}
          ${badge}
        </div>
        <p class="mt-4 text-xs uppercase tracking-wide text-stone-400">${product.category}</p>
        <p class="mt-1 font-medium group-hover:text-indigo-600">${product.name}</p>
        <div class="mt-1.5">${starRating(product)}</div>
        <p class="mt-2 font-semibold">${formatPrice(product.price)}</p>
      </a>
    </li>`
}

function skeletonCard() {
  return `
    <li class="animate-pulse">
      <div class="aspect-square rounded-2xl bg-stone-200"></div>
      <div class="mt-4 h-3 w-16 rounded bg-stone-200"></div>
      <div class="mt-2 h-4 w-40 rounded bg-stone-200"></div>
      <div class="mt-2 h-3 w-24 rounded bg-stone-200"></div>
      <div class="mt-3 h-4 w-14 rounded bg-stone-200"></div>
    </li>`
}

async function renderProduct() {
  const id = Number(window.location.pathname.split('/').pop())
  const relatedPage = Math.floor((id - 1) / 4) + 1
  const [product, related] = await Promise.all([
    fetchJson(`/api/products/${id}`),
    fetchJson(`/api/products?page=${relatedPage}&per_page=5`),
  ])
  const article = document.getElementById('product')

  document.title = `${product.name} · Demo Shop`
  document.getElementById('breadcrumb-category').textContent = product.category
  document.getElementById('product-image').innerHTML = productImage(product, 'h-40 w-40')
  document.getElementById('product-rating').innerHTML = starRating(product)
  document.getElementById('product-description').textContent = DESCRIPTIONS[product.category]

  article.querySelector('.product-category').textContent = product.category
  article.querySelector('.product-name').textContent = product.name
  article.querySelector('.product-price').textContent = formatPrice(product.price)

  const stock = article.querySelector('.product-stock')
  stock.textContent = product.in_stock ? 'In stock' : 'Out of stock'
  stock.classList.add(product.in_stock ? 'text-emerald-600' : 'text-rose-600')

  const addToCart = document.getElementById('add-to-cart')
  addToCart.disabled = !product.in_stock
  addToCart.textContent = product.in_stock ? 'Add to cart' : 'Sold out'

  const others = related.products.filter((other) => other.id !== product.id).slice(0, 4)
  document.getElementById('related-list').innerHTML = others.map(productCard).join('')

  document.getElementById('product-skeleton').remove()
  article.classList.remove('hidden')
  document.getElementById('related').classList.remove('hidden')
}

async function renderProductList() {
  const list = document.getElementById('product-list')
  list.innerHTML = Array.from({ length: SKELETON_CARDS }, skeletonCard).join('')

  const page = Number(new URLSearchParams(window.location.search).get('page') || 1)
  const { products, per_page, total } = await fetchJson(`/api/products?page=${page}`)
  const lastPage = Math.ceil(total / per_page)
  const first = (page - 1) * per_page + 1

  list.innerHTML = products.map(productCard).join('')

  document.getElementById('result-count').textContent =
    `Showing ${first.toLocaleString()}–${(first + products.length - 1).toLocaleString()} of ${total.toLocaleString()} products`
  document.getElementById('page-info').textContent = `Page ${page} of ${lastPage.toLocaleString()}`
  setPageLink('previous-page', page > 1 ? page - 1 : null)
  setPageLink('next-page', page < lastPage ? page + 1 : null)
}

function setPageLink(id, page) {
  const link = document.getElementById(id)
  if (page) {
    link.href = `/products?page=${page}`
  } else {
    link.classList.add('invisible')
  }
}
