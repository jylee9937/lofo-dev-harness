# lofo-dev-harness

**A Claude Code plugin for building the service or tool you want, the same way every time, from planning to release.**

AI writes code fast, but it also tends to skip the design, ship without checking, and repeat the same mistakes. This harness puts an order of work and a set of checks into your project to cut that down. Claude Code leads, and Codex can share the implementation and review.

- **Bring it to every new project.** Answer a few questions and it generates rules and settings for your stack.
- **People decide.** Approving a design, committing and deploying wait for the user's confirmation.
- **It improves through use.** Problems met while running side projects become rules and hooks.

I built it for every new service I make, and keep refining it so that anyone can use it to build their own.

[한국어](README.md)

## Install

You need Claude Code, git and Python 3.8 or later.

```
/plugin marketplace add jylee9937/lofo-dev-harness
/plugin install lofo-dev-harness@lofo-dev-harness
```

The [Codex CLI](https://github.com/openai/codex) and the GitHub CLI (`gh`) are optional. Without Codex, the harness runs on Claude alone.

## Get started

1. Run [`/lofo-dev-harness:init`](skills/init/README.en.md) in your project and answer the questions.
2. Start each piece of work with `/lofo-dev-harness:start-task`.

```
/lofo-dev-harness:start-task let members create a meetup and take sign-ups
```

`start-task` creates the branch and tells you which stage the work starts at.

## Workflow

| Work | Order |
|---|---|
| New feature | planning → screen design → visual design → technical design → development → QA → security gate → release |
| Design change | update the design → approve → code → design comparison → release |
| Bug | reproduce and classify → confirm the cause → fix → QA → release and check live |

Working from issues, classifying bugs and the PR formats are in [Workflow](docs/workflow.en.md).

## Skills

Call each one as `/lofo-dev-harness:<name>`.

| Skill | Use it when |
|---|---|
| [`init`](skills/init/README.en.md) | you install the harness in a project or change its settings |
| [`start-task`](skills/start-task/SKILL.md) | you start a new piece of work |
| [`wireflow`](skills/wireflow/README.en.md) | you design and review screens and flows before building them |
| [`design-system`](skills/design-system/README.en.md) | you pick and install a design system |
| [`codex-delegate`](skills/codex-delegate/SKILL.md) | you hand implementation, review or diagnosis to Codex |
| [`security-gate`](skills/security-gate/README.en.md) | you touched login, permissions, payments or personal data, or are about to launch |
| [`correct`](skills/correct/README.en.md) | you want the repository to stop a mistake that keeps coming back |

It also installs [hooks](hooks/README.en.md) that remind Claude of a rule when it applies. Turn on the stage gate and they block skipped steps too, such as building a screen before its design is approved.

## Status

- **Ready**: collaborative mode, where the user confirms each stage. Next.js, Vite, Supabase, Firebase and Vercel have their own rules; other stacks get general ones.
- **Planned**: a design system of its own, a QA module, autonomous mode, and rules for more stacks

The reasoning behind the design is in the [design document](docs/design.ko.md) (Korean).

## Development

```bash
python3 -m unittest discover -s tests   # tests (the Figma plugin test needs node)
claude plugin validate . --strict       # plugin check
claude --plugin-dir .                   # try it from a local checkout
```

## Credits and license

The screen review idea came from [wireflow-review](https://github.com/JeongK7998/wireflow-review), and the idea for `correct` from [pstack](https://github.com/cursor/plugins/tree/main/pstack) (MIT, by Lauren Tan). The code and text here are written anew.

[MIT](LICENSE)
