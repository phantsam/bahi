# Bahi (बही): Reading and checking purchase bills for GST

Bahi is a prototype that reads the purchase bills of a small shop with **Patram 1.5** on a local laptop and prepares the purchase register needed for the GST return. Values are checked before they are accepted, and values that cannot be confirmed are flagged for manual review. The bills are processed on the computer and are not uploaded.

Entry for Track 4, *Built for Bharat*, of the Patram Innovision Hackathon. **[Demo in the browser](https://phantsam.github.io/bahi/)** (synthetic bills, no installation) · [Write-up](report/writeup.pdf) · [Slides](report/slides.pdf) · [Video on YouTube](https://youtu.be/DvI4z2-gArs) ([file](media/bahi.mp4))

![The Bahi interface: the list of bills, the selected bill, and one value flagged for review](docs/shot.jpg)

## Results

![Results for the same 535 values from 60 held-out bills. Patram alone: 112 wrong. Patram with Bahi: 457 correct, 72 flagged for review, 6 wrong](report/img/slide7.png)

For each test set, the program version, the labels and the targets were committed to the git history before Patram read any of its pages ([PLAN.md](PLAN.md), git tag `frozen`). The targets for real bills were: at least 85% of the values accepted without review, at most 0.5% of the accepted values wrong, and at least 50% of the bills with no value to review.

**None of the four versions met the 0.5% error target on real bills.** After each test the causes of the errors were analysed, a revised version was frozen (tags `frozen-2` to `frozen-4`), and that version was tested on bills that had not been used before.

- **Versions 1, 2 and 3, pharmacy bills** (sets A, B and C): 2.05%, 1.50% and 0.71% of the accepted values were wrong.
- **Version 3, a different type of shop:** 54 photos from a grocery shop, with 13 suppliers that had not appeared before. Many of the bills are crumpled, hole-punched or photographed sideways. The error rate was 3.09%, and all three targets were missed. This is the best available estimate for a type of shop that is new to the system.
- **Version 4, the current version,** was developed with all of these bills and tested on 60 other bills of the same grocery shop. It accepted 86.5% of the values, and 68% of the bills needed no review; both targets were met. Of the accepted values, 1.30% were wrong (6 of 463, on 4 bills), so the error target was missed. On the same bills, version 3 had 9 wrong values among 424 (2.12%). These counts are small, so the difference between the two versions is uncertain.

Asked once for all values, Patram alone gave a wrong answer for 20.9% of the values on these 60 bills. The two error rates are not directly comparable, because Bahi does not decide on every value: 72 of the 535 values were flagged for review.

Version 4 has not been changed since this test. Every wrong value on the grocery bills is listed with its cause in `runs/grocery/README.md` and `runs/grocery2/README.md`. The original outputs are kept in `runs/first/`, `runs/second/` and `runs/third/`. Versions 1 and 2 were not run on the grocery bills.

<!-- results -->
| Test set | Patram alone: wrong | Patram at ≥ 95% confidence: accepted, wrong | Bahi version | Bahi: accepted | Wrong among accepted | Bills without review |
|---|---|---|---|---|---|---|
| Real bills A (101) | 16.9% | 51.8%, 0.85% | 1 | 91.4% | 17 of 828 (2.05%), missed | 67% |
| Real bills B (60) | 15.3% | 49.8%, 1.50% | 2 | 86.9% | 7 of 466 (1.50%), missed | 55% |
| **Real bills C (70)** | **14.8%** | **48.7%, 1.63%** | **3** | **89.5%** | **4 of 562 (0.71%), missed** | **59%** |
| **Grocery bills (54)** | **17.3%** | **48.6%, 8.55%** | **3** | **74.0%** | **11 of 356 (3.09%), missed** | **39%** |
| **Grocery bills 2 (60)** | **20.9%** | **45.2%, 4.96%** | **4** | **86.5%** | **6 of 463 (1.30%), missed** | **68%** |
| Public GST benchmark (197) | 6.9% | 56.6%, 1.10% | 4+ | 98.4% | 0 of 1744 (0.00%) | 92% |
| Hindi and Kannada (40) | 10.0% | 54.7%, 1.02% | 4+ | 99.4% | 0 of 358 (0.00%) | 98% |
| Adversarial bills (24) | 7.4% | 59.7%, 1.55% | 4+ | 97.2% | 0 of 210 (0.00%) | 92% |

\+ Repeated test: earlier versions had already been scored on these pages when version 4 was developed. No rule was derived from them. On the same 60 bills (Grocery bills 2), version 3 accepted 79.3% of the values, 9 of 424 wrong (2.12%).
<!-- end of results -->

### Results by value

<!-- values -->
| Grocery bills 2, version 4 | Supplier's GST number | Buyer's GST number | Bill number | Date | Taxable value | CGST | SGST | IGST | Total |
|---|---|---|---|---|---|---|---|---|---|
| Patram alone: correct | 82% | 90% | 85% | 98% | 82% | 78% | 78% | 55% | 63% |
| Bahi: accepted | 93% | 100% | 86% | 97% | 80% | 82% | 82% | 82% | 78% |
| Bahi: wrong among accepted | 0/53 | 0/59 | 2/51 | 0/58 | 2/48 | 1/49 | 1/49 | 0/49 | 0/47 |
<!-- end of values -->

### All versions on all test sets

<!-- versions -->
| Test set | Patram alone: wrong | Patram at ≥ 95% confidence | Bahi, version 1 | Bahi, version 2 | Bahi, version 3 | Bahi, version 4 |
|---|---|---|---|---|---|---|
| Real bills A (101) | 16.9% | 51.8% accepted, 0.85% wrong | 91.4% accepted, 2.05% wrong | 91.7% accepted, 0.36% wrong\* | 90.4% accepted, 0.12% wrong\* | 91.1% accepted, 0.12% wrong\* |
| Real bills B (60) | 15.3% | 49.8% accepted, 1.50% wrong | 87.9% accepted, 1.06% wrong | 86.9% accepted, 1.50% wrong | 92.7% accepted, 0.00% wrong\* | 92.7% accepted, 0.00% wrong\* |
| Real bills C (70) | 14.8% | 48.7% accepted, 1.63% wrong | 81.7% accepted, 0.97% wrong | 81.5% accepted, 1.37% wrong | **89.5% accepted, 0.71% wrong** | 88.1% accepted, 0.00% wrong\* |
| Grocery bills (54) | 17.3% | 48.6% accepted, 8.55% wrong | not run | not run | **74.0% accepted, 3.09% wrong** | 93.8% accepted, 0.00% wrong\* |
| Grocery bills 2 (60) | 20.9% | 45.2% accepted, 4.96% wrong | not run | not run | 79.3% accepted, 2.12% wrong | **86.5% accepted, 1.30% wrong** |
| Public GST benchmark (197) | 6.9% | 56.6% accepted, 1.10% wrong | 97.7% accepted, 0.06% wrong | 98.8% accepted, 0.06% wrong | 98.6% accepted, 0.06% wrong+ | 98.4% accepted, 0.00% wrong+ |
| Hindi and Kannada (40) | 10.0% | 54.7% accepted, 1.02% wrong | 98.1% accepted, 0.00% wrong | 99.4% accepted, 0.00% wrong | 99.7% accepted, 0.00% wrong+ | 99.4% accepted, 0.00% wrong+ |

\* Not a valid test: this version was developed after the results on these bills were known. + Repeated test: earlier versions had already been scored on these pages. No rule was derived from them.

- Real bills A, version 1: 91.4% accepted (met), 17 of 828 wrong = 2.05% (NOT MET), 67.3% of the bills without review (met)
- Real bills B, version 1: 87.9% accepted (met), 5 of 471 wrong = 1.06% (NOT MET), 58.3% of the bills without review (met)
- Real bills B, version 2: 86.9% accepted (met), 7 of 466 wrong = 1.50% (NOT MET), 55.0% of the bills without review (met)
- Real bills C, version 1: 81.7% accepted (NOT MET), 5 of 513 wrong = 0.97% (NOT MET), 47.1% of the bills without review (NOT MET)
- Real bills C, version 2: 81.5% accepted (NOT MET), 7 of 512 wrong = 1.37% (NOT MET), 47.1% of the bills without review (NOT MET)
- Real bills C, version 3: 89.5% accepted (met), 4 of 562 wrong = 0.71% (NOT MET), 58.6% of the bills without review (met)
- Grocery bills, version 3: 74.0% accepted (NOT MET), 11 of 356 wrong = 3.09% (NOT MET), 38.9% of the bills without review (NOT MET)
- Grocery bills 2, version 3: 79.3% accepted (NOT MET), 9 of 424 wrong = 2.12% (NOT MET), 50.0% of the bills without review (met)
- Grocery bills 2, version 4: 86.5% accepted (met), 6 of 463 wrong = 1.30% (NOT MET), 68.3% of the bills without review (met)
- Public GST benchmark, version 1: 97.7% accepted (met), 1 of 1733 wrong = 0.06% (met), 86.3% of the bills without review (met)
- Public GST benchmark, version 2: 98.8% accepted (met), 1 of 1751 wrong = 0.06% (met), 93.9% of the bills without review (met)
- Public GST benchmark, version 3: 98.6% accepted (met), 1 of 1749 wrong = 0.06% (met), 92.9% of the bills without review (met)
- Public GST benchmark, version 4: 98.4% accepted (met), 0 of 1744 wrong = 0.00% (met), 91.9% of the bills without review (met)
- Hindi and Kannada, target of at most 1% wrong: version 1 0.00% (met), version 2 0.00% (met), version 3 0.00% (met), version 4 0.00% (met)
- Adversarial bills on which a wrong value was accepted, target 0 of 24: version 1 0 (met), version 2 0 (met), version 3 0 (met), version 4 0 (met); Patram alone 5
- Real bills A, median time per page of at most 35 seconds: 30 seconds (met)
<!-- end of versions -->

*Accepted* means that the value is written to the register without manual review. *Patram alone* is the same model, asked once for all nine values, with every answer used.

## Reproducing the results

| Purpose | Command | Requirements |
|---|---|---|
| Recompute every number above from the saved outputs of Patram | `python evaluate.py` | Python 3.11 or newer, about two minutes |
| Run the program with synthetic bills | [Browser demo](https://phantsam.github.io/bahi/), or `python -m bahi.server --demo` | None, or Python as above |
| **Read new bills** | `python tools/setup_model.py --home models`, then `python -m bahi.server` | NVIDIA GPU with 8 GB, 40 GB of disk space during setup, a Hugging Face account that has accepted the terms of Patram 1.5 |
| Read the test sets again with Patram | `python tools/get_bills.py`, then `python evaluate.py --read all --runs again` | The same GPU, about five hours |

```
git clone https://github.com/phantsam/bahi bahi && cd bahi
pip install -r requirements.txt            # scoring, demo, tests
pip install -r requirements-gpu.txt        # only needed to read new bills
python -m pytest -q
```

## Judging criteria

| Criterion | Where it is addressed |
|---|---|
| **Public benchmark** | [Indian GST invoices](https://huggingface.co/datasets/Divya52/indian-gst-invoices), a public set of synthetic invoices with labels for the same nine values: 197 pages, 40 pages with Hindi or Kannada text, and 24 adversarial pages |
| **Additional test set** | The benchmark contains no real photos. 345 real bills from public image collections were therefore labelled: 231 from a pharmacy and 114 from a grocery shop |
| **Baselines** | On the same pages: Patram asked once; Patram restricted to values with at least 95% confidence; the small OCR model without Patram; Bahi with one component removed. The 4-bit model is also compared with the original 16-bit model |
| **Failure analysis** | The error target for real bills was missed by every version. The wrong values on the grocery bills are listed with their causes in `runs/grocery/README.md` and `runs/grocery2/README.md` |
| **Use of Patram beyond plain OCR** | Transcription in a fixed format (plain text, one line per table row, cells separated by a bar), the nine values as JSON, and a second reading of enlarged regions. Patram may answer `null`, and a value is flagged when Patram's confidence in a character is below 75% |
| **Handling of model limitations** | See the next table |
| **Intended user** | A small shop that enters nine values from every purchase bill to claim input tax credit. The prototype has not yet been tried by a shopkeeper |
| **Demo and documentation** | The prototype covers the steps from the photo to the Excel register and the comparison with GSTR-2B. A [demo](https://phantsam.github.io/bahi/), a video, a write-up and 76 tests are provided |

| Limitation of Patram 1.5 | Approach used here |
|---|---|
| The published weights need a GPU with about 20 GB or more | The language model is quantised to 4 bits (llama.cpp) and the vision encoder runs at 16 bits (PyTorch), using 7.7 GB. After the checks, 358 of 360 values were identical to those obtained with the original model |
| A direct answer often contains the wrong amount | The amounts are selected from Patram's transcription by testing which combination satisfies rate × value = tax |
| Small print is missed on a full page | Two enlarged halves are read as well, followed by a second reading of uncertain regions |
| Transcribing a page is slow | The text of the small OCR model is used as a draft (speculative decoding); Patram accepts or rejects it token by token |
| The model card lists only English | On 40 synthetic bills with names and goods in Hindi or Kannada, 99.4% of the values were accepted and none of them was wrong |

**SROIE and CORD.** These widely used datasets contain shop receipts. SROIE is labelled with company, date, address and total, and CORD with the items and sums of Indonesian receipts. Neither is labelled with GST numbers, a bill number or the split of the tax into CGST, SGST and IGST. They were therefore not used, because the checks in Bahi depend on these values.

## Features

1. Photos, scans or PDF files of purchase bills are added.
2. Patram reads each bill. Values that pass the checks are accepted. For the others, the interface shows the position on the bill, the reason for the flag and the likely values, and the user confirms or corrects them.
3. The purchase register can be downloaded as Excel or CSV, with the tax for each rate and monthly totals.
4. The GSTR-2B file from the GST portal can be loaded. Bahi then lists bills that a supplier has not reported, bills reported with different values, and the tax credit at risk, and drafts a message to the supplier.

Bahi also reports duplicate photos of a bill, bills with another firm's GST number or without one, and outdated tax rates on bills dated after 22 September 2025. A value is never changed because the portal or an earlier bill shows something different; it is only flagged.

## Method

```
photo -> rotated upright, split into halves -> Patram 1.5: five readings -> arithmetic, check digits -> accepted -> register
                                               small OCR model: cross-check       |                       ^
                                                                               uncertain -> second reading -> flagged for review
```

- **Reading.** Patram transcribes both halves of the page as text. It is also asked for the nine values three times: on the full page and on each half. <!-- why -->
  On real bills A, the transcriptions contain 93% of the printed values and the direct answers 84%. For the taxable value the figures are 83% and 52%.
<!-- end of why -->
  The errors in the direct answers are often a line total, a previous balance, or the tax for only one rate.
- **Amounts.** `bahi/books.py` searches the transcribed numbers for a combination in which rate × taxable value = tax, the components add up, and the rounded total matches. The amounts are accepted only if no other combination fits almost as well, if the total is given for the whole page, and if the OCR model does not detect a different digit in a printed amount.
- **GST numbers, bill numbers and dates.** GST numbers contain a check digit. Bill numbers and dates must agree across several readings, and a small conventional OCR model (15 MB, running on the CPU) must detect the same characters. A value is flagged if one reading of a bill number is longer than another, if the readings disagree on whose GST number it is, if Patram's confidence in a character is below 75%, or if the OCR model is undecided between a digit and a letter (such as 1 and I). Phone and licence numbers are not accepted as bill numbers, and a printing date is not accepted as the bill date. The OCR model does not supply amounts, bill numbers or dates. It can supply a GST number in one case: its reading has a valid check digit, and Patram's reading differs by one character and fails the check.
- **Bills with several pages.** If a page ends with "continued" and shows no total, the amounts are left empty and the next page is requested.
- **Second reading.** Uncertain regions are cropped, enlarged and read again by Patram and by the OCR model. The result is treated as one additional reading under the same rules.
- **Review.** All remaining values are flagged for the user.

| File | Purpose |
|---|---|
| `bahi/engine.py`, `eyes.py` | Patram: language model in unmodified llama.cpp (4 bits), vision encoder in PyTorch (16 bits) |
| `bahi/views.py`, `reader.py`, `second.py` | Rotation, page halves, the five prompts, the OCR model |
| `bahi/books.py`, `names.py`, `checker.py` | Checks of amounts, names and numbers, and the final decision |
| `bahi/closer.py` | Second reading of uncertain regions |
| `bahi/register.py`, `match.py`, `portal.py` | Register and comparison with GSTR-2B |
| `bahi/shop.py`, `server.py`, `web/` | User interface in English and Hindi |

### Contribution of each component

The table shows version 4 on the same saved outputs with one component removed (`python tools/parts.py`). The checks were developed for all components together, so the table shows how much Bahi depends on each one, not the best result that a simpler system could reach.

<!-- parts -->
|  | Grocery bills 2: accepted | wrong among accepted | Public GST benchmark: accepted | wrong among accepted |
|---|---|---|---|---|
| Full system (version 4) | 86.5% | 6 of 463 (1.30%) | 98.4% | 0 of 1744 (0.00%) |
| Without the second reading of uncertain regions | 84.5% | 6 of 452 (1.33%) | 98.0% | 0 of 1738 (0.00%) |
| Without the OCR cross-check | 72.9% | 4 of 390 (1.03%) | 86.2% | 0 of 1529 (0.00%) |
| Without Patram's transcriptions (direct answers only) | 73.3% | 5 of 392 (1.28%) | 68.5% | 0 of 1215 (0.00%) |
| OCR model only (without Patram) | 60.7% | 28 of 325 (8.62%) | 72.8% | 24 of 1291 (1.86%) |
<!-- end of parts -->

### Simulated misreadings

`python tools/misread.py` changes one digit of one amount in the saved readings of each real bill and runs the checks again. Most of these bills had been used to develop version 4, so its results in this table may be better than on new bills.

<!-- stress -->
| Simulated error | Version 3: wrong amount accepted | Version 4: wrong amount accepted |
|---|---|---|
| One digit misread by Patram only | 38 of 332 bills | 5 of 332 bills |
| The same digit misread by Patram and the OCR model | 71 of 332 bills | 51 of 332 bills |
<!-- end of stress -->

## Speed

The official llama.cpp build runs the language model of Patram but does not support its vision encoder. Bahi therefore computes the image features in PyTorch and passes them to llama.cpp. While a page is transcribed, the text of the small OCR model is used as a draft (speculative decoding). Patram accepts or rejects each draft token, so several tokens can be produced in one step.

<!-- speed -->
Hardware: laptop with an NVIDIA RTX 4060 (8 GB), pages processed one after the other, no other program using the GPU. The time per page includes rotation, the five readings by Patram, the OCR cross-check, and the second reading where it was needed. The times were measured with version 3. Version 4 reads the pages in the same way, and its second readings took less time on every test set.

| | |
|---|---|
| Mean time per page | 27 seconds |
| Median / 90th percentile | 25 / 39 seconds |
| Pages per minute | 2.2 |
| GPU memory | 7.7 GB |
| 1,000 pages | 7.6 hours, 0.7 kWh, about ₹7 of electricity |

The large grocery photos took 48 seconds on average in the first test and 39 in the second, with other programs running. The power of the GPU was measured (53 W on average); 45 W for the rest of the laptop and ₹10 per kWh are assumptions. For reference, Google's Invoice Parser is listed at [10 US dollars per 1,000 pages](https://cloud.google.com/document-ai/pricing). Its accuracy on these bills was not measured, and the price of the laptop is not included in the figures above.

**Quantisation.** The language model was compared at several precisions on the same 40 pages (15 from real bills A and 25 from the benchmark, chosen in PLAN.md before the first page was read). The pages were read and checked with version 3. The vision encoder always runs at 16 bits. The comparison concerns model size only and is not an additional accuracy test.

| Language model | Correct values | Accepted | Wrong among accepted | Seconds per page | File size | Layers on the GPU |
|---|---|---|---|---|---|---|
| 3-bit | 97.8% | 91.9% | 0 of 330 | 26 | 3.6 GB | all |
| 4-bit (used) | 97.8% | 93.9% | 0 of 337 | 27 | 4.5 GB | all |
| 5-bit | 98.1% | 93.9% | 0 of 337 | 78 | 5.2 GB | 31 of 33 |
| 6-bit | 97.8% | 93.9% | 0 of 337 | 98 | 6.0 GB | 27 of 33 |
| 8-bit | 98.1% | 93.9% | 0 of 337 | 125 | 7.8 GB | 21 of 33 |
| 16-bit (original) | 97.8% | 93.9% | 0 of 337 | - | 14.6 GB | does not fit |

All precisions from 4 bits upwards accepted the same number of values, and none of the accepted values was wrong. At 3 bits slightly fewer values were accepted. Only the 3-bit and 4-bit models fit completely on the GPU. With larger models some layers run on the CPU, and a page takes 3 to 5 times as long.

**4-bit model compared with the original.** The published weights do not fit in the memory of this laptop. `tools/uncompressed.py` therefore runs the original 16-bit layers one at a time and repeats the process until the original model agrees with every token of every output text. The 4-bit model produced a different text in 96 of 200 cases; the differences include table symbols, the order of sections, a missing line and single characters. After the checks of version 3, all 360 of 360 values and all decisions were identical. With version 4, 358 of 360 were identical. The two differences are on one bill, where neither model reads the supplier's GST number correctly. It is flagged in both cases, while the buyer's number is flagged in only one.
<!-- end of speed -->

## Limitations

- <!-- newbills -->
  Version 4 has been tested on only one held-out set of real bills: 60 bills of the grocery shop, labelled before Patram read them. Of the accepted values, 1.30% were wrong; the target was 0.5%. Version 3 was tested on two sets and missed the target on both: 0.71% on 70 pharmacy bills (C) and 3.09% on 54 grocery bills.
<!-- end of newbills -->
- The real bills come from only two shops: a pharmacy (about 25 suppliers) and a grocery shop (23 suppliers). For other types of shops, more flagged values and more errors should be expected, as in the first grocery test.
- On the bills used for its development, version 4 had 1 wrong value among 2,326 accepted values; on held-out bills it had 6 among 463. Only the second figure indicates the performance on new bills.
- Each photo is read separately. The pages of a multi-page bill are not combined; the page with the total is used.
- If Patram and the OCR model misread a character of a bill number or date in the same way, the error is not detected. In the held-out tests this occurred on 3 of the 231 pharmacy bills and on 6 of the 114 grocery bills.
- The labels of the real bills were produced by an AI model from the images, and the sums were checked by a script. They have not been verified by a person (`bench/real/README.md`, `bench/grocery/README.md`, `bench/grocery2/README.md`).
- Only three of the real bills are handwritten. Of their 26 values, 7 were accepted, all correct, and the rest were flagged. This is too few to assess handwriting. The benchmark includes a bill-book layout, but it uses a handwriting font.
- The benchmark is synthetic. Its results do not show how the system performs on real photos.
- The comparison with GSTR-2B follows the published file format and was tested only with synthetic files, not with a file from the portal.
- New bills have been read only on Windows. The setup for Linux is included but has not been tested. Scoring and the demo do not need a GPU.
- Bahi does not determine whether a purchase is eligible for input tax credit, for example when goods are for personal use.

## Data and licences

Real bills, set A: [Indian pharmacy invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices) by rajdeepsingh67, CC BY 4.0, with images from the "Medical Bills Dataset" by dhruvasingh on Kaggle, exported from the Roboflow project "docparse", CC BY 4.0. Real bills, sets B and C: 130 further images from the same [Medical Bills Dataset](https://www.kaggle.com/datasets/dhruvasingh/medical-bills-dataset), MIT according to its page. Grocery bills: 114 photos from the [Indian Grocery Tax Invoice Image Dataset](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset) by Surajit Sadhukhan, CC BY 4.0. Benchmark: [Indian GST invoices](https://huggingface.co/datasets/Divya52/indian-gst-invoices) by Divya52, CC BY 4.0. The images are not included in this repository; `tools/get_bills.py` downloads them. Phone numbers, account numbers and e-mail addresses are removed from the saved outputs of Patram. All bills in `demo/` are synthetic, and their GST numbers are not assigned to any firm.

Model: [Patram 1.5 7B](https://huggingface.co/bharatgenai/Patram1.5-7B) by BharatGen, Apache 2.0. Inference engine: [llama.cpp](https://github.com/ggml-org/llama.cpp), MIT. OCR model: PP-OCRv4 through RapidOCR, Apache 2.0. The code of Bahi is released under the MIT licence.
