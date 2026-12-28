# Version 3 on 54 grocery bills

`all.txt` is the output of `python evaluate.py -v`, saved directly after Patram had read the 54 grocery bills. They were scored once before the results were written up.

Version 3 accepted 356 of 481 values (74.0%), 11 of them wrong (3.09%), and 21 of 54 bills (39%) needed no review. **All three targets were missed** (85%, 0.5%, 50%). Patram alone, asked once, gave 18.5% wrong values on the same photos. (Since version 4, the scoring script also recognises dates such as `8.Oct2025`, so the tables now show 17.3% for Patram alone. The numbers for version 3 did not change.)

## The 11 wrong values, on 8 bills

All of them were compared with the photos again, and the labels were found to be correct.

| Bill | Value | Accepted by Bahi | Printed | Cause |
|---|---|---|---|---|
| grocery-010 | bill number | JPHB2507674 | JJPHB2507674 | Two adjacent letters J, read as one by Patram and by the OCR model |
| grocery-011 | bill number | JPHB2508367 | JJPHB2508367 | Same supplier layout |
| grocery-017 | bill number | BGBLN-25-1040275 | BGBLN-25-I040275 | A letter I before digits, read as 1 by both models |
| grocery-026 | bill number | BGBLN-25-1042628 | BGBLN-25-I042628 | Same supplier layout |
| grocery-025 | taxable value | 2351.48 | 2074.40 | Faint dot-matrix print. The printed tax does not match the total, and an incorrect combination of numbers satisfied the checks by chance |
| grocery-025 | CGST and SGST | 22.00 | 151.09 | Same incorrect combination |
| grocery-015 | CGST and SGST | 442.31 | 442.30 | The combined tax rounds to 884.60 or 884.61, and the wrong alternative was accepted |
| grocery-049 | total | 2709.01 | 2709.00 | The rounded amount is overprinted and was not read, and the amount before rounding was accepted |
| grocery-044 | date | 08-10-2025 | not printed | The bill date is torn off, and the printing date was accepted |

## The 125 flagged values

- 45 are the five amounts on nine photos that show only the first page of a longer bill. The amounts are not visible on these photos.
- 37 are amounts on other bills. Most of these bills have several tax rates; the components were found, but not a single combination for the whole bill.
- 29 are GST numbers. Many of these layouts show the supplier's number on the right, where most bills show the buyer's, so the assignment is flagged. In 24 of the 29 cases the suggested number is correct.
- 9 are dates. Six come from one supplier that uses the format `8.Oct2025`, which version 3 does not recognise, and three are on last pages without a date.
- 5 are bill numbers.

With the shop's own GST number and the suppliers of earlier bills available, as in normal use, 78.4% of the values are accepted, 2.92% of them wrong.

The reading and checking steps of version 3 were not changed after this test.
