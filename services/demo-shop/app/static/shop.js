// Content is loaded after the page arrives, like most modern shops.
// A plain HTTP request only ever sees the empty HTML shell.

const RENDER_DELAY_MS = 400

const formatPrice = (price) => `€${price.toFixed(2)}`
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

async function fetchJson(url) {
  const [response] = await Promise.all([fetch(url), wait(RENDER_DELAY_MS)])
  return response.json()
}

async function renderProduct() {
  const id = window.location.pathname.split('/').pop()
  const product = await fetchJson(`/api/products/${id}`)
  const article = document.getElementById('product')

  document.title = `${product.name} · Demo Shop`
  article.querySelector('.product-category').textContent = product.category
  article.querySelector('.product-name').textContent = product.name
  article.querySelector('.product-price').textContent = formatPrice(product.price)

  const stock = article.querySelector('.product-stock')
  stock.textContent = product.in_stock ? 'In stock' : 'Out of stock'
  stock.classList.add(product.in_stock ? 'text-emerald-600' : 'text-rose-600')
}

async function renderProductList() {
  const page = Number(new URLSearchParams(window.location.search).get('page') || 1)
  const { products, per_page, total } = await fetchJson(`/api/products?page=${page}`)
  const lastPage = Math.ceil(total / per_page)

  document.getElementById('product-list').innerHTML = products.map((product) => `
    <li>
      <a href="/products/${product.id}" class="product-link group block">
        <p class="text-xs uppercase tracking-wide text-stone-400">${product.category}</p>
        <p class="mt-1 font-medium group-hover:underline">${product.name}</p>
        <p class="mt-1 text-stone-600">${formatPrice(product.price)}</p>
      </a>
    </li>
  `).join('')

  document.getElementById('page-info').textContent = `Page ${page} of ${lastPage}`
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
