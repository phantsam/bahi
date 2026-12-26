# The last real bills: a clean test for version 3

Version 2 missed the mark for wrong values on the 60 bills of `bench/new`, so there is a version 3. It learned from all real bills before. These bills are new to it. The rules below were committed on 26 Dec 2026, before any of the pictures was looked at.

**Where they come from.** The same public collection as `bench/new`. 160 pictures were drawn with `random.Random(20261227)` from the 622 that were not in the first draw (`draw.json`).

**Which ones count.** All that are not

1. a repeat: the same bill as one of the 194 bills that we had before, or as one earlier in the draw (found by supplier, bill number, date and total);
2. something else than a bill for goods with GST: a stock list, a payment receipt, an order, a credit note;
3. a picture on which a person cannot read the bill at all.

Every excluded picture is listed with its reason in `excluded.tsv`. A bill is never left out because it looks hard.

**Order of the steps.** Version 3 is frozen first (git tag `frozen-3`). Then the labels are written from the pictures, by the same rules as in `bench/real/README.md`, and committed. Only then does Patram read the first page. Every version is scored once. Whatever comes out stays in every text.

**Pass marks**, unchanged: at least 85% of the values taken, at most 0.5% of the taken values wrong, at least 50% of the bills without a question.
