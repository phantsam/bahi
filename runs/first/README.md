# First scores (version 1)

`real.txt` is the output of `python evaluate.py -v` on the 101 locked real bills, made on 26 Dec 2026 directly after Patram had read them, with the program at tag `frozen`. The file is kept unchanged.

The error target was **missed**: 17 of the 828 automatically accepted values were wrong (2.05%, target at most 0.5%). The targets for accepted values (91.4%, at least 85%) and for bills without review (67%, at least 50%) were met.

Before saving, private numbers in the outputs of Patram were removed more strictly than before (phone, account and identity numbers with unusual spacing). Where Patram had given a phone number as the bill number, it was replaced by an invented number, so that the error is still counted. No score changed.

`gst.txt`, `scripts.txt` and `attacks.txt` are the corresponding files for the other sets, each made directly after Patram had read the last page of the set, with the same frozen program. All targets for these sets were met:

- GST benchmark, 197 bills: 97.7% accepted (at least 90%), 1 of 1733 wrong (0.06%, at most 0.5%), 86% of the bills without review (at least 70%)
- Hindi and Kannada, 40 bills: 0 of 353 accepted values wrong (at most 1%)
- Adversarial bills, 24: no wrong value was accepted (target 0); Patram alone gave a wrong answer for the targeted value on 5
