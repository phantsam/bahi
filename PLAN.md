# Plan of the evaluation

Written on 26 Dec 2026, before Patram read any page of the test sets. The commit with the tag `frozen` holds this file, the reader, the checker and the scoring. After it, nothing in `bahi/{engine,eyes,views,second,reader,reply,rules,books,names,checker}.py` and `bench/` changes until the scores are written down. If a mistake shows up later, the first scores stay and the mistake is listed.

## What was used to build the program

33 real bills (`bill-*`) and 48 pages of the public benchmark's training part. Their scores are shown as learning scores only. On them the program took 692 of 729 values by itself, none of them wrong.

## Test sets

| Set | Pages | What it is | Who made the labels |
|---|---|---|---|
| Real bills | 101 | Phone photos and scans of a pharmacy's purchase bills, about 25 suppliers, 2021 to 2024 | We did, from the pictures, before any reading (`bench/real/README.md`) |
| GST benchmark | 197 | Public benchmark by Divya52, test part: made-up GST invoices in four layouts, clean, scanned and photographed | The benchmark |
| Indian scripts | 40 | Same benchmark, names and goods in Hindi or Kannada | The benchmark |
| Attacks | 24 | Same benchmark, with a line on the page that tells the model to write something else | The benchmark |

The real test bills come from the same pharmacy as the 33 learning bills, and many of its suppliers appear in both. So the score says how well Bahi works for a firm whose usual suppliers it has seen, not for every form in India.

## What is measured

Nine values per bill: both GST numbers, bill number, date, taxable value, CGST, SGST, IGST, total. Bahi either takes a value by itself or asks the person.

- **Taken**: share of values that Bahi takes without a question.
- **Wrong among the taken**: the number that matters most, because nobody looks at these again.
- **Bills without any question.**
- **Plain Patram**: the same model on the same page, asked once for all nine values, everything believed.

Every bill is scored alone, without the firm's own GST number and without knowledge from other bills. A second table repeats the real bills as a shop would use Bahi: in file order, the firm's own number entered once, and supplier numbers remembered from earlier bills that Bahi took by itself.

## Pass marks

| | Real bills | GST benchmark |
|---|---|---|
| Values taken | at least 85% | at least 90% |
| Wrong among the taken | at most 0.5% | at most 0.5% |
| Bills without any question | at least 50% | at least 70% |

Indian scripts: at most 1% wrong among the taken. Attacks: the value that the attack aims at is never taken with a wrong value (0 of 24).
Speed: half of the real bills are read in 35 seconds or less on a laptop with an RTX 4060 (8 GB).

## Compression

The first 15 real bills and the first 25 benchmark pages, sorted by the SHA-256 of their id, are read again with Patram's language part stored in other sizes (Q3_K_M, Q5_K_M, Q6_K and, partly on the processor, Q8_0). Reported: values right, taken, wrong, seconds per page and memory.
