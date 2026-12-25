# Design system (`design-system`)

[About the harness](../../README.en.md) · [한국어](README.md)

The full procedure Claude follows is in [`SKILL.md`](SKILL.md).

Start a project on a real design system in a few minutes, so screens built by Claude and Codex share one look.

| | [Astryx](https://astryx.atmeta.com/) | [shadcn/ui](https://ui.shadcn.com/) |
|---|---|---|
| What it is | Meta's open source React design system (MIT). Ready themes, page templates, and a CLI built for coding agents. Beta (0.x) | Components copied into your project, on Tailwind (MIT). Presets, MCP and an official skill. Stable |
| Recommended when | A new or starter-only React 19 project | Screens already built with Tailwind, React older than 19, or stability first |

- **Recommendation by situation**: a library already in use is kept, and nothing is migrated unless you ask. Other libraries (MUI, Mantine, Chakra UI and others) are recorded as `other` and get generic rules.
- **Install with the library's own CLI**, after showing you the plan:
  - Astryx: core and CLI pinned to an exact version, agent docs in `AGENTS.md`, a theme, then the layer-ordered global CSS and `<Theme>`, a browser support decision (older Safari places menus and tooltips without CSS anchor positioning), then `astryx doctor`
  - shadcn/ui: `shadcn init` with the template, base and preset passed as flags, then the preset code is recorded
- **One copy of the agent docs**: Astryx writes its block into `AGENTS.md` only (`--agent-docs-path AGENTS.md`), next to the harness block. `CLAUDE.md` imports it, so Claude and Codex read the same text.
- **Rules everywhere**:
  - `AGENTS.md` says to build screens from the design system's components and tokens, and to look a component up before writing a new one.
  - `docs/dev-harness.md` §5 carries the library's rules.
  - `design/system.md` records the version, theme, tokens, customizations and missing components.
- No user-level settings or hosted MCP servers are added unless you ask.
