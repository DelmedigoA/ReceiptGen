# ReceiptGen demo

The site keeps the ReceiptGen introduction and printer preview on `/`. Browse
all registered layouts at `/catalog/index.html`; each card can toggle scanner
document noise (scanner effects, wrinkles, and angle), add the shared wood
camera treatment, optionally add camera-level noise, and regenerate its receipt with an
independent seed.

Open `/noise-playground.html` for a single-receipt page with editable settings
for each Augraphy noise effect and one Apply button.

## Run locally

Start the catalog API from the repository root:

```sh
uv run --with fastapi==0.115.12 --with uvicorn \
  uvicorn examples.layout_catalog:app --port 8765
```

For a non-default API port, set `RECEIPTGEN_API_URL` before starting Vite.

In another terminal, run the website:

```sh
npm install
npm run dev
```

The development server proxies `/api` to the catalog API. To build and check
the website:

```sh
npm run typecheck
npm run build
```
