# New real bills: a clean test for version 2

Version 2 learned from the 101 bills in `bench/real`. These bills are new to it. The rules below were committed on 26 Dec 2026, after version 2 was frozen (tag `frozen-2`) and before any of the pictures was looked at.

**Where they come from.** The "Medical Bills Dataset" by dhruvasingh on Kaggle, folder `archived/train/images` (742 pictures), the same public collection from which `rajdeepsingh67/indian-pharmacy-invoices` was made. 120 pictures were drawn with `random.Random(20261226).sample(sorted names, 120)`.

**Which ones count.** In the order of the draw, the first 60 that are not

1. a repeat: the same picture, or the same bill photographed again, as one of the 134 bills that we had before or as one earlier in the draw (found by comparing small versions of the pictures in four rotations, then by supplier, bill number and date);
2. something else than a bill for goods with GST: a stock list, a payment receipt, an order, a credit note;
3. a picture on which a person cannot read the bill at all.

Every excluded picture is listed with its reason in `excluded.tsv`. A bill is never left out because it looks hard.

**Labels.** Written from the pictures by the same rules as in `bench/real/README.md` and committed before Patram reads the first page. A script checks the GST check digits and the sums; where they do not fit, the picture is looked at again.

**Pass marks**, the same as for the real bills in `PLAN.md`: at least 85% of the values taken, at most 0.5% of the taken values wrong, at least 50% of the bills without a question. Both versions are scored once.
