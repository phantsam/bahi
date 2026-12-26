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

## What came out (written before Patram read the first page)

- 70 of the 160 pictures are bills that count. 90 are left out: 64 show a bill that we had before, 19 a bill (or another page of it) that came earlier in the draw, 3 are pages of a list printed by the buyer's own program, 2 are stock lists, 2 are credit notes.
- `labels.tsv` holds the values, `pages.tsv` says which picture each bill is.
- An AI model looked at the picture of every bill and wrote the values. No person has checked them. All GST check digits are right and all sums fit.
- Bill numbers and dates have no check of their own. A small text reader went over the pages, and where it did not find the number or the date that is in `labels.tsv`, the model looked at the picture again. No value had to be changed.
- `last-055` and `last-056`: the supplier's GST number is printed over, or too blurred to read. It is marked `?` and not scored.
- `last-026`: a credit note of 163.00 is set off on the bill. Both the value of the bill (250.00) and the amount to pay (87.00) count as right.
- `last-028`: 692.96 and 693.00 are both printed as the taxable value, both count. `last-035`: the letters behind "SL" can be read "T0" or "TO", both count.
- `last-043` prints no GST number of the supplier. `last-008` and `last-029` are cut off at the right edge, the total stands in words or elsewhere on the page. `last-053` is the last page of a longer bill.
- `last-003` and `last-006` are titled "Delivery Chalan", but carry a bill number, a due date, taxes and an amount to pay, so they count as bills.

**What this test can show and what not.** The same as for `bench/new`: the bills are new, but they come from one pharmacy and mostly from suppliers whose printed forms the program has met before. It says little about shops in other trades.
