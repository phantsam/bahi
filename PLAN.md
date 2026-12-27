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

---

# Version 2

Written on 26 Dec 2026, after the first scores of the 101 real bills and before any score of the GST benchmark, the Indian scripts or the attacks was seen (Patram was still reading them). The commit with the tag `frozen-2` holds version 2. The text above is unchanged.

## Why there is a version 2

The first version missed its most important mark on the real bills: 17 of the 828 values that it took were wrong (2.05%, allowed 0.5%). All 17 labels were looked at again and are right. The mistakes sat on 9 bills and had four causes:

| Cause | Values | What version 2 does |
|---|---|---|
| The supplier's GST number is printed very small or cut off, and the shop's own number was taken for it | 7 | A supplier's number on the buyer's side of the bill is asked, and the buyer's too |
| One line of the bill was taken for the whole bill | 4 | The total must be named by the whole page, its lower half or the words, not only by the upper half |
| A last digit was misread, and the arithmetic cannot see it (651.12 or 651.14 at 18%) | 3 | If the second reader sees one other digit there, the person is asked |
| A phone number, a licence number, and 105 read as 185, as the bill number | 3 | A number that stands behind "phone" or "licence" is no bill number. The third mistake stays |

The amounts of the whole page also win over those of one line when both add up.

Version 2 has one new step, the **closer look** (`bahi/closer.py`): where a value is still in doubt, Patram reads that spot of the bill once more, cut out and enlarged. The small OCR only says where the spot is. The new reading is one more witness: a GST number, bill number or date is never taken from it alone, and amounts from it must pass the same arithmetic. It takes a few seconds and happens only on bills with a doubt. Its replies stand in `runs/closer/`, so the first readings stay as they were and the first version is scored on exactly what it saw.

This step was added about an hour after the rules above. Both were finished before any score of the benchmark, the scripts or the attacks was seen, and `frozen-2` is the commit with both.

## What counts as a test now

- The 101 real bills are learning bills for version 2. Its scores on them are shown, but marked as no test.
- GST benchmark (197), Indian scripts (40), attacks (24): a test for both versions, scored once, with the pass marks above.
- New real bills: up to 60 bills of the same public collection that are in neither of our parts, labelled from the pictures before Patram reads them, same pass marks. This needs one more download. If it does not happen, there is no clean test of version 2 on real bills, and every text says so.

The first version and its scores stay in every table.

---

# Version 3

Written on 26 Dec 2026, after both versions had been scored on the 60 new real bills, and before any picture of the last test was looked at. The commit with the tag `frozen-3` holds version 3. The texts above are unchanged.

## Why there is a version 3

Version 2 passed every mark on the benchmark, the Indian scripts and the attacks, but missed the mark for wrong values on the new real bills: 7 of the 466 values that it took were wrong (1.50%, allowed 0.5%). Every wrong value was compared with the picture again, and all labels are right. The first version got 5 of 471 wrong there. The causes:

| Cause | Values | What version 3 does |
|---|---|---|
| 15 of the 60 photos were read the wrong way round: 14 lay on their side, one on its head. On one of them a single line passed for the whole bill | 4 | Every page is turned upright first. The shape of the text boxes tells whether it lies on its side; eight lines, read both ways round, tell which side is up. All 60 bills in all four positions: 240 of 240 right |
| A bill number was cut short, by a line break or by other print over its last digit, although another reading had it whole | 2 | If one reading of a bill number is longer than another, the person is asked |
| A bill number is printed over other text, and Patram read GEL for GTI. The second reader saw something else | 1 | A bill number is taken only if the second reader sees the same characters |

Five more changes, found on the learning bills:

- If Patram names a larger printed total for the whole page than the one that fits, the amounts are asked.
- If the answers disagree about which GST number belongs to whom, both are asked, unless the firm has entered its own.
- Sums that fit only with one extra amount and without a tax rate or a printed taxable value are asked. They can fit by chance.
- In the closer look, the small OCR also reads the enlarged spot. So both witnesses see it better, not only Patram.
- If a bill number was not found by its characters, the closer look goes to the words "invoice no.".

## What counts as a test now

- The 101 real bills (A) and the 60 new ones (B) are learning bills for version 3. Its scores on them are shown and marked as no test.
- Benchmark, Indian scripts and attacks had been read and scored with the versions before. No rule of version 3 comes from them, but they are no longer unseen, so its scores there are marked as a repeat.
- The last real bills (C, `bench/last`), 160 more pictures of the same collection, are the clean test: rules committed first, then version 3 frozen, then the labels, then the reading, one score for each version, the same pass marks.

All versions and all their scores stay in every table.

## What came out

Version 3 took 89.5% of the values of the 70 last bills (C), 4 of 562 were wrong (0.71%, allowed 0.5%), and 59% of the bills needed no question. So it passes two marks and misses the one for wrong values, like the versions before it: on the same bills, version 1 got 0.97% wrong and took 81.7%, version 2 got 1.37% wrong and took 81.5%. The causes stand in `runs/third/README.md`. Reading and checking were not changed after this score; only the screen now shows the bill while Patram reads (`bahi/shop.py`, `bahi/live.py`, `bahi/web/`).

## Grocery bills

All real bills so far came from one pharmacy. On 27 Dec 2026 version 3, unchanged, got the bills of a grocery shop: rules, labels and readings were committed in this order before the score (`bench/grocery/README.md`), with the same pass marks. It took 74.0% of the values of the 54 bills, 11 of 356 were wrong (3.09%), and 39% of the bills needed no question. All three marks are missed. The causes stand in `runs/grocery/README.md`. Nothing was changed after it.

---

# Version 4

Written on 27 Dec 2026, after version 3 had been scored on the 54 grocery bills, and before any picture of the next test was looked at. The commit with the tag `frozen-4` holds version 4. The texts above are unchanged.

## Why there is a version 4

Version 3 was made with the bills of one pharmacy. On the bills of a grocery shop it missed all three marks: 74.0% taken, 11 of 356 wrong, 39% of the bills without a question. Every wrong value and every question was compared with the picture (`runs/grocery/README.md`). The causes:

| Cause | Wrong values | What version 4 does |
|---|---|---|
| Two touching letters read as one (JJ as J), by both readers | 2 | Patram writes down how certain it is of every piece. If even its best reading of a bill number or date is less than 75% certain at one character, the person is asked |
| The letter I read as the digit 1 | 2 | The small OCR gives a probability for each character. If it leans to the letter with more than 5% where a 1 or 0 was read, or read the letter once, the person is asked |
| Sums that fit by chance, without a tax rate, on a pale print | 3 | A taxable value that is not printed itself needs a tax rate that fits, or a printed tax between 5% and 40% of it |
| CGST and SGST computed from the rates, one paisa beside the printed ones | 2 | The printed amount counts |
| A total with paise (2709.01) that is paid as 2709 | 1 | Of 274 real bills with a total, 272 are paid in whole rupees. A total with paise is taken as rounded if the words say so, else asked |
| The day of printing taken as the day of the bill | 1 | A day that stands only behind words like "printed on" or "due" is not the day of the bill |

| Needless questions | Values | What version 4 does |
|---|---|---|
| First pages without a total | 45 | If a reader sees "continued" and none sees a line with a total, the page says so itself, and the note asks for the next page. In the register the page with the total counts |
| The supplier's GST number stands on the right | 24 | If the buyer's number stands two or more lines below it, the upper one is the supplier's. Side by side, as on the bills where Patram had swapped them, it still asks |
| Patram's copy of a long bill broke off before the sums | 25 | An amount that Patram names in a direct answer and the second reader sees too counts as printed. The closer look at the sums also works in the upper half |
| Dates like 29.Oct2025 | 6 | The date rule knows them |
| Two rates with one taxable value printed, or several deductions | 10 | Both are tried |

Three smaller ones: marks that Patram puts around print that is hard to read are taken off, a GST number with a right check digit from the second reader is taken when Patram's own reading is one character off and fails the check (a single wrong character always does), unless it names another firm than the user's, and the amount in words is also found in the small OCR's glued text.

Three more came from the pharmacy bills and from a stress test (`tools/misread.py`), which changes one digit of one amount in the saved readings of every real bill:

- If the second reader sees one other digit in a printed amount, the person is asked. Version 3 did this only for the last paise. A taxable value may now differ by up to 50 rupees, a tax by 1, a total by 1,000.
- A printed amount counts before a computed one that lies a few paise beside it.
- If the second reader sees another day than Patram, the date is asked.

In the stress test a wrong amount passes version 4 on 5 of 275 bills if only Patram misreads the digit (version 3: 37), and on 43 if both readers misread it in the same way (version 3: 62).

On the learning bills, no test: version 4 has 1 wrong value among 2,326 taken ones, version 3 has 16 among 2,234. On the pharmacy bills it takes about as many values as version 3 (91.1%, 92.7% and 88.1% of A, B and C), on the groceries 93.8% instead of 74.0%.

## What counts as a test now

- All four sets of real bills so far (A, B, C, groceries) are learning bills for version 4. Its scores there are marked as no test. Benchmark, scripts and attacks are a repeat, as for version 3.
- The clean test are the other 99 photos of the grocery collection (`bench/grocery2`). Its rules were committed before the pictures were downloaded. They stayed unopened until this commit. Version 3 is scored beside version 4. The same pass marks.
- It is a test on new bills of a known trade, not on a new trade. How Bahi does in a trade it has never met is still told by version 3's first score on the groceries.

## What came out

Written on 27 Dec 2026, after the only scoring. The labels were committed before the first reading, the readings before the scoring.

| 60 new grocery bills | Taken (at least 85%) | Wrong among the taken (at most 0.5%) | Bills without a question (at least 50%) |
|---|---|---|---|
| Version 4 | 86.5%, passed | 6 of 463 = 1.30%, **missed** | 68%, passed |
| Version 3 | 79.3%, missed | 9 of 424 = 2.12%, missed | 50%, passed |

So version 4 is better than version 3 on all three counts, and still misses the mark that matters most. On its learning bills it had 1 wrong value among 2,326. The new bills show that this number says nothing about new bills. Every wrong value stands with its cause in `runs/grocery2/README.md`.

There is no version 5. Bahi has now seen every real bill that we downloaded, so a further change could not be tested.
