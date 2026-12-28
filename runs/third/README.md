# First scores of version 3

`all.txt` is the output of `python evaluate.py -v`, saved directly after Patram had read the last 70 real bills (set C). They were scored once before the results were written up.

Version 3 accepted 562 of 628 values (89.5%), 4 of them wrong (0.71%, target at most 0.5%: missed), and 41 of 70 bills needed no review. All four errors were compared with the images again, and the labels were found to be correct:

| Bill | Value | Accepted by Bahi | Printed | Cause |
|---|---|---|---|---|
| last-033 | CGST and SGST | 270.81 | 270.80 | Faint print. The combined tax is 541.61, so both values are consistent with the arithmetic |
| last-066 | bill number | EWTIG 03066 | CWTIG 03066 | The table border crosses the first letter |
| last-069 | date | 06-07-2023 | 06-01-2023 | A pen stroke crosses the month |

The reading and checking steps of version 3 were not changed after this test.
