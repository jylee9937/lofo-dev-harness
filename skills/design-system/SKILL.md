---
name: design-system
description: Pick and set up the project's UI design system fast. Recommends Astryx (Meta's open source React design system) or shadcn/ui based on what the project already uses, installs it with the library's own CLI, connects it to Claude and Codex through AGENTS.md, writes the design system doc and updates .harness/config.json. Also records another library, or changes the theme later. Use for "디자인 시스템 세팅", "디자인 시스템 시작", "Astryx 설치", "shadcn 설치", "UI 라이브러리 고르기", "테마 바꾸기", "set up a design system", "pick a UI library".
argument-hint: "[astryx|shadcn|other] [--theme <slug>] [--preset <code>]"
---

# design-system

Gets a project from "no design system" to "screens are built from one" in a few steps. The harness decides **which** library and **how it connects** to the workflow. Each library's own CLI does the install.

Talk to the user in the project language (`language` in `.harness/config.json`).

## Rules

- One question per AskUserQuestion call. Put the recommended option first, labelled "(Recommended)" (in Korean, "(추천)"), and give each option a one-line reason.
- Before anything installs packages or writes files, show the whole plan: the commands, and the files they change. Run it only after one yes.
- The installed version's own CLI and docs are the source of truth. The commands below are where to start. If a flag is rejected, read `--help` and adapt; never guess.
- Never move a project from one design system to another unless the user explicitly asks. A migration is its own task, with a technical design first.
- Do not touch user-level settings unless the user asks: `~/.codex/config.toml`, `~/.claude/`, global installs (`-g`), `astryx init --user`, or a plugin marketplace.
- Add no hosted MCP server by default. Both Claude Code and Codex can run CLI commands, which is enough. Astryx's hosted docs server (`https://astryx.atmeta.com/mcp`) sends your queries to Meta.
- Do not commit unless the user asks.

## 0. Preconditions

- Work from the project root (`git rev-parse --show-toplevel`).
- If `.harness/config.json` is missing, suggest `/lofo-dev-harness:init` first. It asks which design system to use and then hands over to this skill. If the user wants to go on anyway, skip the config steps (§5) and say so.
- If there is no `package.json`, the app does not exist yet. Ask whether to create it first with the framework's official starter, for example `pnpm create next-app@latest .`. Do not run it without a yes.
- If the current branch is the default branch, propose `chore/design-system` and create it after a yes.
- Show `git status --short`. Installing changes `package.json` and the lockfile, so the user should know what else is uncommitted.

## 1. Detect

| Signal | Means |
|---|---|
| `@astryxdesign/core` in dependencies | Astryx is already in use |
| `components.json`, or `class-variance-authority` together with `radix-ui` / `@radix-ui/*` / Base UI / `react-aria-components` | shadcn/ui is already in use |
| `@mui/material`, `@mantine/core`, `@chakra-ui/react`, `@heroui/react`, `antd`, `@ark-ui/react` | another library is already in use |
| `react` major version | Astryx needs 19 or later |
| `tailwindcss` major version, `@import "tailwindcss"` in global CSS | Tailwind v4 or v3 |
| `next`, `vite`, `@react-router/*`, `@tanstack/react-start`, `astro` | the shadcn/ui template (`next`, `vite`, `react-router`, `start`, `astro`) |
| UI files beyond the framework starter (`app/**/page.tsx`, `src/components/**`, and so on) | screens already exist |
| no `react` dependency | not a React project |
| the requirements or the user mention a public mobile audience, older users or older phones | older browsers matter (§2, §3a step 6) |

Read the package manager from `stack.packageManager`, or from the lockfile.

## 2. Recommend

Pick the first row that matches. Tell the user the reason in one line.

| Situation | Recommend | Reason to give |
|---|---|---|
| A design system is already in use | keep it | Switching means rewriting every screen |
| Not a React project | that framework's own library, recorded as `other` | Astryx and shadcn/ui are React libraries |
| React older than 19 | shadcn/ui | Astryx needs React 19 |
| Screens already built with Tailwind utilities | shadcn/ui | It is built on Tailwind, so the existing screens fit |
| The user says production stability matters most right now | shadcn/ui | Mature and widely used. Astryx is still beta |
| Older phones matter, and screens need menus, tooltips, dropdowns or date pickers | shadcn/ui | Astryx places those with CSS anchor positioning (Safari 26+, Chrome 125+); on older browsers they open but not next to their trigger. shadcn/ui positions them in JavaScript |
| New or starter-only React 19 project, with or without Tailwind | **Astryx** | Ready themes and page templates make the first screens fastest, and its CLI is built for coding agents. It is still beta (0.x) |

Ask one question with these options, moving the recommended one to the top:
- Astryx: themes and page templates, agent-ready CLI, beta
- shadcn/ui: Tailwind, components copied into the project, stable
- keep the current library, or another one (record it as `other`)
- not now

If the user still picks Astryx when older phones matter, cover it in §3a step 6. For a side-by-side comparison, or when the user asks about other libraries, read `references/compare.md`.

## 3a. Astryx

The package managers' commands are `pnpm add` / `npm install` / `yarn add` / `bun add`, with `-D` (`-d` for bun) for dev dependencies. While Astryx is 0.x, pin exact versions: `-E` (`--exact` for bun), so every install gets the same release. Upgrade on purpose with the steps under "Changing it later", never right before a launch or an event.
`<astryx>` below is `pnpm exec astryx` for pnpm, `yarn astryx` for yarn, `npx @astryxdesign/cli` for npm, and `bunx @astryxdesign/cli` for bun. **Never run `npx astryx`**: the unscoped name is an unrelated npm package.

1. **Install the core and the CLI**:
   ```bash
   <add -E> @astryxdesign/core @stylexjs/stylex
   <add -D -E> @astryxdesign/cli
   ```
   pnpm 10 reports "ignored build scripts" for the Astryx packages. Their postinstall only prints a setup hint, so leave them ignored.
2. **Agent docs**. The CLI asks for this before any Astryx code is written:
   ```bash
   <astryx> init --features agents --agent-docs-path AGENTS.md
   ```
   - `--agent-docs-path AGENTS.md` keeps the Astryx block in `AGENTS.md` only.
   - `CLAUDE.md` already imports `AGENTS.md`, so Claude and Codex both read one copy. Plain `init` would also write a second copy into `CLAUDE.md`.
   - The block sits next to the lofo-dev-harness block, and next to framework blocks such as Next.js's. Each tool manages only its own markers.
3. **Pick a theme**: run `<astryx> theme list`, then ask. Put `neutral` first ("muted and minimal; a good starting point"), followed by the themes closest to the look the user described. The gallery is at https://astryx.atmeta.com/themes. A `--theme` argument skips the question.
4. **Add the theme**:
   ```bash
   <add -E> @astryxdesign/theme-<slug>
   <astryx> theme add <slug>
   ```
   This generates the `astryx-themes` module (for example `src/astryx-themes.ts`) and prints how to wire it.
5. **Wire it in**, following the installed version's docs:
   - With Tailwind, read `<astryx> docs styling-libraries/tailwind`. It gives a whole `globals.css` for a new app: one `@layer` line first, then the Tailwind and Astryx imports in order. For an app that already has Tailwind screens, read its section `add-astryx-to-an-app-that-already-uses-tailwind`.
   - Without Tailwind, global CSS imports `@astryxdesign/core/reset.css` and `@astryxdesign/core/astryx.css`. Declare the `@layer` order if there is any other global CSS.
   - `globals.css` must be the **first** import of the root layout, before the `astryx-themes` module. Otherwise the layer order breaks without any error.
   - The root layout wraps the app in `<Theme theme={themes[defaultThemeSlug]}>`, importing `themes` and `defaultThemeSlug` from the generated module.
6. **Browser support**: read `<astryx> docs browser-support`. If the requirements do not say who the users are, ask. Then:
   - **Older phones matter (Tier 2: Safari 17–25, Chrome 114–124).** Menus, tooltips, popovers, dropdown selectors and date pickers open but are not positioned next to their trigger. Ask one question:
     - use BottomSheet or Dialog instead of DropdownMenu, MoreMenu, ContextMenu, Tooltip, Popover and the dropdown selectors (Recommended for mobile-first apps; a project shipped this through a live event)
     - load an anchor positioning polyfill behind `@supports`
     - accept overlays that are not positioned
   - **Even older phones matter (below Safari 17).** `light-dark()` is missing, so theme colors fall back. In 0.7.17 every `light-dark()` sits inside a token definition, so defining your theme's color tokens with plain values (one color scheme) in `defineTheme` brings the colors back. Check this again after an upgrade.
   - **Mobile web.** The app owns the viewport `<meta>`. With `interactive-widget=resizes-content`, Chrome on Android shrinks the page for the keyboard, so bottom-anchored content stays above it.
   - Record the choice in the doc's support line (§4).
7. **Check**:
   - Run `<astryx> doctor`. It exits 1 only when a check fails; warnings, such as a button with no action, still exit 0.
   - Run the build and typecheck gates from the config.
   - Start the app on the QA port and look at one page.
   - Offer to add `{"name": "design", "run": "<astryx> doctor"}` to `gates`.

Notes:
- pnpm may hold back new releases (`minimumReleaseAge`). If an exemption is needed, apply it to the whole `@astryxdesign/*` scope, never to some packages only. A partial exemption installs packages from different releases side by side. Explain this trade-off and let the user decide.
- Astryx also publishes a Claude Code plugin (marketplace `meta/astryx`) and a computer-level skill (`init --user`). Both are user-level, so mention them only if the user asks.

## 3b. shadcn/ui

`<shadcn>` below is `pnpm dlx shadcn@latest` for pnpm, `npx shadcn@latest` for npm, `yarn dlx shadcn@latest` for yarn, and `bunx --bun shadcn@latest` for bun.

1. **Read the installed CLI's options**: `<shadcn> init --help`. In CLI 4.x:
   - `-d` is described as `--template=next --preset=base-nova`, so the default is base `base` (Base UI) with preset `nova`.
   - The other bases are `radix` and `aria`.
   - The built-in presets are `nova`, `vega`, `maia`, `lyra`, `mira`, `luma`, `sera` and `rhea`.
   - If the help says otherwise, trust the help.
2. **Preset**: ask one question.
   - `nova`, the CLI default (Recommended)
   - another built-in preset
   - paste a code made at https://ui.shadcn.com/create ("Other"). Previews live there.
   A `--preset` argument skips the question.
3. **Base library**: ask one question, with the CLI default first:
   - `base` (Base UI)
   - `radix`
   - `aria` (React Aria)
4. **Init**, with every choice as a flag and stdin closed, so an unexpected prompt fails instead of hanging:
   ```bash
   <shadcn> init -t <template> -b <base> --preset <preset> -y < /dev/null
   ```
   - It writes `components.json` and `lib/utils.ts`, adds one component (`button`) and updates the global CSS.
   - If it still stops for input, ask the user to run the same command with `! <command>`.
5. **Record**:
   - `<shadcn> preset resolve --json` gives a short `code` that reproduces the look (for example `b2fA`). Save it as `designSystem.preset`.
   - `<shadcn> info --json` gives the framework, the Tailwind version, the base, the paths and the installed components, for the doc.
6. **Agent tools**: ask one question with `multiSelect: true`:
   - CLI only (Recommended)
   - MCP for Claude Code: `<shadcn> mcp init --client claude` writes `.mcp.json` into the project
   - the official skill: `<pm dlx> skills add shadcn/ui` writes skill files
   Never edit `~/.codex/config.toml`. Codex uses the CLI (`docs`, `view`, `search`, `add`, `info`).
7. **Check**: run the build and typecheck gates.

## 3c. Keep the current library, or another one

- Install nothing unless the user asks. If they ask, follow the library's official install guide for the installed framework.
- Record it as `library: "other"` with its display name in `name`.
- In the doc, write how to install it, how to find components and where the tokens live.

## 4. Write the design system doc

- Path: `designSystem.doc`, default `design/system.md`.
- Template: `${CLAUDE_PLUGIN_ROOT}/templates/<language>/design-system.md`. Fill every `<...>` with real values:
  - the version from `package.json`
  - the theme or preset
  - the lookup commands
  - where tokens live: CSS variables, the token module, `components.json`
  - supported browsers, and the components avoided or replaced for older ones (§3a step 6)
  - fonts: names, weights and where they are served from. For Korean, self-host a subset of the weights the app uses rather than the whole family. If a design tool cannot load the font for automated edits, note the fallback font and the switch order (wireflow `references/design-tools.md`, Fonts)
- If the doc already exists, update only the summary values and keep everything else. Show the diff.

## 5. Update the config and render

- Set `designSystem` in `.harness/config.json`:
  ```json
  "designSystem": { "library": "astryx", "theme": "neutral" }
  ```
  Add `preset` for shadcn/ui, `name` for `other`, and `doc` only when it is not the default.
- Re-render:
  ```bash
  python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render.py" --project "$(git rev-parse --show-toplevel)"
  ```
  The `AGENTS.md` block and the dev-harness doc then carry the design system rules (§5 of the doc).

## 6. Report

- What was installed, with versions, and the theme or preset.
- Files changed.
- How to look things up from now on: the lookup command, and the doc path.
- What was not verified, and the command to verify it.
- Next steps:
  - the first screens with `/lofo-dev-harness:wireflow`
  - for Astryx, `<astryx> build "<screen>"`
- Offer to commit on the branch. Do not commit without a yes.

## Changing it later

| Change | Astryx | shadcn/ui |
|---|---|---|
| Theme | `<add> @astryxdesign/theme-<slug>`, then `<astryx> theme add <slug>`, then update `designSystem.theme` | `<shadcn> apply <preset> --only theme`, then update `designSystem.preset` |
| Upgrade | Move every `@astryxdesign/*` package to the same release, run `<astryx> upgrade --from <old Core version> --apply`, then re-run `init --features agents --agent-docs-path AGENTS.md` | Look at `<shadcn> add <component> --diff` before overwriting a local edit |
| Customize a component | Prefer tokens and `defineTheme`. Use `swizzle` only if needed, and log it in the doc | Edit the copied file, and log it in the doc |
