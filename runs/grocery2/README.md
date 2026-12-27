`all.txt` is the output of `python evaluate.py -v` after the 60 new grocery bills had been read. The very first run was cut off by a time limit after its first tables; this file is the next, complete run. The numbers for these bills are the same in both.

Version 4 took 463 of 535 values (86.5%), 6 of them wrong (1.30%), and 41 of 60 bills (68%) needed no question. **It passes two marks (85% taken, 50% without a question) and misses the third: at most 0.5% wrong.** On the same bills version 3 took 424 values (79.3%), 9 of them wrong (2.12%), and left 30 bills (50%) without a question. Plain Patram, asked once, gets 20.9% of the values wrong.

## The 6 wrong values, on 4 bills

All were compared with the photos again; the labels are right.

| Bill | Value | Bahi took | Printed | Cause |
|---|---|---|---|---|
| grocery2-016 | taxable value, CGST, SGST | 618.82, 55.69, 55.69 | not on this page | "Page 1 of 2" of a bill with 32 lines and no total. Bahi took the first line for the whole bill. Only the total was asked |
| grocery2-027 | taxable value | 8507.71 | 8513.71 | A discount of 6 rupees after the tax. Bahi took it off before the tax; the difference is too small for the tax to show it |
| grocery2-039 | bill number | BGBLN-25-1035593 | BGBLN-25-I035593 | A letter I in front of digits, read as 1 by Patram and by the small OCR |
| grocery2-056 | bill number | BGBLN-25-1026756 | BGBLN-25-I026756 | The same supplier |

The last cause was known: the same supplier's form had already led to two wrong numbers on the first grocery bills. The rule that version 4 got for it asks when the small OCR hesitates between I and 1. On these two photos it did not hesitate.

## The 72 questions, on 19 bills

- 43 are amounts on 11 printed bills: a pale dot matrix print, a long bill whose lines were taken for the sums, a bill without any tax, a discount after the total.
- 19 are on the three bills written by hand.
- 6 are bill numbers, 3 suppliers' GST numbers, 1 a date.

In 31 of the 72 the value that Bahi offers is the right one.

Five values could not be read on the photos when the labels were made, so they are not scored. Bahi asks for four of them and takes the fifth, a supplier's GST number with a right check digit. A shopkeeper would see these questions too: 76 instead of 72, and 39 bills (65%) without a question instead of 41.

## Two splits, made after the scoring

- **New suppliers.** 18 of the 60 bills come from 10 suppliers that Bahi had never met. On the 15 printed ones among them it took 126 of 134 values, 1 of them wrong.
- **Handwriting.** On the three bills written by hand it took 7 of 26 values, all right, and asked for the rest. Three bills are too few for more than that.

The reading and checking of version 4 were not changed after this.
