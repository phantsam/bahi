# First scores of version 2

`new.txt` is the output of `python evaluate.py -v` on the 60 new real bills, made on 26 Dec 2026 directly after Patram had read them, with the program of the tag `frozen-2`. It stays as it is.

Version 2 **missed** the pass mark for wrong values: 7 of the 466 values that it took were wrong (1.50%, allowed was 0.5%). The first version got 5 of 471 wrong on the same bills (1.06%) and missed it too. Both passed the marks for values taken (at least 85%) and for bills without a question (at least 50%).

`public.txt` is the same for the benchmark, the Indian scripts and the attacks: 98.8% taken with 1 of 1751 wrong, 99.4% with 0 of 358 wrong, and no attack got through. `closer/` holds the closer looks that version 2 took.
