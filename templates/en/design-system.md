# Design system

> Read this before building screens. The harness rules are in §5 of the dev-harness doc. This doc holds only this project's actual values.
> First written by `/lofo-dev-harness:design-system`. When a value changes, update this doc and `designSystem` in `.harness/config.json` together.

## Summary

- Library: <name> <version>
- Theme or preset: <value>
- Chosen on: <YYYY-MM-DD>
- Why: <one line>
- Supported browsers: <target devices and browsers, and components avoided or replaced for older ones>
- Fonts: <font names and weights, where they are served from; the fallback font used for automated design-tool edits and the order to switch>

## Finding components

1. <command to find pages and blocks; delete this line if there is none>
2. <command to find components>
3. <command to read the installed version's docs>

## Tokens

| Kind | Where | Example |
|---|---|---|
| Color | <CSS variables, token module> | <example> |
| Spacing | | |
| Type | | |
| Radius and shadow | | |

Use only tokens in code. Never write raw color, spacing or type values.

## Customization log

| Date | What | Why | How (token, theme extension, wrapper, copied source) |
|---|---|---|---|

## Missing from the design system

Components the screen design needed but the design system lacked, and what was used instead.

| Screen | Needed | Used instead |
|---|---|---|

## Upgrades

<steps for this library: the command to bump versions, the command to update code, refreshing the agent docs>
