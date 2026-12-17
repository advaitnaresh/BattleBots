# BattleBots data audit

The current dashboard dataset has 627 selected fights. It is a partial multi-season compilation, not a census of all BattleBots fights.

## Corrections incorporated

Uppercut is classified as a vertical spinner in the current dataset. Its original official weapon description is retained alongside the family. Sources: [official Uppercut profile](https://battlebots.com/robot/uppercut-2019/) and [robot history](https://battlebots.fandom.com/wiki/Uppercut).

Five documented 2015 Tombstone fights were incorporated following review of its weapon configuration. The Tombstone–Bronco knockout time remains blank because the available sources disagree. See `data/tombstone_2015_recoveries.json` for the entries and sources.

## Additional candidates identified

Fourteen historical fights have been reviewed and included; see `data/historical_profile_recoveries.json`. The 44 Pro League results are now included; 32 finish methods remain unknown. See `PRO_LEAGUE_2026_REVIEW.md` for source and classification details.

More observations can improve a descriptive comparison, but they cannot by themselves eliminate unequal schedules, repeated appearances by the same robot, differing robot configurations, or selection bias. Rates describe the included appearances and do not isolate a causal effect of weapon design.
