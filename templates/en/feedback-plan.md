# Feedback plan: <where and when it came from> (<YYYY-MM-DD>)

Branch `<branch>`. <One line on the situation: a real trial, a rehearsal, day one of an event>. Goal: <what ships by when>.

## Decided

D numbers continue across the whole project. Ask what needs deciding one question at a time with the recommendation first, then fill in "Decision".

| # | Feedback | Decision |
|---|---|---|
| D<n> | <one line, as received> | <the user's decision and date. If still open: "to ask: <question>"> |

## Defaults chosen without asking (tell me if any is wrong)

| # | What | Chosen | Why |
|---|---|---|---|

## Live data to change (after the user confirms)

| Path | Current value | New value | How to restore |
|---|---|---|---|

Never put personal data in this table.

## Work order

1. <code, design and flow file changes, with their D numbers>
2. Gates, e2e, and the security gate if needed
3. Deploy order (dev-harness doc §9): database first → merge → check the live site
4. Apply the live data changes → one line in the handoff
