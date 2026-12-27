# The other grocery bills: a clean test for version 4

Version 3 missed all marks on the 54 bills of `bench/grocery`, so there is a version 4. It learned from these 54 bills and from all real bills before. The rules below were committed on 27 Dec 2026, before any of the new pictures was downloaded.

**Where they come from.** The same public collection as `bench/grocery`. All 99 photos that were not in the first draw, in an order shuffled with `random.Random(20261229)` (`draw.json`).

**Which ones count.** All that are not

1. a repeat: a bill that is among the 70 photos of the first draw, or earlier in this order, also when the photo shows another page of it (found by supplier, bill number, date and, where the page shows it, total);
2. something else than a bill for goods with GST: a stock list, a payment receipt, an order, a credit note;
3. a picture on which a person cannot read the bill at all.

Every excluded picture is listed with its reason in `excluded.tsv`. A bill is never left out because it looks hard.

**What is tested.** Version 4 (git tag `frozen-4`), and version 3 beside it on the same bills. Both use the same first readings of Patram; each takes its own closer looks.

**Order of the steps.** Version 4 is frozen first. Then the pictures are opened and the labels are written from them, by the same rules as in `bench/real/README.md`, and committed. Only then does Patram read the first page. The readings are committed, then both versions are scored once. Whatever comes out stays in every text, and version 4 is not changed after it.

**Pass marks**, unchanged: at least 85% of the values taken, at most 0.5% of the taken values wrong, at least 50% of the bills without a question.

**What this test can show and what not.** The bills are new, but they come from the same shop and mostly from suppliers whose forms version 4 has learned from. So it shows whether the changes hold on new bills of a trade that Bahi has met, not how it does in a third trade. For that, the first score of version 3 on `bench/grocery` stays the only evidence.
