# Design system

Our own small component library on Tailwind v4 and Radix Primitives, in
`src/components/ui/`. Import from `@/components/ui`.

## Tokens
Defined in `src/index.css` as CSS variables, exposed to Tailwind through
`@theme inline`. The light set is on `:root`; the dark set is on
`:root[data-theme="dark"]`.

| Token | Use |
|-------|-----|
| `paper`, `surface`, `sunken` | page, raised panels, inset areas |
| `ink`, `muted` | primary and secondary text |
| `line` | borders and dividers |
| `accent`, `accent-ink` | primary actions and selection |
| `ok`, `warn`, `bad`, `info` (+ `-bg`) | status colors and their tints |

Fonts: serif for headings and reading text, sans for UI, mono for code. All
system stacks; no web fonts are loaded.

## Theme
`src/lib/theme.ts` holds the preference (`light`, `dark` or `system`, stored in
`localStorage` under `math-book-reader-theme`) and always resolves it to `data-theme="light"`
or `"dark"` on `<html>`. An inline script in `index.html` applies it before first
paint. `ThemeToggle` in the sidebar changes it; `system` follows the OS live.

## Components
`Button` (primary, secondary, ghost; sm, md), `Badge` (tones), `Input`,
`Select` (Radix), `Tooltip` (Radix), `Progress`, `Spinner`, `Card`,
`ToggleChip`, `PageHeader`, `EmptyState`, `Stat`.

Domain-aware pieces that combine them live in `src/components/status.tsx`
(`TocBadge`, `SegmentationBadge`, `IndexBadge`, `Coverage`).

## Adding a component
1. Create `src/components/ui/<name>.tsx` using token classes only.
2. Wrap a Radix primitive when the component needs focus management, keyboard
   handling or portals.
3. Export it from `src/components/ui/index.ts`.
