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
