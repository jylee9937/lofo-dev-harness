<!--
Pick the one format that matches the type of work (feat · design · fix · chore). docs, refactor and test use the chore format.
Big work that needs two or more issues is grouped with the epic format. An epic has no to-do list; its linked issues show the progress.
Leave this note and the type line (`# feat` and so on) out of the issue.
- Keep an "(optional)" section only when there is something to say; otherwise delete it with its heading. Drop "(optional)" from the headings you keep.
- Under "To do", keep only the stages this work needs.
- Do not make up what was not checked. If it is unknown, write "not known yet".
- Keep secrets, personal data and the details of an unfixed security hole out of public issues.
-->

# epic

## Goal

<One or two sentences: what and why, and what is different when the whole group is done>

## Decided

- <Decisions that span several issues, with dates. A decision about one issue goes on that issue>

## Done when

- <what the user can do once this is finished, in a sentence that can be checked end to end after every issue is closed>

## Issue order

1. #<number>
2. #<number> (after #<number that must finish first>)

# feat

## Goal

<One or two sentences: what and why, and what is different when it is done>

## Decided

- <Decisions with dates. Leave empty at first and add them as they are made>

## Done when

- <what the user can do once this is finished, in a sentence that can be checked>

## Before starting (optional)

- Must finish first: #<number>
- Touches: <folders, screens, DB tables, so that issues worked on at the same time do not overlap>

## To do

- [ ] Planning: requirements and acceptance criteria
- [ ] Screen design: wireflow and UX review
- [ ] Visual design: mockups and design review (in the design tool or with the design system)
- [ ] Technical design
- [ ] Development
- [ ] QA: gates and e2e, comparison with the design
- [ ] Security gate
- [ ] Release

# design

## What should look different

<which screen, what is awkward about it, and how it should look. Attach a picture of the screen today if there is one>

## Decided

- <decision and date>

## Done when

- <which screen looks how>
- The main design screens and the built screens match.

## What stays (optional)

- <screens or behavior this does not touch>

## Before starting (optional)

- Must finish first: #<number>
- Touches: <folders, screens, DB tables, so that issues worked on at the same time do not overlap>

## To do

- [ ] Screen design: only when the structure or navigation changes
- [ ] Visual design: update the design and get the user's approval
- [ ] Development
- [ ] QA: gates and e2e, comparison with the design, main design screens aligned
- [ ] Release

# fix

## What happened

<When, where, doing what, and what went wrong. Error messages word for word. Who is affected and how badly>

## Steps to reproduce

1. <In order. If it could not be reproduced, say so and list what was tried>

## Expected behavior

<What should have happened, and where that was decided (requirements, design, a decision). If it is written nowhere, ask the user first>

## Cause (optional)

<The confirmed cause and its evidence (file, log). If it is still a guess, say so>

## Suggested fix (optional)

<How to fix it, and any workaround for now>

## Split off (optional)

- #<number>: <what needs a policy or design change and is handled separately>

## Before starting (optional)

- Must finish first: #<number>
- Touches: <folders, screens, DB tables, so that issues worked on at the same time do not overlap>

## To do

- [ ] Reproduce and classify: a bug, or a policy or design change
- [ ] Contain it first: only when damage is happening now
- [ ] Confirm the cause
- [ ] Fix, with a test that catches this bug
- [ ] QA: gates and e2e
- [ ] Security gate
- [ ] Release and check the live site

# chore

## Why it is needed

<One or two sentences: what is awkward or risky today>

## What to change

- <file or setting, and how it changes>

## What stays (optional)

- <what this work leaves alone, and why>

## Before starting (optional)

- Must finish first: #<number>
- Touches: <folders, screens, DB tables, so that issues worked on at the same time do not overlap>

## To do

- [ ] Change
- [ ] QA: gates and e2e
- [ ] Security gate
- [ ] Release
