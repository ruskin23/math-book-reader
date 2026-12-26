# Frontend

Vite + React + TypeScript (strict) + Tailwind v4. Talks to the backend over
HTTP only.

## Commands
- `npm install`: install
- `npm run dev`: dev server on :5173 (proxies `/api` to the backend)
- `npm run build`: typecheck and production build
- `npm run lint`: ESLint, Prettier check and `tsc --noEmit`
- `npm run format`: Prettier write
- `npm run gen:api`: regenerate `src/api/schema.d.ts` from the running backend

## Structure
```
src/config/api.ts       base URL and every endpoint path
src/config/routes.ts    in-app route paths
src/api/                client, generated schema, type aliases, query hooks
src/features/           catalog/  book/  search/  chat/  index/
src/components/ui/      our own component library
src/components/         status badges, layout shell
src/lib/                small helpers
```

## Rules
- No endpoint path strings outside `src/config/api.ts`; no route path strings
  outside `src/config/routes.ts`.
- API types come from the generated schema through `src/api/types.ts`. Do not
  hand-write copies of backend models.
- Server state goes through TanStack Query hooks in `src/api/hooks.ts`. Local
  UI state stays in components.
- Styling is Tailwind utilities with tokens from `index.css`. No hardcoded
  colors or one-off spacing values.
- `components/ui/` wraps Radix Primitives for behavior and accessibility.
  No shadcn.
- Features import from `components/`, `api/`, `config/` and `lib/`, never from
  each other.

## Docs
- `docs/guidelines.md`: TypeScript, React, Tailwind, naming, comments, testing
- `docs/architecture.md`: structure, data flow, routing
- `docs/design-system.md`: tokens and the component library
