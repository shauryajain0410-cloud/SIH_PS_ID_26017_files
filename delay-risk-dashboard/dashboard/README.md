# SIH 26017 | Delay Risk Dashboard

The Next.js frontend of the land acquisition delay-risk analytics team project. It connects to FastAPI for live project and regional data, rather than relying solely on the older static JSON snapshot in this folder.

## Features

- Executive KPI and trend charts, regional GIS analytics and comparative matrices.
- Project register with region, sector, risk, evidence-coverage and search filters; sortable and paginated results.
- Project detail drawer with risk explanation, recommendations and supporting narrative/audit context.
- Early-warning alerts, model governance, new-project prediction and QSPR / PAIMANA PDF workflow.

See the [root README](../../README.md) for architecture, training, recorded metrics and backend startup.

## Local development

With a backend running on port 8000:

```bash
npm ci
npm run dev
```

Open `http://localhost:3000`. Set `NEXT_PUBLIC_API_URL` in a local `.env.local` to override the API origin, and optionally `NEXT_PUBLIC_QSPR_API_URL` if the QSPR service runs separately. Do not put secrets in public frontend variables.

## Verification

```bash
# Requires Node.js 22.13+ for TypeScript stripping
node --experimental-strip-types --test tests/project-register.test.mjs
npm run build
```

The focused regression tests cover request cancellation, late-response protection and the existing filtering/pagination API contract. They run with mock fetch responses and do not claim to exercise the hosted model.

## Deployment

The Next.js application can be deployed separately from the Python service. Configure the frontend root as `delay-risk-dashboard/dashboard`, install locked dependencies with `npm ci`, build with `npm run build`, and point the public API variables to the deployed backend. The repository includes a Netlify configuration. Ensure the backend allows the frontend origin and review the storage/authentication setup before a public deployment.

## Source layout

- `app/page.tsx`: dashboard orchestration and filter state.
- `components/`: navigation, charts, tables, detail and QSPR views.
- `lib/api.ts`: typed API client; `lib/project-request.ts`: cancellation and stale-response protection.
- `lib/qspr-api.ts`: independent report-processing API client.
- `app/api/audit/route.ts`: SQLite audit API.
