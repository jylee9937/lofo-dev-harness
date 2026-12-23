<!--
Pick the one format that matches the type of work (feat · fix · chore). docs, refactor and test use the chore format.
Leave this note and the type line (`# feat` and so on) out of the issue.
- Keep an "(optional)" section only when there is something to say; otherwise delete it with its heading. Drop "(optional)" from the headings you keep.
- Under "To do", keep only the stages this work needs.
- Do not make up what was not checked. If it is unknown, write "not known yet".
- Keep secrets, personal data and the details of an unfixed security hole out of public issues.
-->

# feat

## Goal

<One or two sentences: what and why, and what is different when it is done>

## Decided

- <Decisions with dates. Leave empty at first and add them as they are made>

## Done when

- <what the user can do once this is finished, in a sentence that can be checked>

## To do

- [ ] Planning: requirements and acceptance criteria
- [ ] Screen design: wireflow and UX review
- [ ] Visual design: mockups and design review (in the design tool or with the design system)
- [ ] Technical design
- [ ] Development
- [ ] QA: gates and e2e
- [ ] Security gate
- [ ] Release

# fix

## What happened

<When, where, doing what, and what went wrong. Error messages word for word. Who is affected and how badly>

## Steps to reproduce

1. <In order. If it could not be reproduced, say so and list what was tried>

## Expected behavior

<What should have happened>

## Cause (optional)

<The confirmed cause and its evidence (file, log). If it is still a guess, say so>

## Suggested fix (optional)

<How to fix it, and any workaround for now>

## To do

- [ ] Confirm the cause
- [ ] Fix, with a test that catches this bug
- [ ] QA: gates and e2e
- [ ] Security gate
- [ ] Release

# chore

## Why it is needed

<One or two sentences: what is awkward or risky today>

## What to change

- <file or setting, and how it changes>

## What stays (optional)

- <what this work leaves alone, and why>

## To do

- [ ] Change
- [ ] QA: gates and e2e
- [ ] Security gate
- [ ] Release
