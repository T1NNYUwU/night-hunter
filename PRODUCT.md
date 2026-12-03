# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Primary: the senior-project advisor and examination committee, watching the site projected on a screen
during the project presentation (and opening it afterwards). Their job: understand what the game is,
what was tested, and whether the results hold up, quickly and from a distance.
Secondary: the project team, pulling figures and tables into the written report.

## Product Purpose
The research site for **7 Nights Hunter**, a co-op horror game on Roblox (1–4 players, 7 nights in a
mansion) built as a computer-science senior project. The hunter is blind: it hears sound and guesses
which room players are in. The site shows how well each hunter brain guesses and catches, against
simulator bots and against real players, with replays of real nights.
Success: a committee member understands the game, the question and the main result within the first
minute of the presentation, and can drill into the evidence when asked.

## Positioning
A game that is also an experiment: the same hunter brains run in the live Roblox game and in a
deterministic simulator, and every night is logged so the site can replay what the hunter heard and
believed. Results are paired, seeded comparisons with confidence intervals, not anecdotes.

## Operating Context
- Shown on a projector during the presentation: text must read from the back of a room.
- Backend: FastAPI on Render (free tier, sleeps when idle; first load can take ~30–50 s), Neon Postgres.
- Pages: overview, runs (real players vs simulator), compare, full report, replay of one night.
- Content language: Thai, with English brain names (Rule, Belief, POMCP, POMCP + player model,
  Random (floor), Oracle (ceiling)).

## Capabilities and Constraints
- Static HTML/CSS/JS served by the backend, no framework, no build step.
- Must stay a readable research dashboard: charts, tables, confidence intervals.
- Do not use Resident Evil names, logos, characters or images; mood and visual language only.
- Third-party reference images in docs/theme stay out of the public site and repo.

## Brand Commitments
- Name: 7 Nights Hunter. Signature mark: the sound ring (the hunter hears, it does not see).
- Game art direction (docs/theme.md, private): dark mansion, cold moonlight, small warm lamps,
  dark wood, old marble, black iron, tarnished brass, dull blood-red carpet.
- The user asked for survival-horror mood in the spirit of a horror-game landing page (collage, pinned
  photos, clippings, big condensed type).

## Evidence on Hand
- Live data: /v1/report (sim experiment main@aa21321, 9,600 nights; 42 real-player nights), /v1/runs,
  replays of schema-2 nights.
- Real game screenshots: requested from the team, not yet provided. Do not fabricate game imagery.
- Roblox place id 137354108090781 (link to play).
- No testimonials, press or player counts beyond what the backend reports.

## Product Principles
1. The result first: the committee must see the main finding without scrolling or explaining.
2. Honest numbers: every figure says what it compares to and how sure it is; small real-player data is
   labelled as small.
3. The game is the context: the story of the blind hunter frames the research, briefly.
4. Readable from the back of the room before it is atmospheric.

## Accessibility & Inclusion
Projector use: large type, high contrast, colour never the only carrier of meaning (brain colours
always come with names). Respect reduced motion.
