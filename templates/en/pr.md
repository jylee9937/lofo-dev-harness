<!--
Pick the one format that matches the commit type (feat · design · fix · chore). docs, refactor and test use the chore format.
- With an issue, start the body with `Closes #n`. One PR finishes one issue. `Refs #n` is for the exception that has to be split, such as releasing the database first. Never put an epic's number after `Closes`.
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

# design

## Why

<one or two sentences: what was awkward about the screen and what gets better>

## Changed screens

- <screen>: <what looks different, with before and after pictures>

## Design comparison

- Design: <link to the approved design and the date it was approved>
- Result: <the same, or what differs and why. Whether the main design screens are aligned too>

## Scope (optional)

- <screens or behavior left as is on purpose>

## Blast radius (optional)

<other screens that use the same components, who is affected>

## Verification

- `<command>`: <result and numbers>
- <viewports checked>: <what was seen>

# fix

## Problem

<when it goes wrong, what goes wrong, and the cause>

## Change

<what was changed and how, and which behavior stays the same>

## Scope (optional)

- <what was not fixed on purpose, and why. Issue numbers for policy or design changes that were split off>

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
