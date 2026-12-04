# Inside the BattleBox — 6-minute presentation guide

**Presenter:** Advait Jishnani  
**Format:** One optional title slide, followed by the live dashboard  
**Before starting:** Open the dashboard on a laptop, reset the chart selection, set Stage to All recorded fights, and close other tabs. Allow a hosted app to load before presenting. Keep the local version ready as a backup.

## 0:00–0:45 · Motivation and question

[Show the title slide or the dashboard header.]

“Hello everyone, my name is Advait Jishnani, and my final project is called **Inside the BattleBox**.

I have been fascinated by BattleBots since first grade, when I first saw robots fighting. Later, I even organized a BattleBots competition during my undergraduate studies. I have always thought vertical and horizontal spinners were especially cool, and that made me curious: **How do different weapon designs compare in fight outcomes and knockout results?**

The goal of this project is to help fans and builders explore that question visually, while seeing enough context to avoid treating a small sample or a single weapon feature as proof of superiority.”

## 0:45–1:25 · Data and scope

[Point to the match count and filters.]

“I assembled fight records from official World Championship VII robot profiles and combined duplicate reports of the same fight. The current dashboard includes **127 recorded fights** from episodes 701 through 719. I use the profile’s original weapon description and group it into broader families so that we can compare designs.

This is an exploratory subset, not a complete verified season census. The source extraction covers 48 of 50 profiles, and some weapons remain unknown. Four fights involving Starchild were excluded from the analysis when I removed the unclassified category; the original observations are retained. The stage labels are inferred from episode numbers and still need verification against the official bracket.”

## 1:25–2:45 · 3D design lab

[Scroll to “Get to know the weapons.” Select **Vertical spinner**.]

“The first part is an interactive 3D design lab. Selecting a weapon family gives the audience a spatial view of the mechanism and also filters the fight data below. These are illustrative mechanical archetypes, not exact measured models of the competing robots.

[Drag to rotate the model. Select **Explode**, then turn it off. If available, select **Drum spinner** under Architecture.]

“I can rotate the model to inspect the geometry, and the exploded view separates components so the structure is easier to see. Within a broad family, I can also examine different architectures. This addresses a key piece of feedback: grouping designs makes comparison possible, but can hide distinctive variants that may matter.

[Select **Horizontal spinner**.]

“Switching to horizontal spinner changes the model and the linked filter. The orange component helps direct attention to the weapon, while the labels and text provide context beyond color.”

## 2:45–4:20 · Linked evidence and findings

[Use **Clear selection**, then scroll to **Weapon family outcomes**.]

“Now I can compare the families using a two-dimensional bar chart. I use a common baseline and bar length because position and length make the rates easier to compare than the apparent size of objects in 3D. Each label shows both the percentage and the number of wins and appearances.

In this subset, vertical spinners recorded **66 wins in 113 robot appearances**, or about **58.4%**. Horizontal spinners recorded **13 wins in 28 appearances**, or about **46.4%**. The sample sizes are quite different, and some robots fought repeatedly. A fight between two robots in the same family contributes one win and one loss to that family’s appearance count.

[Click the **Vertical spinner** bar. Point to the highlighted bar and the updated match count, then the outcome and matchup views.]

“Selecting the bar updates the other views while keeping the comparison visible. The outcomes chart shows how the selected fights ended, and the matchup matrix shows wins by the row family against the column family. A zero in the matrix means no recorded wins in that direction; it does not necessarily mean there were no fights.

[Point to “Inside the weapon families.” Hover over a bar if useful.]

“This variant view keeps the original profile descriptions, so we can look beyond a single family label. The fight explorer below also links each result back to the available source profiles.”

## 4:20–5:20 · Design principles and interpretation

[Point to a chart, then the 3D lab.]

“The design combines two kinds of views for different tasks. The 3D model helps people understand physical structure and inspect parts; the 2D charts support more precise numerical comparisons without perspective distortion and occlusion. That choice connects to the course material on perceptual effectiveness and using 3D when the task benefits from spatial structure.

The filters and linked views follow overview, filtering, and details on demand. Labels and counts add context alongside color, and the model has text descriptions when the 3D view cannot be displayed. The important interpretation is that these results are descriptive: opponent selection, individual robot design, driving, repairs, and small samples can all affect the outcome. The chart cannot establish that weapon type caused a win.”

## 5:20–6:00 · Contribution and close

[Return to the overview or title.]

“My contribution is an illustrated, source-linked way to connect robot mechanics with recorded fight outcomes. Rather than stopping at a ranking, the dashboard lets viewers move from a weapon family to its variants, matchups, and individual fights.

The next steps are to complete and verify the source coverage, validate tournament-stage labels, and test the experience with users. Thank you.”

## Rehearsal notes

- Target about 6 minutes; take 5–10 seconds to let each selected view update.
- If you only have 5 minutes, shorten the explanation of the matrix and the design principles; keep the research question, one 3D interaction, one linked chart selection, one finding with its denominator, and the limitations.
- If the 3D model is slow, describe the selected model and continue to the charts. Do not spend the presentation troubleshooting.
- Do not use the older interactive slide deck for numerical claims until it is refreshed: it was made before the 127-fight dataset and can show outdated values.
