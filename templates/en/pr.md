<!--
Pick the one format that matches the commit type (feat · fix · chore). docs, refactor and test use the chore format.
- With an issue, start the body with `Closes #n` (this PR finishes it) or `Refs #n` (an intermediate PR).
- Keep an "(optional)" section only when there is something to say; otherwise delete it with its heading. Drop "(optional)" from the headings you keep.
- "Verification" lists only what was really run. Keep failures and skips too, with the numbers and the reason.
-->

# feat

## Why

<Two or three sentences: what does not work or is awkward today, and what this PR improves>

## What changed

- `<file or feature>`: <what is different, and why when that is not obvious>

## Scope (optional)

- <what was left as is or left out on purpose, and why>

## Tradeoffs (optional)

- <what this choice gives up>

## Blast radius (optional)

<who is affected, and whether existing users or data need anything>

## Verification

- `<command>`: <result with numbers>
- <what was tried by hand>: <what was seen>

# fix

## Problem

<when it goes wrong, what goes wrong, and the cause>

## Change

<what was changed and how, and which behavior stays the same>

## Scope (optional)

- <what was not fixed on purpose, and why>

## Blast radius (optional)

<who is affected, and what happens to data that is already wrong>

## Verification

- <how the problem was reproduced>: <result before and after the fix>
- `<command>`: <result with numbers>

# chore

## Why

<One or two sentences: why this cleanup or setting change is needed>

## What changed

- `<file or setting>`: <what is different>

## Scope (optional)

- <what was left as is on purpose, and why>

## Blast radius (optional)

<people or environments that behave differently, and anything to reinstall or set up again>

## Verification

- `<command>`: <result with numbers>
