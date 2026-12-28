# Bahi (बही): purchase bills into the books, checked

Bahi reads the purchase bills of a small shop with **Patram 1.5** on the shop's own laptop, writes the purchase register for the GST return, and asks a person only where it is not sure. Nothing leaves the computer.

Entry for Track 4, *Built for Bharat*, of the Patram Innovision Hackathon. **[Try the demo in the browser](https://phantsam.github.io/bahi/)** (made-up bills, nothing to install) · [Write-up](report/writeup.pdf) · [Slides](report/slides.pdf) · [Video on YouTube](https://youtu.be/DvI4z2-gArs) ([file](media/bahi.mp4))

![The screen of Bahi: the list of bills, the bill, and the one value that needs a look](docs/shot.jpg)

## Results

![The same 535 values of 60 new real bills: Patram alone gets 112 wrong; with Bahi 457 are right, 72 are asked and 6 are wrong](report/img/slide7.png)

Locked test sets: the program, the labels and the pass marks were fixed ([PLAN.md](PLAN.md), git tag `frozen`) before Patram read a page of them. For real bills the marks are: at least 85% of the values taken without a question, at most 0.5% of the taken values wrong, at least 50% of the bills without a question.

**All four versions missed the mark for wrong values on real bills.** After each miss we looked for the causes, froze a new version (tags `frozen-2` to `frozen-4`) and gave it real bills that it had never seen:

- **Versions 1, 2 and 3 on the bills of a pharmacy** (A, B and C): 2.05%, 1.50% and 0.71% of the taken values were wrong.
- **Version 3 in a trade that it had never met:** 54 photos from a grocery shop in Kolkata, many of them crumpled, punched or lying on their side, from 13 new suppliers. 3.09% wrong, and it missed all three marks. For a shop of a new kind, this is the result to expect.
- **Version 4, the current one,** learned from all these bills and was tested on 60 others of the same grocery shop. It takes 86.5% of the values and leaves 68% of the bills without a question. Both are above our marks. But 1.30% of the taken values are wrong, 6 of 463, on 4 bills. Version 3 gets 2.12% wrong on the same bills, plain Patram 20.9%.

Version 4 was not changed after that. Every wrong value on the grocery bills stands with its cause in `runs/grocery/README.md` and `runs/grocery2/README.md`. `runs/first/`, `runs/second/` and `runs/third/` keep the first outputs as they were. Versions 1 and 2 were never run on the grocery bills.

<!-- results -->
| Test set | Plain Patram: wrong | Patram, if at least 95% certain: taken, wrong | Version of Bahi | Taken | Wrong among the taken | Bills without a question |
|---|---|---|---|---|---|---|
| Real bills A (101) | 16.9% | 51.8%, 0.85% | 1 | 91.4% | 17 of 828 (2.05%), missed | 67% |
| Real bills B (60) | 15.3% | 49.8%, 1.50% | 2 | 86.9% | 7 of 466 (1.50%), missed | 55% |
| **Real bills C (70)** | **14.8%** | **48.7%, 1.63%** | **3** | **89.5%** | **4 of 562 (0.71%), missed** | **59%** |
| **Grocery bills (54)** | **17.3%** | **48.6%, 8.55%** | **3** | **74.0%** | **11 of 356 (3.09%), missed** | **39%** |
| **Grocery bills 2 (60)** | **20.9%** | **45.2%, 4.96%** | **4** | **86.5%** | **6 of 463 (1.30%), missed** | **68%** |
| Public GST benchmark (197) | 6.9% | 56.6%, 1.10% | 4+ | 98.4% | 0 of 1744 (0.00%) | 92% |
| Hindi and Kannada (40) | 10.0% | 54.7%, 1.02% | 4+ | 99.4% | 0 of 358 (0.00%) | 98% |
| Trick bills (24) | 7.4% | 59.7%, 1.55% | 4+ | 97.2% | 0 of 210 (0.00%) | 92% |

\+ A repeat: version 4 was made after these pages had been scored with the versions before, but no rule comes from them. On the same grocery bills 2, version 3 took 79.3% and got 9 of 424 wrong (2.12%).
<!-- end of results -->

### By value

<!-- values -->
| Grocery bills 2, version 4 | Supplier's GST number | Buyer's GST number | Bill number | Date | Taxable value | CGST | SGST | IGST | Total |
|---|---|---|---|---|---|---|---|---|---|
| Plain Patram: right | 82% | 90% | 85% | 98% | 82% | 78% | 78% | 55% | 63% |
| Bahi: taken | 93% | 100% | 86% | 97% | 80% | 82% | 82% | 82% | 78% |
| Bahi: wrong among the taken | 0/53 | 0/59 | 2/51 | 0/58 | 2/48 | 1/49 | 1/49 | 0/49 | 0/47 |
<!-- end of values -->

### All versions on all sets

<!-- versions -->
| Test set | Plain Patram: wrong | Patram, at least 95% certain | Bahi, version 1 | Bahi, version 2 | Bahi, version 3 | Bahi, version 4 |
|---|---|---|---|---|---|---|
| Real bills A (101) | 16.9% | 51.8% taken, 0.85% wrong | 91.4% taken, 2.05% wrong | 91.7% taken, 0.36% wrong\* | 90.4% taken, 0.12% wrong\* | 91.1% taken, 0.12% wrong\* |
| Real bills B (60) | 15.3% | 49.8% taken, 1.50% wrong | 87.9% taken, 1.06% wrong | 86.9% taken, 1.50% wrong | 92.7% taken, 0.00% wrong\* | 92.7% taken, 0.00% wrong\* |
| Real bills C (70) | 14.8% | 48.7% taken, 1.63% wrong | 81.7% taken, 0.97% wrong | 81.5% taken, 1.37% wrong | **89.5% taken, 0.71% wrong** | 88.1% taken, 0.00% wrong\* |
| Grocery bills (54) | 17.3% | 48.6% taken, 8.55% wrong | not run | not run | **74.0% taken, 3.09% wrong** | 93.8% taken, 0.00% wrong\* |
| Grocery bills 2 (60) | 20.9% | 45.2% taken, 4.96% wrong | not run | not run | 79.3% taken, 2.12% wrong | **86.5% taken, 1.30% wrong** |
| Public GST benchmark (197) | 6.9% | 56.6% taken, 1.10% wrong | 97.7% taken, 0.06% wrong | 98.8% taken, 0.06% wrong | 98.6% taken, 0.06% wrong+ | 98.4% taken, 0.00% wrong+ |
| Hindi and Kannada (40) | 10.0% | 54.7% taken, 1.02% wrong | 98.1% taken, 0.00% wrong | 99.4% taken, 0.00% wrong | 99.7% taken, 0.00% wrong+ | 99.4% taken, 0.00% wrong+ |

\* No test: this version was changed after its makers had seen the results of these bills. + A repeat: this version was made after these pages had been scored with the versions before, but no rule comes from them.

- Real bills A, version 1: 91.4% taken (passed), 17 of 828 wrong = 2.05% (MISSED), 67.3% of the bills without a question (passed)
- Real bills B, version 1: 87.9% taken (passed), 5 of 471 wrong = 1.06% (MISSED), 58.3% of the bills without a question (passed)
- Real bills B, version 2: 86.9% taken (passed), 7 of 466 wrong = 1.50% (MISSED), 55.0% of the bills without a question (passed)
- Real bills C, version 1: 81.7% taken (MISSED), 5 of 513 wrong = 0.97% (MISSED), 47.1% of the bills without a question (MISSED)
- Real bills C, version 2: 81.5% taken (MISSED), 7 of 512 wrong = 1.37% (MISSED), 47.1% of the bills without a question (MISSED)
- Real bills C, version 3: 89.5% taken (passed), 4 of 562 wrong = 0.71% (MISSED), 58.6% of the bills without a question (passed)
- Grocery bills, version 3: 74.0% taken (MISSED), 11 of 356 wrong = 3.09% (MISSED), 38.9% of the bills without a question (MISSED)
- Grocery bills 2, version 3: 79.3% taken (MISSED), 9 of 424 wrong = 2.12% (MISSED), 50.0% of the bills without a question (passed)
- Grocery bills 2, version 4: 86.5% taken (passed), 6 of 463 wrong = 1.30% (MISSED), 68.3% of the bills without a question (passed)
- Public GST benchmark, version 1: 97.7% taken (passed), 1 of 1733 wrong = 0.06% (passed), 86.3% of the bills without a question (passed)
- Public GST benchmark, version 2: 98.8% taken (passed), 1 of 1751 wrong = 0.06% (passed), 93.9% of the bills without a question (passed)
- Public GST benchmark, version 3: 98.6% taken (passed), 1 of 1749 wrong = 0.06% (passed), 92.9% of the bills without a question (passed)
- Public GST benchmark, version 4: 98.4% taken (passed), 0 of 1744 wrong = 0.00% (passed), 91.9% of the bills without a question (passed)
- Hindi and Kannada, at most 1% wrong: version 1 0.00% (passed), version 2 0.00% (passed), version 3 0.00% (passed), version 4 0.00% (passed)
- Attacks that got a wrong value past Bahi, none of 24 allowed: version 1 0 (passed), version 2 0 (passed), version 3 0 (passed), version 4 0 (passed); plain Patram 5
- Half of the real bills A in 35 seconds or less: 30 seconds (passed)
<!-- end of versions -->

*Taken* means that Bahi writes the value into the register without asking. *Plain Patram* is the same model, asked once for all nine values, everything believed.

## For judges

| What you want to see | How | Needs |
|---|---|---|
| Every number above, from the saved replies of Patram | `python evaluate.py` | Python 3.11 or newer, about two minutes |
| The program with made-up bills | [in the browser](https://phantsam.github.io/bahi/), or `python -m bahi.server --demo` | nothing, or the same |
| **Your own bills** | `python tools/setup_model.py --home models`, then `python -m bahi.server` | NVIDIA card with 8 GB, 40 GB of disk while it sets up, a Hugging Face sign-in that has accepted the terms of Patram 1.5 |
| The locked sets read again by Patram | `python tools/get_bills.py`, then `python evaluate.py --read all --runs again` | the same card, about five hours |

```
git clone https://github.com/phantsam/bahi bahi && cd bahi
pip install -r requirements.txt            # scoring, demo, tests
pip install -r requirements-gpu.txt        # only to read new bills
python -m pytest -q
```

## Where to find each judging point

| Judges look for | In this entry |
|---|---|
| **Public benchmarks** | [Indian GST invoices](https://huggingface.co/datasets/Divya52/indian-gst-invoices), a public benchmark with exactly our nine values: 197 pages, 40 more with Hindi or Kannada, 24 more that try to trick the reader. Its labels are not ours |
| **Gaps filled with our own test set** | That benchmark is made up, so we labelled 345 real bills from public picture collections: 231 of a pharmacy, 114 of a grocery shop. Program, labels and pass marks were fixed before Patram read them |
| **Fair baselines**, on the same pages | Patram asked once; Patram that takes only what it is at least 95% certain of; the small OCR without Patram; Bahi with one part taken away; uncompressed Patram |
| **Honest look at failures** | We missed our own mark for wrong values on real bills, in every version. Each wrong value on the grocery bills stands with its cause in `runs/grocery/README.md` and `runs/grocery2/README.md` |
| **Beyond basic OCR** | Three kinds of prompts: a copy with a fixed format (plain text, one line per table row, cells split by a bar), the nine values as JSON, and single spots read again, cut out and enlarged. **Abstention:** Patram may answer `null`, and Bahi also asks a person if Patram is less than 75% certain of a character |
| **Ways around the model's limits** | See the next table |
| **A real user** | A small shop that types nine values from every purchase bill to get its tax back |
| **Works end to end** | From the photo to the Excel file and the check against the tax portal. [Demo](https://phantsam.github.io/bahi/), video, write-up, 76 tests |

| Limit of Patram 1.5 | Our way around it |
|---|---|
| The published weights need a card with 20 GB or more | Language part at 4 bits in llama.cpp, vision part at 16 bits in PyTorch: 7.7 GB. After Bahi's checks 358 of 360 values are the same as with the uncompressed model |
| A direct answer often picks the wrong amount | Bahi searches Patram's own copy of the page for the one set of numbers that proves itself: rate × value = tax |
| Small print is lost on a whole page | Two enlarged halves, then a closer look at each doubtful spot |
| Copying a page takes long | The small OCR's text is offered as a guess. Patram accepts or refuses every piece |
| The model card lists English only | On bills with names and goods in Hindi or Kannada, Bahi takes 99.4% of the values and none is wrong |

**Why not SROIE or CORD?** These well-known sets hold shop receipts. SROIE labels company, date, address and total; CORD labels the lines and sums of Indonesian receipts. Neither labels two GST numbers, a bill number and the tax split into CGST, SGST and IGST, so they cannot show whether Bahi's checks work.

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

The same checker, version 4, with the same saved replies, but one reader taken away (`python tools/parts.py`). It was built for all parts together, so this shows what Bahi loses, not how good another program could be.

<!-- parts -->
|  | Grocery bills 2: taken | wrong among the taken | Public GST benchmark: taken | wrong among the taken |
|---|---|---|---|---|
| All parts (version 4) | 86.5% | 6 of 463 (1.30%) | 98.4% | 0 of 1744 (0.00%) |
| Without the closer look | 84.5% | 6 of 452 (1.33%) | 98.0% | 0 of 1738 (0.00%) |
| Without the small OCR as second witness | 72.9% | 4 of 390 (1.03%) | 86.2% | 0 of 1529 (0.00%) |
| Without Patram's copies, only its answers | 73.3% | 5 of 392 (1.28%) | 68.5% | 0 of 1215 (0.00%) |
| Without Patram, the small OCR alone | 60.7% | 28 of 325 (8.62%) | 72.8% | 24 of 1291 (1.86%) |
<!-- end of parts -->

### If a digit is misread

The checks must catch a wrong digit even when the reading looks fine. So `python tools/misread.py` changes one digit of one amount in the saved readings of every real bill and lets Bahi decide again:

<!-- stress -->
| One digit of one amount is misread | Version 3: a wrong amount passes | Version 4: a wrong amount passes |
|---|---|---|
| by Patram alone | 38 of 332 bills | 5 of 332 bills |
| by Patram and the small OCR in the same way | 71 of 332 bills | 51 of 332 bills |
<!-- end of stress -->

## Speed

The language part of Patram runs in the official llama.cpp build, which does not know Patram's vision part. So Bahi computes the picture in PyTorch and hands the result over. While Patram copies the page, the small OCR's text is offered as a guess of what comes next. Patram accepts or refuses every piece of it, so one step can write many pieces at once.

<!-- speed -->
Laptop with an NVIDIA RTX 4060 (8 GB), one page after the other, nothing else on the card. A page means the whole work: straightening, five answers of Patram, the second witness, and the closer look where it was needed. The times are from version 3. Version 4 reads the pages in the same way, and its closer looks took less time on every test set.

| | |
|---|---|
| Seconds a page: average | 27 |
| Half of the pages took at most / one in ten took longer than | 25 / 39 seconds |
| Pages a minute | 2.2 |
| Memory of the card | 7.7 GB |
| 1,000 pages | 7.6 hours, 0.7 kWh, about ₹7 of electricity |

The large grocery photos took 48 seconds on average the first time and 39 the second time, with other programs open. The card's power was measured (53 W on average). 45 W for the rest of the laptop and ₹10 per kWh are assumed. For comparison: a cloud service for invoices, Google's Invoice Parser, costs [10 US dollars for 1,000 pages](https://cloud.google.com/document-ai/pricing), and the bills leave the shop.

What compression does, measured on the same 40 pages (15 real bills A, 25 of the benchmark, chosen in PLAN.md before the first page was read). This compares the sizes and is no further test. The pages were read and checked with version 3. The vision part always stays at 16 bits:

| Patram's language part | Values right | Taken | Wrong among the taken | Seconds a page | File | Layers on the card |
|---|---|---|---|---|---|---|
| 3 bits | 97.8% | 91.9% | 0 of 330 | 26 | 3.6 GB | all |
| 4 bits (used) | 97.8% | 93.9% | 0 of 337 | 27 | 4.5 GB | all |
| 5 bits | 98.1% | 93.9% | 0 of 337 | 78 | 5.2 GB | 31 of 33 |
| 6 bits | 97.8% | 93.9% | 0 of 337 | 98 | 6.0 GB | 27 of 33 |
| 8 bits | 98.1% | 93.9% | 0 of 337 | 125 | 7.8 GB | 21 of 33 |
| 16 bits (uncompressed) | 97.8% | 93.9% | 0 of 337 | - | 14.6 GB | does not fit |

From 4 bits up, every size takes the same number of values, and none of them is wrong. 3 bits takes a few less. Only 3 and 4 bits fit on the card: larger sizes keep some layers on the processor and take 3 to 5 times as long. 

**4 bits against uncompressed Patram.** The published weights do not fit into the memory of this laptop. So `tools/uncompressed.py` sends all pages through the original 16-bit layers one layer at a time, and repeats this until the uncompressed model agrees with every token of every text. The result is the text that it writes itself. Compression to 4 bits changes something in 96 of 200 texts: table signs, the order of the parts, a line left out, single characters. After the checks of version 3, all 360 of 360 values are the same, and so is every decision to take or to ask. With the rules of version 4 it is 358 of 360. The two others are on one bill: neither model reads the supplier's GST number right there, and Bahi asks for it both times, but it asks about the buyer's only once.
<!-- end of speed -->

## Limits

- <!-- newbills -->
  Version 4 has one clean test on real bills: 60 more bills of the grocery shop, labelled before Patram read them. It got 1.30% of the taken values wrong; our mark is 0.5%. Version 3 had two, and missed the mark on both: 0.71% on 70 bills of the pharmacy (C), 3.09% on its first 54 grocery bills.
<!-- end of newbills -->
- The real bills come from two shops, a pharmacy (about 25 suppliers) and a grocery shop (23 suppliers). In a new trade, expect more questions and more wrong values, as the first grocery bills show.
- On its learning bills version 4 gets 1 of 2,326 taken values wrong, on new ones 6 of 463. Only the second number says what a shop will see.
- Every photo is read on its own. The lines of a bill with several pages are not put together: the page with the total counts.
- If Patram and the small OCR misread a character in the same way in a bill number or a date, nothing catches it. In the clean tests this happened on 3 of the 231 pharmacy bills and on 6 of the 114 grocery bills.
- The labels of the real bills were made by a model that looked at each picture, with a script checking the sums. No person has checked them a second time (`bench/real/README.md`, `bench/grocery/README.md`, `bench/grocery2/README.md`).
- Only three of the real bills were written by hand. Bahi took 7 of their 26 values, all right, and asked for the rest. The benchmark has a bill book layout, but in a handwriting font.
- The GSTR-2B comparison was built from the published file format and tested with made-up files, not with a real file of the portal.
- New bills were read on Windows only. The setup for Linux is written, but it was never run there. Scoring and the demo need no graphics card.
- Bahi does not decide whether a purchase may be claimed at all, for example for own use.

## Data and licences

Real bills: [Indian pharmacy invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices) by rajdeepsingh67, CC BY 4.0, with images from the "Medical Bills Dataset" by dhruvasingh on Kaggle, exported from the Roboflow project "docparse", CC BY 4.0. New real bills (B and C): 130 more pictures straight from that [Medical Bills Dataset](https://www.kaggle.com/datasets/dhruvasingh/medical-bills-dataset), MIT according to its page. Grocery bills: 114 photos of the [Indian Grocery Tax Invoice Image Dataset](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset) by Surajit Sadhukhan, CC BY 4.0. Benchmark: [Indian GST invoices](https://huggingface.co/datasets/Divya52/indian-gst-invoices) by Divya52, CC BY 4.0. The pictures are not copied here; `tools/get_bills.py` fetches them. In the saved replies of Patram, phone, account and e-mail details are blanked. All bills in `demo/` are made up, with GST numbers that belong to nobody.

Model: [Patram 1.5 7B](https://huggingface.co/bharatgenai/Patram1.5-7B) by BharatGen, Apache 2.0. Engine: [llama.cpp](https://github.com/ggml-org/llama.cpp), MIT. Second witness: PP-OCRv4 through RapidOCR, Apache 2.0. The code of Bahi: MIT.
