# First scores

`real.txt` is the output of `python evaluate.py -v` on the 101 locked real bills, made on 26 Dec 2026 directly after Patram had read them, with the program of the tag `frozen`. It stays as it is.

The pass mark for wrong values was **missed**: 17 of the 828 values that Bahi took by itself were wrong (2.05%, allowed was 0.5%). The marks for values taken (91.4%, at least 85%) and for bills without a question (67%, at least 50%) were passed.

Before saving, private numbers in Patram's replies were blanked more strictly than before (phone, account and identity numbers with unusual spacing). Where Patram had given a phone number as the bill number, a made-up number took its place, so that the mistake still counts. No score changed.

`gst.txt`, `scripts.txt` and `attacks.txt` are the same for the other sets, each made directly after Patram had read the last page of the set, with the same frozen program. All their marks were passed:

- GST benchmark, 197 bills: 97.7% taken (at least 90%), 1 of 1733 wrong (0.06%, at most 0.5%), 86% of the bills without a question (at least 70%)
- Hindi and Kannada, 40 bills: 0 of 353 taken values wrong (at most 1%)
- Attacks, 24 bills: no wrong value got past Bahi (0 allowed); plain Patram was wrong at the attacked value on 5
