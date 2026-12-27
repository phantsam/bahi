`all.txt` is the output of `python evaluate.py -v` right after the 54 grocery bills had been read, the first and only time that they were scored before the texts were written.

Version 3 took 356 of 481 values (74.0%), 11 of them wrong (3.09%), and 21 of 54 bills (39%) needed no question. **All three marks are missed** (85%, 0.5%, 50%). Plain Patram, asked once, gets 18.5% of the values wrong on the same photos. (Since version 4 the scorer also reads dates like `8.Oct2025`, so the tables now show 17.3% for plain Patram. The numbers of version 3 did not change.)

## The 11 wrong values, on 8 bills

All were compared with the photos again; the labels are right.

| Bill | Value | Bahi took | Printed | Cause |
|---|---|---|---|---|
| grocery-010 | bill number | JPHB2507674 | JJPHB2507674 | Two J that touch, read as one by Patram and by the small OCR |
| grocery-011 | bill number | JPHB2508367 | JJPHB2508367 | The same form |
| grocery-017 | bill number | BGBLN-25-1040275 | BGBLN-25-I040275 | A letter I in front of digits, read as 1 by both |
| grocery-026 | bill number | BGBLN-25-1042628 | BGBLN-25-I042628 | The same form |
| grocery-025 | taxable value | 2351.48 | 2074.40 | Pale dot matrix print. The bill prints a tax that does not fit its total, and a wrong set of numbers fitted by chance |
| grocery-025 | CGST and SGST | 22.00 | 151.09 | The same wrong set |
| grocery-015 | CGST and SGST | 442.31 | 442.30 | The tax of both together rounds to 884.60 or 884.61, Bahi took the wrong one |
| grocery-049 | total | 2709.01 | 2709.00 | The rounded amount is printed over and was not read, Bahi took the one before rounding |
| grocery-044 | date | 08-10-2025 | not printed | The date is torn off. Bahi took the day on which the bill was printed |

## The 125 questions

- 45 are the five amounts on nine photos that show only the first page of a longer bill. The amounts are not on the photo, so nobody could fill them in.
- 37 are amounts on other bills. Mostly the bill has several tax rates and Bahi found the parts, but not the one set that is the whole bill.
- 29 are GST numbers. Many of these forms print the supplier's number on the right, where most bills have the buyer's, so Bahi asks whose number it is. In 24 of the 29 the number that it offers is right.
- 9 are dates. Six are from one supplier who writes `8.Oct2025`, a form that Bahi does not know, three are on last pages without a date.
- 5 are bill numbers.

Entered as a shop does it, with the shop's own GST number and the suppliers known from the bills before, Bahi takes 78.4%, 2.92% of them wrong.

The reading and checking of version 3 were not changed after this.
