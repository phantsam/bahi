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

## What came out (written before Patram read the first page)

- The first 60 usable bills are found within the first 108 pictures of the draw. 48 were left out: 43 show a bill that we had before or that came earlier in the draw, 1 is page 2 of such a bill, 4 are credit notes. The collection holds many bills two or three times, so comparing pictures alone was not enough; the last repeats were found by supplier, bill number, date and total.
- `labels.tsv` holds the values, `pages.tsv` says which picture each bill is.
- An AI model looked at the picture of every bill and wrote the values. No person has checked them. All GST check digits are right and all sums fit.
- `new-025`: a folded corner hides both taxes and the total. `new-049`: the buyer's name is printed over the supplier's GST number. These values are marked `?` and are not scored.
- Three bills of Lavish Pharma are titled "Delivery Chalan", but they carry a bill number, a due date, taxes and an amount to pay, so they count as bills.

**What this test can show and what not.** The bills are new, but they come from the same pharmacy and mostly from suppliers whose printed forms the program has met before. It is a fair test of whether version 2 only learned the 101 bills by heart. It says little about shops in other trades.
