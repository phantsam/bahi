# First scores of version 2

`new.txt` is the output of `python evaluate.py -v` on the 60 new real bills, made on 26 Dec 2026 directly after Patram had read them, with the program at tag `frozen-2`. The file is kept unchanged.

Version 2 **missed** the error target: 7 of the 466 accepted values were wrong (1.50%, target at most 0.5%). Version 1 had 5 of 471 wrong on the same bills (1.06%) and also missed it. Both versions met the targets for accepted values (at least 85%) and for bills without review (at least 50%).

`public.txt` is the corresponding file for the benchmark, the Hindi and Kannada bills and the adversarial bills: 98.8% accepted with 1 of 1751 wrong, 99.4% accepted with 0 of 358 wrong, and no wrong value accepted on the adversarial bills. `closer/` contains the second readings made by version 2.
