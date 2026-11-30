# Mirroring a wireflow into a design tool

The design tool shows the same screens, arrows and review marks as the flow JSON, so the user can review visuals and UX in one place. Until visual design starts, the flow JSON is the source of truth; after the stage gate the user may move it to the design tool (`integrations.designSource: "tool"`, see the wireflow skill §8–§9).

## Rules for every tool

- **Frames**: one frame per screen, named `<number> <title>`, for example `03.01 신청서`. Group frames by stage in flow order: one row or section per stage. Put variants (empty, loading, error, success) next to their main screen.
- **Arrows**: draw each action from the element that triggers it (or the frame edge) to the target frame. Add numbered labels along the scenario the user is reviewing. Mark a `to: null` action with a red "?" stub instead of guessing a target.
- **Review marks**: small labels next to each frame, with the same meanings and colors as the HTML board.

  | Mark | Color | Source in the flow |
  |---|---|---|
  | 기획 근거 / Rationale | teal | `rationale` |
  | 결정 대기 / Open decision | amber | `decisions` with `status: open` |
  | UX S1–S4 | red, orange, yellow, gray | `issues` with `status: open` or `accepted` |
  | 수정 요청 / Change request | pink | `requests` with `status: open` |
  | AI 추정 / AI inferred | purple, dashed frame border | `origin: inferred` |

- **Separate layer**: put arrows and marks in their own layer, section or group named "UX review". It can then be hidden for a pure visual review.
- **Images**: export each screen frame as PNG to `<docs.flows>/images/<flow id>/<screen id>.png`. Set `image` on that screen in the flow. The HTML board can then switch between wireframe and design.
- **Privacy**: `design.ref` holds only a file key, page or frame name. Never put a local path or a personal account in the flow.
- **Changes**: with `designSource: flow`, edit the flow JSON first, then update the tool; when the user changes something in the tool directly, copy it back into the flow before the next review round. With `designSource: tool`, edit the tool first, then align the flow JSON with the same IDs.

## Figma

Use the Figma plugin or MCP server for Claude Code.

- **Skills to load first**:
  - always load `figma:figma-use` before any `use_figma` call
  - in FigJam, load `figma:figma-use-figjam`
  - when composing screens from a design system, use `figma:figma-generate-design`
- **Arrows**:
  - Figma Design files: put frames inside one Section per stage and draw arrows as vector lines with arrowheads. Design files have no native connectors.
  - FigJam: use native connectors between frames.
- **Review marks**: use native annotations on the frame when the API offers them, with the mark name and text. Otherwise, use small auto-layout label frames in the "UX review" section.
- **Images**: export frames to PNG, for example with the screenshot or export tool, into the images folder.
- **Permission**: a Figma file is cloud content. Writing to it is an external write, so confirm with the user before the first write. Never overwrite frames you did not create without asking.
- **Fonts**: `use_figma` runs in Figma's own environment, which may fail to load a font that is installed only on the user's computer (a Korean font such as Pretendard, for example). Before writing text, call `figma.loadFontAsync` for every font the file's text styles use. If one fails:
  1. Tell the user. Never swap fonts silently.
  2. Draw with a font the environment can load that covers the same script (for Korean, `Noto Sans KR`).
  3. Switch the file back with the font-swap development plugin, run from the Figma desktop app, which sees local fonts. Copy `${CLAUDE_PLUGIN_ROOT}/templates/figma/font-swap/` into the project (for example `design/figma-plugins/font-swap/`), set `DESIGN_FONT` and `AUTOMATION_FONT` at the top of `code.js`, then in the desktop app: Plugins → Development → Import plugin from manifest.
  4. From then on: "Switch to the automation font" before an automated edit, "Switch to the design font" after it. Write this order in the design system doc.
- **Library fonts**: a design system's community Figma file may use a font without your script's glyphs. Astryx's text styles use Figtree, which has no Korean. In your copy of the file, switch the text styles to the font the app uses before drawing screens.

## Pencil (`.pen`)

- **Access**: `.pen` files are encrypted. Never Read or Grep them; use only the Pencil MCP tools.
- **Instructions**: read the Pencil MCP's own instructions first (`read_skill`). Follow its schema for `execute`.
- **Layout**: same as above. Use frames per screen grouped by stage, arrow or connector nodes, and label nodes for marks inside a "UX review" group.
- **Images**: export frame images to the images folder when the tool supports it.
- **Permission**: Pencil files are local, so no confirmation is needed. Ask before restructuring or deleting existing frames.

## Any other tool

This covers tools such as Sketch, Penpot, Framer, Adobe XD and paper sketches.

- **Images**: export each screen to the images folder and set `image`. The HTML board then becomes the review surface for the real design, with the same arrows and marks.
- **Comments**: if the tool has comments or annotations, mirror open issues and change requests there by screen number.
