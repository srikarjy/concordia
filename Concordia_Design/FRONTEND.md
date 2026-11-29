# Frontend architecture and technology

## Stack selection

Vite + React + TypeScript (SPA), Tailwind + Radix/shadcn accessible components, React Router, TanStack Query, React Hook Form + Zod, generated OpenAPI client, Vega-Lite chart specs + react-vega, optional TanStack Table for virtualized aggregate tables. Vitest, Testing Library, Playwright and axe-core. Avoid Next.js/SSR for MVP; the SPA is served by reverse proxy or FastAPI static asset mount. No separate Node server required in production.

## Pages and ownership

| Route | Purpose | Data | Primary UI states |
|---|---|---|---|
| `/projects` | projects, access and new project | projects | empty/ready/error |
| `/projects/:id/import` | input and eligibility review | dataset/QC | validating/rejected/accepted |
| `/datasets/:id/quality` | quality dashboard | QC + acknowledgement | blocking/warnings/acknowledged |
| `/datasets/:id/plan` | choose supported analysis | capabilities + plan | draft/preview/approved |
| `/runs/:id` | run progress | run status | queued/running/checking/failed/canceled |
| `/runs/:id/results` | results and uncertainty | results + findings | incomplete/ready/blocked |
| `/runs/:id/evidence` | trace and export | evidence bundle | published/withheld |
| `/settings` | local options and integrations | capabilities + user prefs | offline/available/unavailable |

## Layout and interaction

Left rail: projects and workflow stages. Main area: current stage with summary, chart or table. Right inspector: selected evidence ID, units, source, assumptions and warning. Use breadcrumbs for project/run context; keyboard-accessible stepper. The primary action is explicit at every stage. Warnings persist across navigation, with color-independent text/icon states.

Design a reusable `EvidenceCard`, `FindingBadge`, `QualityTable`, `RunStatus`, `UncertaintyChart`, `ProvenanceDrawer`, `PlanApprovalDialog`, `ReportExport`. Keep backend domain state in TanStack Query; local UI state in component state; no Redux initially. Cancel stale requests on route change, poll only active jobs, honor Retry-After, never optimistically mark scientific success. No analysis performed in browser except sorting/filtering already-authorized rows.

## Performance and security

Code-split chart pages, lazy load chart toolkit, paginate results server-side, cap data points, display units and precision consistently. Same-origin API by default. Strict CSP, no raw HTML injection, escape labels from datasets, never embed secrets in Vite env or client bundle. Session tokens protected by HTTP-only secure cookie and CSRF protection in hosted UI; avoid localStorage credentials. Accessibility target WCAG 2.2 AA design checklist (not a certification). Test mobile and desktop, dark/light contrast, reduced motion and full keyboard operation.

### Proposed acceptance

- A user can complete synthetic workflow without reading source code.
- Every chart has a table, accessible label, axis unit and uncertainty semantics.
- UI never hides blocked status or silently retries scientific failures.
- End-to-end tests verify import → QC → plan approve → run → findings → export, plus unauthorized access, error and cancellation cases.
