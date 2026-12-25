# Screen design and UX review (`wireflow`)

[About the harness](../../README.en.md) · [한국어](README.md)

The full procedure Claude follows is in [`SKILL.md`](SKILL.md).

[![Wireflow review board: screens grouped by stage, a highlighted journey with numbered arrows, and the review panel for one screen](../../docs/images/wireflow-board.png)](../../docs/images/wireflow-board.png)

- **One source file per user goal**: `design/flows/<id>.flow.json`. It holds:
  - screens and their variants (empty, loading, error, success)
  - actions and scenarios
  - per-screen review marks: planning rationale, UX conditions, open decisions, UX issues (S1–S4) and change requests
  Screens the requirements do not ask for are marked *AI inferred*. Schema: [`schemas/flow.schema.json`](../../schemas/flow.schema.json). Example: [`examples/flows/study-group.flow.json`](../../examples/flows/study-group.flow.json).
- **`python3 scripts/flow.py check`** catches:
  - broken links and destinations not designed yet
  - unreachable screens and dead ends
  - loops with no way to finish
  - error screens without recovery, and missing empty or validation-error states
  - scenarios that do not match the arrows
- **`python3 scripts/flow.py build`** writes a single self-contained HTML board with no network or dependencies. On the board you can:
  - highlight a journey with numbered arrows
  - open a screen's marks
  - switch between wireframes and exported design images
  - write change requests per screen and copy them as one block for the AI
- **Design tools**: the same screens, numbers, arrows and marks are drawn in Figma or Pencil. For any other tool, exported screen images appear on the board.
- **Stage gate**: screen design passes when checks show no S1/S2, every decision is settled, and the user has reviewed the board.
- **Source of truth by stage**: the flow file leads until visual design starts. After the stage gate the skill asks whether to move the source of truth for how screens look to the design tool (`integrations.designSource: "tool"`). From then on a screen change goes design tool → flow file → code → check against the design. Urgent fixes during a live event may ship code first, with a handoff note to align the design afterwards.
- **Figma fonts**: Figma automation may not load a font installed only on your computer. Claude then draws with a fallback, and a small development plugin (`templates/figma/font-swap/`) switches the file back in the Figma desktop app.
