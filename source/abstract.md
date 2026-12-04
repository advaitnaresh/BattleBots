# Inside the BattleBox
## An Illustrated Atlas of BattleBots Weapon Performance

**Main question:** Which weapon types win and score knockouts most often?

**Advait Jishnani (AJ4700)**  
**Information Visualization - Final Project Abstract**

Since first grade, when I first saw robots fighting, BattleBots has fascinated me. I later organized an entire BattleBots competition during my undergraduate studies. Horizontal and vertical spinners are my favorites, but **do they win or score knockouts more often?** Robot profiles separate weapon designs from match records, making that question difficult to answer fairly.

I will study **World Championship VII** using fight-level records from official BattleBots robot profiles and the championship bracket: competitors, weapon types, round, winner, outcome method, and knockout time where available. I will remove fights duplicated across opponents' profiles, standardize weapon categories, and report missing fields and sample sizes before comparing outcomes.

**This is a visualization problem** because weapon matchups have uneven sample sizes and the tournament branches across rounds; a win-rate ranking hides both. I propose **three linked views**: illustrated weapon cards, a matchup matrix with fight counts and win rates, and a tournament bracket linked to a knockout-time plot. Selecting a robot or weapon will highlight its fights without removing other comparisons. Color will encode knockout versus judges' decision consistently; position will encode round and elapsed time. Low-sample matchups will be marked.

The contribution is a **source-traceable visual atlas** connecting how weapons work to their observed performance within the tournament. Original illustrations will explain the machines; linked fight records will provide the evidence for each comparison. The goal is to reveal patterns without claiming that weapon type alone causes victories.

**Data sources:** [Official robot profiles](https://battlebots.com/robots/) and [World Championship VII bracket](https://battlebots.com/bracket/). The number of eligible fights will be reported after the data audit.

**Sketch note:** The concept sketch in the PDF shows layout and interaction only; it does not contain observed match values.
