# Bahi (बही): purchase bills into the books, checked

Bahi reads the purchase bills of a small shop with **Patram 1.5** on the shop's own laptop, writes the purchase register for the GST return, and asks a person only where it is not sure. Nothing leaves the computer.

Entry for Track 4, *Built for Bharat*, of the Patram Innovision Hackathon.

![The screen of Bahi: the list of bills, the bill, and the one value that needs a look](docs/shot.jpg)

## Results

Locked test sets: the program, the labels and the pass marks were fixed ([PLAN.md](PLAN.md), git tag `frozen`) before Patram read a page of them. For real bills the marks are: at least 85% of the values taken without a question, at most 0.5% of the taken values wrong, at least 50% of the bills without a question.

All three versions missed the mark for wrong values on real bills. After each miss we looked for the causes, froze a new version (tags `frozen-2`, `frozen-3`) and gave it real bills that it had never seen: A was the test of version 1, B of version 2, C of version 3. **On the same bills C, version 3 takes the most values and gets the fewest wrong, but 0.71% is still above 0.5%.** Its reading and checking were not changed after that.

**In another trade it does worse.** At the end version 3 got the bills of a grocery shop in Kolkata: 54 photos, many of them crumpled, punched or lying on their side, from 13 suppliers whose forms it had never met. It took 74.0% of the values, 3.09% of them wrong, and misses all three marks. That is still far fewer wrong values than plain Patram has there, but a shop in a new trade has to check more. The causes stand in `runs/grocery/README.md`.

All versions are scored on everything except the grocery bills, which only version 3 has read. `runs/first/`, `runs/second/`, `runs/third/` and `runs/grocery/` keep the first outputs as they were.

<!-- results -->
| Test set | Plain Patram: wrong | Patram, if at least 95% certain: taken, wrong | Version of Bahi | Taken | Wrong among the taken | Bills without a question |
|---|---|---|---|---|---|---|
| Real bills A (101) | 16.9% | 51.8%, 0.85% | 1 | 91.4% | 17 of 828 (2.05%), missed | 67% |
| Real bills B (60) | 15.3% | 49.8%, 1.50% | 2 | 86.9% | 7 of 466 (1.50%), missed | 55% |
| **Real bills C (70)** | **14.8%** | **48.7%, 1.63%** | **3** | **89.5%** | **4 of 562 (0.71%), missed** | **59%** |
| **Grocery bills (54)** | **18.5%** | **48.6%, 10.26%** | **3** | **74.0%** | **11 of 356 (3.09%), missed** | **39%** |
| GST benchmark (197) | 6.9% | 56.6%, 1.10% | 3+ | 98.6% | 1 of 1749 (0.06%) | 93% |
| Hindi and Kannada (40) | 10.0% | 54.7%, 1.02% | 3+ | 99.7% | 0 of 359 (0.00%) | 98% |
| Trick bills (24) | 7.4% | 59.7%, 1.55% | 3+ | 97.2% | 0 of 210 (0.00%) | 92% |

\+ A repeat: version 3 was made after these pages had been scored with version 2, but no rule comes from them. On the same bills C, version 1 got 5 of 513 wrong (0.97%) and version 2 got 7 of 512 wrong (1.37%).
<!-- end of results -->

### By value

<!-- values -->
| Real bills C, version 3 | Supplier's GST number | Buyer's GST number | Bill number | Date | Taxable value | CGST | SGST | IGST | Total |
|---|---|---|---|---|---|---|---|---|---|
| Plain Patram: right | 71% | 79% | 90% | 96% | 53% | 96% | 96% | 99% | 89% |
| Bahi: taken | 81% | 86% | 84% | 93% | 91% | 93% | 93% | 93% | 91% |
| Bahi: wrong among the taken | 0/55 | 0/60 | 1/59 | 1/65 | 0/64 | 1/65 | 1/65 | 0/65 | 0/64 |
<!-- end of values -->

### All versions on all sets

<!-- versions -->
| Test set | Plain Patram: wrong | Patram, at least 95% certain | Bahi, version 1 | Bahi, version 2 | Bahi, version 3 |
|---|---|---|---|---|---|
| Real bills A (101) | 16.9% | 51.8% taken, 0.85% wrong | 91.4% taken, 2.05% wrong | 91.7% taken, 0.36% wrong\* | 90.4% taken, 0.12% wrong\* |
| Real bills B (60) | 15.3% | 49.8% taken, 1.50% wrong | 87.9% taken, 1.06% wrong | 86.9% taken, 1.50% wrong | 92.7% taken, 0.00% wrong\* |
| Real bills C (70) | 14.8% | 48.7% taken, 1.63% wrong | 81.7% taken, 0.97% wrong | 81.5% taken, 1.37% wrong | **89.5% taken, 0.71% wrong** |
| Grocery bills (54) | 18.5% | 48.6% taken, 10.26% wrong | not run | not run | **74.0% taken, 3.09% wrong** |
| GST benchmark (197) | 6.9% | 56.6% taken, 1.10% wrong | 97.7% taken, 0.06% wrong | 98.8% taken, 0.06% wrong | 98.6% taken, 0.06% wrong+ |
| Hindi and Kannada (40) | 10.0% | 54.7% taken, 1.02% wrong | 98.1% taken, 0.00% wrong | 99.4% taken, 0.00% wrong | 99.7% taken, 0.00% wrong+ |

\* No test: this version was changed after its makers had seen the results of these bills. + A repeat: version 3 was made after these pages had been scored with version 2, but no rule comes from them.

- Real bills A, version 1: 91.4% taken (passed), 17 of 828 wrong = 2.05% (MISSED), 67.3% of the bills without a question (passed)
- Real bills B, version 1: 87.9% taken (passed), 5 of 471 wrong = 1.06% (MISSED), 58.3% of the bills without a question (passed)
- Real bills B, version 2: 86.9% taken (passed), 7 of 466 wrong = 1.50% (MISSED), 55.0% of the bills without a question (passed)
- Real bills C, version 1: 81.7% taken (MISSED), 5 of 513 wrong = 0.97% (MISSED), 47.1% of the bills without a question (MISSED)
- Real bills C, version 2: 81.5% taken (MISSED), 7 of 512 wrong = 1.37% (MISSED), 47.1% of the bills without a question (MISSED)
- Real bills C, version 3: 89.5% taken (passed), 4 of 562 wrong = 0.71% (MISSED), 58.6% of the bills without a question (passed)
- Grocery bills, version 3: 74.0% taken (MISSED), 11 of 356 wrong = 3.09% (MISSED), 38.9% of the bills without a question (MISSED)
- GST benchmark, version 1: 97.7% taken (passed), 1 of 1733 wrong = 0.06% (passed), 86.3% of the bills without a question (passed)
- GST benchmark, version 2: 98.8% taken (passed), 1 of 1751 wrong = 0.06% (passed), 93.9% of the bills without a question (passed)
- GST benchmark, version 3: 98.6% taken (passed), 1 of 1749 wrong = 0.06% (passed), 92.9% of the bills without a question (passed)
- Hindi and Kannada, at most 1% wrong: version 1 0.00% (passed), version 2 0.00% (passed), version 3 0.00% (passed)
- Attacks that got a wrong value past Bahi, none of 24 allowed: version 1 0 (passed), version 2 0 (passed), version 3 0 (passed); plain Patram 5
- Half of the real bills A in 35 seconds or less: 31 seconds (passed)
<!-- end of versions -->

*Taken* means that Bahi writes the value into the register without asking. *Plain Patram* is the same model, asked once for all nine values, everything believed.

## For judges

| What you want to see | How | Needs |
|---|---|---|
| Every number above, from the saved replies of Patram | `python evaluate.py` | Python 3.11 or newer, about a minute |
| The program with made-up bills | `python -m bahi.server --demo` | the same |
| **Your own bills** | `python tools/setup_model.py --home models`, then `python -m bahi.server` | NVIDIA card with 8 GB, 40 GB of disk while it sets up, a Hugging Face sign-in that has accepted the terms of Patram 1.5 |
| The locked sets read again by Patram | `python tools/get_bills.py`, then `python evaluate.py --read all --runs again` | the same card, about five hours |

```
git clone <this repository> bahi && cd bahi
pip install -r requirements.txt            # scoring, demo, tests
pip install -r requirements-gpu.txt        # only to read new bills
python -m pytest -q
```

## What it does

1. Drop photos, scans or PDF files of purchase bills.
2. Patram reads each bill. Bahi takes the values that the bill itself proves, and marks the others. You see the exact spot on the bill, the reason for the doubt and the likely values. Enter confirms.
3. Download the purchase register as Excel or CSV, with tax per rate and a sum per month.
4. Load the GSTR-2B file of the GST portal. Bahi shows which suppliers did not report your bill, where the values differ, and how much tax credit is at risk, and writes the message to the supplier.

It also finds the same bill photographed twice, bills with another firm's GST number, bills without one, and old tax rates on bills after 22 September 2025. It never changes a value because the portal or an earlier bill says something else. It only asks.

## How it works

```
photo -> upright, cut into two halves     -> Patram 1.5: five answers -> arithmetic, check digits -> taken -> register
                                            small OCR: second witness         |                     ^
                                                                              doubt -> closer look -> question
```

- **Patram does the reading.** It copies both halves of the page as text and answers the question for the nine values three times: on the whole page and on each half. <!-- why -->
  On the real bills A its copy holds 93% of the printed values, its direct answer names 84%. For the taxable value it is 83% against 52%.
<!-- end of why -->
  A direct answer often picks the wrong amount: a line total, an old balance, the tax of one rate.
- **The bill proves itself.** `bahi/books.py` searches all numbers that Patram copied for the one set in which rate × taxable value = tax, the parts add up, and the rounded total is right. A value counts as proven only if no other set fits nearly as well, if the total is named for the whole page, and if the second witness sees no other digit in a printed amount.
- **Names and numbers have no arithmetic.** GST numbers carry a check digit. Bill numbers and dates must be read the same way several times, and a small classic OCR (15 MB, on the processor) must see the same characters. If one reading of a bill number is longer than another, or the readings do not agree whose GST number it is, Bahi asks. It also asks if Patram itself is less than 75% certain of a character, or if the second witness wavers between a digit and a letter (1 and I). A number behind "phone" or "licence" is no bill number, and a day behind "printed on" is not the day of the bill. The second witness fills in no amount, no bill number and no date. A GST number may come from it in one case: its own check digit is right, and Patram's reading is one character off and fails the check.
- **A page may say that it is not the end.** If it ends with "continued" and shows no total, Bahi leaves the amounts empty and asks for the next page.
- **In doubt, Patram looks closer.** The spot is cut out, enlarged and read once more, by Patram and by the small OCR. This is one more witness, under the same rules.
- **Everything else becomes a question.**

| File | Job |
|---|---|
| `bahi/engine.py`, `eyes.py` | Patram: language part in unchanged llama.cpp (4 bits), vision part in PyTorch (16 bits) |
| `bahi/views.py`, `reader.py`, `second.py` | turning the page upright, halves, the five questions, the second witness |
| `bahi/books.py`, `names.py`, `checker.py` | proof of amounts, of names and numbers, and the decision |
| `bahi/closer.py` | the closer look at a doubtful spot |
| `bahi/register.py`, `match.py`, `portal.py` | register, comparison with GSTR-2B |
| `bahi/shop.py`, `server.py`, `web/` | the program on the screen, English and Hindi |

### What each part adds

The same checker, with the same saved replies, but one reader taken away (`python tools/parts.py`). It was built for all parts together, so this shows what Bahi loses, not how good another program could be.

<!-- parts -->
|  | Real bills C: taken | wrong among the taken | GST benchmark: taken | wrong among the taken |
|---|---|---|---|---|
| All parts (version 3) | 89.5% | 4 of 562 (0.71%) | 98.6% | 1 of 1749 (0.06%) |
| Without the closer look | 86.3% | 3 of 542 (0.55%) | 97.6% | 1 of 1731 (0.06%) |
| Without the small OCR as second witness | 78.5% | 2 of 493 (0.41%) | 86.3% | 0 of 1530 (0.00%) |
| Without Patram's copies, only its answers | 33.6% | 1 of 211 (0.47%) | 41.7% | 0 of 739 (0.00%) |
| Without Patram, the small OCR alone | 33.8% | 9 of 212 (4.25%) | 71.3% | 24 of 1264 (1.90%) |
<!-- end of parts -->

## Speed

The language part of Patram runs in the official llama.cpp build, which does not know Patram's vision part. So Bahi computes the picture in PyTorch and hands the result over. While Patram copies the page, the small OCR's text is offered as a guess of what comes next. Patram accepts or refuses every piece of it, so one step can write many pieces at once.

<!-- speed -->
Laptop with an NVIDIA RTX 4060 (8 GB), one page after the other, nothing else on the card. A page means the whole work: straightening, five answers of Patram, the second witness, and the closer look where it was needed.

| | |
|---|---|
| Seconds a page: average | 27 |
| Half of the pages took at most / one in ten took longer than | 25 / 39 seconds |
| Pages a minute | 2.2 |
| Memory of the card | 7.7 GB |
| 1,000 pages | 7.6 hours, 0.7 kWh, about ₹7 of electricity |

The large grocery photos took 51 seconds on average, with other programs open. The card's power was measured (53 W on average). 45 W for the rest of the laptop and ₹10 per kWh are assumed. For comparison: a cloud service for invoices, Google's Invoice Parser, costs [10 US dollars for 1,000 pages](https://cloud.google.com/document-ai/pricing), and the bills leave the shop.

What compression does, measured on the same 40 pages (15 real bills A, 25 of the benchmark, chosen in PLAN.md before the first page was read). This compares the sizes and is no further test of version 3. The vision part always stays at 16 bits:

| Patram's language part | Values right | Taken | Wrong among the taken | Seconds a page | File | Layers on the card |
|---|---|---|---|---|---|---|
| 3 bits | 97.8% | 91.9% | 0 of 330 | 26 | 3.6 GB | all |
| 4 bits (used) | 97.8% | 93.9% | 0 of 337 | 27 | 4.5 GB | all |
| 5 bits | 98.1% | 93.9% | 0 of 337 | 78 | 5.2 GB | 31 of 33 |
| 6 bits | 97.8% | 93.9% | 0 of 337 | 98 | 6.0 GB | 27 of 33 |
| 8 bits | 98.1% | 93.9% | 0 of 337 | 125 | 7.8 GB | 21 of 33 |
| 16 bits (uncompressed) | 97.8% | 93.9% | 0 of 337 | - | 14.6 GB | does not fit |

From 4 bits up, every size takes the same number of values, and none of them is wrong. 3 bits takes a few less. Only 3 and 4 bits fit on the card: larger sizes keep some layers on the processor and take 3 to 5 times as long. 

**4 bits against uncompressed Patram.** The published weights do not fit into the memory of this laptop. So `tools/uncompressed.py` sends all pages through the original 16-bit layers one layer at a time, and repeats this until the uncompressed model agrees with every token of every text. The result is the text that it writes itself. Compression to 4 bits changes something in 96 of 200 texts: table signs, the order of the parts, a line left out, single characters. After Bahi's checks, 360 of the 360 values are the same, and so is every decision to take or to ask.
<!-- end of speed -->

## Limits

- <!-- newbills -->
  Version 3 has two clean tests on real bills, both drawn by chance and labelled before Patram read them. On 70 more bills of the pharmacy (C) it got 0.71% of the taken values wrong, on 54 bills of a grocery shop 3.09%. Both miss our mark of 0.5%.
<!-- end of newbills -->
- The real bills come from two shops, a pharmacy (about 25 suppliers) and a grocery shop (13 suppliers). For new kinds of forms, expect more questions and more wrong values, as the grocery bills show.
- Every photo is read on its own. The lines of a bill with several pages are not put together: the page with the total counts.
- If Patram and the small OCR misread a character in the same way in a bill number or a date, nothing catches it. This happened on 3 of the 231 pharmacy bills and on 4 of the 54 grocery bills.
- The labels of the real bills were made by a model that looked at each picture, with a script checking the sums. No person has checked them a second time (`bench/real/README.md`, `bench/grocery/README.md`).
- Real handwriting was not tested. The benchmark has a bill book layout, but in a handwriting font.
- The GSTR-2B comparison was built from the published file format and tested with made-up files, not with a real file of the portal.
- Bahi does not decide whether a purchase may be claimed at all, for example for own use.

## Data and licences

Real bills: [Indian pharmacy invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices) by rajdeepsingh67, CC BY 4.0, with images from the "Medical Bills Dataset" by dhruvasingh on Kaggle, exported from the Roboflow project "docparse", CC BY 4.0. New real bills (B and C): 130 more pictures straight from that [Medical Bills Dataset](https://www.kaggle.com/datasets/dhruvasingh/medical-bills-dataset), MIT according to its page. Grocery bills: 54 photos of the [Indian Grocery Tax Invoice Image Dataset](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset) by Surajit Sadhukhan, CC BY 4.0. Benchmark: [Indian GST invoices](https://huggingface.co/datasets/Divya52/indian-gst-invoices) by Divya52, CC BY 4.0. The pictures are not copied here; `tools/get_bills.py` fetches them. In the saved replies of Patram, phone, account and e-mail details are blanked. All bills in `demo/` are made up, with GST numbers that belong to nobody.

Model: [Patram 1.5 7B](https://huggingface.co/bharatgenai/Patram1.5-7B) by BharatGen, Apache 2.0. Engine: [llama.cpp](https://github.com/ggml-org/llama.cpp), MIT. Second witness: PP-OCRv4 through RapidOCR, Apache 2.0. The code of Bahi: MIT.
