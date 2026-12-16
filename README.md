# n8n self-hosting demo

The demo project behind my YouTube series on getting more out of n8n.

It's a small competitor price monitor: n8n scrapes a shop's product pages, stores
the prices in Postgres and reports what changed. The interesting part is *how*:

- **Self-hosting** lets n8n call private services that run next to it. Here
  that's a headless browser, so n8n can read pages that are built with
  JavaScript, without paying for a scraping API.
- **The Merge node** with a single empty output controls the order things run
  in, and stops data you're done with from being dragged through the rest of
  the workflow.
- **Splitting work into sub-workflows** and looping in batches keeps memory
  flat, so the same workflow handles 10 products or 5,000.

## What's in the stack

| Service     | What it does                                              | Reachable from          |
|-------------|-----------------------------------------------------------|-------------------------|
| `n8n`       | The workflows                                             | http://localhost:5678   |
| `postgres`  | n8n's own data, plus the `monitor` database for prices    | localhost:5432          |
| `browser`   | FastAPI + Playwright: renders pages like a real browser   | **inside the stack only** |
| `demo-shop` | A fake shop whose pages are filled in by JavaScript       | http://localhost:8080 (public URL in production) |

The browser service has no published port. Only containers on the same Docker
network can call it, at `http://browser:8000`.

The workflows scrape the live shop at https://shop.skyewigley.online, not the
local `demo-shop` container, so they behave like scraping a real competitor.
The local shop is for working on the shop itself.

## Getting started

You need Docker.

```sh
docker compose -f docker-compose.local.yml up -d --build
sh scripts/import-workflows.sh
```

Open http://localhost:5678, create your account, and the workflows are there.

Running the import script again resets the workflows to the versions in this repo.

## The browser service

| Endpoint            | Body                                         | Returns                    |
|---------------------|----------------------------------------------|----------------------------|
| `POST /render`      | `{ url, wait_for? }`                          | `{ url, status, html }`    |
| `POST /extract`     | `{ url, wait_for?, fields: { name: selector } }` | `{ url, data: { name: text } }` |
| `POST /screenshot`  | `{ url, wait_for?, full_page? }`              | PNG image                  |

`wait_for` is a CSS selector to wait for before reading the page. At most
`MAX_CONCURRENT_PAGES` pages (default 4) are open at once; extra requests wait
their turn rather than running the container out of memory.

## Workflows

**`02-self-hosting/`**

- *HTTP Request vs headless browser*: the same page fetched both ways. The
  HTTP Request node gets an empty shell, the browser gets the product.
- *Save a price check*: scrape one product and store it.
- *Screenshot a product page*: binary output straight into n8n.

**`03-merge-node/`**

- *Price report (before)*: the report runs once per scraped item, and before
  the cleanup branch has finished.
- *Price report (after)*: a Merge node set to *Choose Branch → A Single, Empty
  Item* waits for both branches, then runs the report exactly once.

**`04-scaling/`**

- *Monitor prices*: the orchestrator. Loops over products in batches of 50.
- *Discover products*: one goal, keeping the product list in sync with the
  shop's sitemap.
- *Check product batch*: one goal, scraping and saving a batch. Returns only a
  count, so nothing it scraped stays in the parent's memory.
- *Monitor prices (naive, all in one)*: the version that crashes small servers.

## Demo shop settings

| Variable               | Default | Meaning                              |
|------------------------|---------|--------------------------------------|
| `PRODUCT_COUNT`        | 5000    | How many products the shop has       |
| `PRICE_CHANGE_MINUTES` | 5       | How often prices and stock can change |

```sh
PRODUCT_COUNT=100 docker compose -f docker-compose.local.yml up -d demo-shop
```

## Queue mode

For bigger workloads n8n can hand executions to separate worker containers,
with Redis as the queue:

```sh
EXECUTIONS_MODE=queue docker compose -f docker-compose.local.yml --profile queue up -d
```

## Deploying with Coolify

`docker-compose.yml` is the production version. In Coolify, create a resource
from this repository using the Docker Compose build pack. Coolify generates the
database password and encryption key, and gives n8n and the demo shop their
public URLs. The shop stands in for a competitor's real website, so anyone can
open it. The browser and Postgres stay private.

After the first deploy, add a Postgres credential in n8n named **Monitor DB**
(host `postgres`, database `monitor`, user and password from Coolify's
environment variables) and import the workflows.

## Running the tests

Each service has its own tests:

```sh
cd services/browser
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
```

The same works in `services/demo-shop`.
