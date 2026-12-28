# Version 4 on 60 grocery bills

`all.txt` is the output of `python evaluate.py -v` after Patram had read the 60 new grocery bills. The first run was stopped by a time limit after the first tables, and this file is from the next, complete run. The numbers for these bills are the same in both runs.

Version 4 accepted 463 of 535 values (86.5%), 6 of them wrong (1.30%), and 41 of 60 bills (68%) needed no review. **Two targets were met (85% accepted, 50% without review), and the error target of at most 0.5% was missed.** On the same bills, version 3 accepted 424 values (79.3%), 9 of them wrong (2.12%), and 30 bills (50%) needed no review. Patram alone, asked once, gave 20.9% wrong values.

## The 6 wrong values, on 4 bills

All of them were compared with the photos again, and the labels were found to be correct.

| Bill | Value | Accepted by Bahi | Printed | Cause |
|---|---|---|---|---|
| grocery2-016 | taxable value, CGST, SGST | 618.82, 55.69, 55.69 | not on this page | "Page 1 of 2" of a bill with 32 lines and no total. The first line was used as the total of the bill, and only the grand total was flagged |
| grocery2-027 | taxable value | 8507.71 | 8513.71 | A discount of 6 rupees after tax was deducted before tax. The difference is too small to be detected from the tax amounts |
| grocery2-039 | bill number | BGBLN-25-1035593 | BGBLN-25-I035593 | A letter I before digits, read as 1 by Patram and by the OCR model |
| grocery2-056 | bill number | BGBLN-25-1026756 | BGBLN-25-I026756 | Same supplier |

The last cause was already known: bills of the same supplier had led to two wrong numbers in the first grocery test. The rule added in version 4 flags a bill number when the OCR model is undecided between I and 1. On these two photos the OCR model was not undecided, so the rule did not apply.

## The 72 flagged values, on 19 bills

- 43 are amounts on 11 printed bills. Causes include a faint dot-matrix print, a long bill whose lines were confused with the totals, a bill without tax, and a discount after the total.
- 19 are on the three handwritten bills.
- 6 are bill numbers, 3 are suppliers' GST numbers and 1 is a date.

In 31 of the 72 cases the value suggested by Bahi is correct.

Five values could not be read on the photos when the labels were made and are not scored. Bahi flags four of them and accepts the fifth, a supplier's GST number with a valid check digit. In use, these flags would also appear: 76 instead of 72, and 39 bills (65%) without review instead of 41.

## Two breakdowns made after scoring

- **New suppliers.** 18 of the 60 bills come from 10 suppliers that were not in the development data. On the 15 printed bills among them, 126 of 134 values were accepted, 1 of them wrong.
- **Handwriting.** On the three handwritten bills, 7 of 26 values were accepted, all correct, and the rest were flagged. Three bills are too few to assess handwriting.

The reading and checking steps of version 4 were not changed after this test.
