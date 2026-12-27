# Real grocery bills: version 3 in another trade

All real bills before came from one pharmacy. This test asks what happens in a trade that Bahi has never seen. The rules below were committed on 27 Dec 2026, before any of the pictures was looked at.

**Where they come from.** The [Indian Grocery Tax Invoice Image Dataset](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset) by Surajit Sadhukhan, CC BY 4.0: 169 photos of invoices of grocery wholesalers. 70 of them were drawn with `random.Random(20261228)` from the sorted file names (`draw.json`).

**Which ones count.** All that are not

1. a repeat: the same bill, or another photo of it, as one earlier in the draw (found by supplier, bill number, date and total);
2. something else than a bill for goods with GST: a stock list, a payment receipt, an order, a credit note;
3. a picture on which a person cannot read the bill at all.

Every excluded picture is listed with its reason in `excluded.tsv`. A bill is never left out because it looks hard. No picture is drawn to take the place of an excluded one.

**What is tested.** Version 3 (git tag `frozen-3`), without any change to how it reads and checks, and plain Patram beside it. Versions 1 and 2 are not run.

**Order of the steps.** The labels are written from the pictures, by the same rules as in `bench/real/README.md`, and committed. Only then does Patram read the first page. The bills are scored once. Whatever comes out stays in every text, and version 3 is not changed after it.

**Pass marks**, the same as for the pharmacy bills: at least 85% of the values taken, at most 0.5% of the taken values wrong, at least 50% of the bills without a question. They were set for a shop whose kind of bills Bahi knows. Here we expect more questions, so the mark that matters most is the one for wrong values.

## What came out (written before Patram read the first page)

- 54 of the 70 photos are bills that count. 16 are left out: 15 show another page or another copy of a bill that came earlier in the draw, one is a list written by hand without any GST.
- `labels.tsv` holds the values, `pages.tsv` says which photo each bill is and its SHA-256, `excluded.tsv` gives the reasons.
- An AI model looked at every bill and wrote the values. No person has checked them. A script checked all GST check digits and sums, and a small text reader went over the pages: where it did not find a value of `labels.tsv`, the model looked at the photo again.
- `grocery-032` and `grocery-051` carry the same bill number and date, but another total (7493.00 and 7709.00), so by the rule above both count.
- Nine photos are first pages that end with "continue": all their amounts are `-`. `grocery-012`, `-015` and `-024` are last pages that name neither the supplier's GST number nor the date.
- `grocery-009` and `-043` are page 1 of 3. The sum of all lines is on the page, the rounded amount to pay is not. The sum and "not printed" both count as right.
- A punch hole or a crease goes through the supplier's GST number of `grocery-027`, `-040`, `-042` and `-045`, and the bill number of `-040` is too faint: marked `?` and not scored.
- `grocery-010` and `-011` print the shop's GST number with an I in place of the 1, `grocery-018` and `-035` the supplier's. The printed and the correct form both count.
- On `grocery-012`, `-013`, `-015`, `-024` and `-034` the taxable value is printed twice with a paisa or two between them, both count. `grocery-025` prints 151.09 as the tax and a total from which 160.98 follows, both count.
- `grocery-015`, `-023` and `-024` set off a credit, so their amount to pay is less than value plus tax. `grocery-035` is struck through by hand; its values can be read and count.

**The result** stands in `runs/grocery/README.md`.

**What this test can show and what not.** Another trade, another city, other printed forms and worse photos than before. But again it is one shop that buys, its bills come from 13 suppliers, and 17 of the 54 are from one of them.
