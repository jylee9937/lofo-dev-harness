# Design system comparison

Facts checked on 2026-11-25. Versions move fast, so confirm against each project's docs before quoting numbers to the user.

## Astryx and shadcn/ui

| | Astryx | shadcn/ui |
|---|---|---|
| Made by | Meta, open source ([github.com/meta/astryx](https://github.com/meta/astryx)) | shadcn, open source ([github.com/shadcn-ui/ui](https://github.com/shadcn-ui/ui)) |
| License | MIT | MIT |
| Maturity | Beta, 0.7.x | CLI v4, widely used |
| Needs | React 19 or later, StyleX | React, Tailwind (current `init` targets v4) |
| Older browsers | Everything works from Chrome 125, Safari 26, Firefox 147 (Tier 1). From Chrome 114 and Safari 17 (Tier 2), tooltips, menus, popovers and dropdowns open but are not placed next to their trigger (CSS anchor positioning). Below that, theme colors may fall back (`light-dark()`). See `astryx docs browser-support` | The primitives place overlays in JavaScript, so older browsers position them correctly. The floor is Tailwind v4's: Safari 16.4, Chrome 111, Firefox 128 |
| Primitives underneath | Its own components | Base UI by default, or Radix or React Aria (`--base`) |
| How the code arrives | npm packages. `swizzle` copies a component's source when you must change it | Each component's source is copied into the project |
| Look | Ready themes: neutral, butter, chocolate, gothic (dark only), matcha, stone, y2k. Extend with `defineTheme` | Built-in presets: nova, vega, maia, lyra, mira, luma, sera, rhea. Custom codes from ui.shadcn.com/create |
| Page building | Page and block templates (`build`, `template`) | Blocks and registry items (`add`, `view`, `search`) |
| Agent support | CLI with typed JSON output, an `AGENTS.md` block, a local MCP server (`astryx mcp`), a hosted docs MCP server, and a Claude Code plugin | CLI (`docs`, `view`, `search`, `info --json`), a local MCP server, and an official skill |
| Frameworks | React apps. Example apps for Next.js, and for Next.js or Vite with Tailwind | Templates for Next.js, Vite, React Router, TanStack Start, Astro and Laravel |
| Styling with others | Tailwind v4 bridge, plus guides for CSS Modules, Panda, Emotion and others. The `@layer` order matters | Tailwind utilities on CSS variables |
| Upgrades | Codemods: `upgrade --from <old> --apply`. Beta releases can still break things | You own the copies. Compare with upstream using `add --diff` |
| Self-check | `astryx doctor`: setup, wrong props, buttons with no action | `shadcn info --json` reports the setup |
| Fits best | A new React 19 project that wants a complete look fast | Tailwind projects, full control of component code, stability first |

## Other libraries

Record these as `library: "other"` with `name`. The harness has no preset for them, so the generic rules apply.

| Library | In one line |
|---|---|
| MUI | Material Design components. Large and mature |
| Mantine | Full component set plus hooks. Styled with CSS modules |
| Chakra UI | Themeable components with style props |
| HeroUI (formerly NextUI) | Component library built on Tailwind |
| React Aria Components | Adobe's unstyled primitives, accessibility first |
| Not React | Use that framework's own ecosystem library |
