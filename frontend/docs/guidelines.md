# Frontend guidelines

## TypeScript
- `strict`, `noUncheckedIndexedAccess` and `noUnusedLocals` are on. No `any`;
  narrow `unknown` instead.
- Import app code through the `@/` alias (`@/api/hooks`), not long relative paths.
- Prefer `interface` for object shapes and `type` for unions.

## React
- Function components only. One exported component per file where practical;
  small private helpers may live beside it.
- Name files after the main export: `BookTable.tsx` exports `BookTable`.
  Non-component modules are camelCase (`chatStream.ts`).
- Derive values during render. Use `useMemo` only for work that is measurably
  expensive or needed for referential stability.
- Keep effects for synchronizing with the outside world (scrolling, streams).

## Data fetching
- Components never call `fetch` directly. Queries and mutations live in
  `src/api/hooks.ts`; the streaming chat call lives in `src/api/chatStream.ts`.
- Mutations invalidate queries; polling is enabled only while a job is running.

## Styling
- Tailwind utilities, composed with `cn()` for conditionals. Colors come from
  the token names (`bg-surface`, `text-muted`, `border-line`).
- Support light and dark through the CSS variables in `index.css`; components
  do not branch on theme.

## Comments
- Default to none. `//` comments explain why, when it is not obvious.
- TSDoc (`/** */`) on an exported function or type only when the signature
  does not explain it. No comments restating the code, no TODOs.

## Formatting and testing
- Prettier formats (`npm run format`); ESLint must pass with no errors.
- Checks are `npm run lint` and `npm run build`. Component tests are not set up
  yet.
