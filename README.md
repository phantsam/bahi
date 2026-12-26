# Bahi (बही): purchase bills into the books, checked

Bahi reads the purchase bills of a small shop with **Patram 1.5** on the shop's own laptop, writes the purchase register for the GST return, and asks a person only where it is not sure. Nothing leaves the computer.

Entry for Track 4, *Built for Bharat*, of the Patram Innovision Hackathon.

![The screen of Bahi: the list of bills, the bill, and the one value that needs a look](docs/shot.jpg)

## Results

Locked test sets: the program, the labels and the pass marks were fixed ([PLAN.md](PLAN.md), git tag `frozen`) before Patram read a page of them. For real bills the marks are: at least 85% of the values taken without a question, at most 0.5% of the taken values wrong, at least 50% of the bills without a question.

All three versions missed the mark for wrong values on real bills. After each miss we looked for the causes, froze a new version (tags `frozen-2`, `frozen-3`) and gave it real bills that it had never seen: A was the test of version 1, B of version 2, C of version 3. **Version 3 takes most and errs least, but 0.71% is still above 0.5%.** It was not changed after that. All versions are scored on everything, and `runs/first/`, `runs/second/` and `runs/third/` keep the first outputs as they were.

<!-- results -->
|  | Real bills (101): taken | wrong among the taken |
|---|---|---|
| Patram asked once, everything believed | 100.0% | 153 of 906 (16.89%) |
| Patram asked once, believed where it is at least 95% certain | 51.8% | 4 of 469 (0.85%) |
| Bahi, first version | 91.4% | 17 of 828 (2.05%) |
| **Bahi, version 2** | 91.7%\* | 3 of 831 (0.36%)\* |
| Bahi, version 2, in one shop: knows its own number and earlier suppliers | 93.2%\* | 1 of 844 (0.12%)\* |
| Bills where version 2 asks nothing | 69%\* |  |

\* Version 2 was changed after the first test on these 101 bills, so its numbers there are no test.

Pass marks, written down before the first page was read:

- Real bills, first version. Passed: values taken, at least 85%: 91.4%. MISSED: wrong among the taken, at most 0.5%: 2.05%. Passed: bills without a question, at least 50%: 67.3%
- Passed: half of the real bills in 35 seconds or less: 30 seconds
<!-- end of results -->

### By value

<!-- values -->
<!-- end of values -->

### All versions on all sets

<!-- versions -->
<!-- end of versions -->

*Taken* means that Bahi writes the value into the register without asking. *Plain Patram* is the same model, asked once for all nine values, everything believed.

## For judges

| What you want to see | How | Needs |
|---|---|---|
| Every number above, from the saved replies of Patram | `python evaluate.py` | Python 3.11 or newer, about a minute |
| The program with made-up bills | `python -m bahi.server --demo` | the same |
| **Your own bills** | `python tools/setup_model.py --home models`, then `python -m bahi.server` | NVIDIA card with 8 GB, 40 GB of disk while it sets up, a Hugging Face sign-in that has accepted the terms of Patram 1.5 |
| The locked sets read again by Patram | `python tools/get_bills.py`, then `python evaluate.py --read all --runs again` | the same card, about two hours |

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
  On the real bills its copy holds 93% of the printed values, its direct answer names 84%. For the taxable value it is 83% against 52%.
<!-- end of why -->
  A direct answer often picks the wrong amount: a line total, an old balance, the tax of one rate.
- **The bill proves itself.** `bahi/books.py` searches all numbers that Patram copied for the one set in which rate × taxable value = tax, the parts add up, and the rounded total is right. A value counts as proven only if no other set fits nearly as well, if the total is named for the whole page, and if the second witness sees no other digit where the arithmetic cannot tell.
- **Names and numbers have no arithmetic.** GST numbers carry a check digit. Bill numbers and dates must be read the same way several times, and a small classic OCR (15 MB, on the processor) must see the same characters. If one reading of a bill number is longer than another, or the readings do not agree whose GST number it is, Bahi asks. A number behind "phone" or "licence" is no bill number, and a supplier's GST number on the buyer's side of the bill is asked. The second witness never fills in a value. Where it sees another digit, its reading is offered as a choice.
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
<!-- end of parts -->

## Speed

The language part of Patram runs in the official llama.cpp build, which does not know Patram's vision part. So Bahi computes the picture in PyTorch and hands the result over. While Patram copies the page, the small OCR's text is offered as a guess of what comes next. Patram accepts or refuses every piece of it, so one step can write many pieces at once.

<!-- speed -->
**Placeholder**
<!-- end of speed -->

## Limits

- <!-- newbills -->
  Version 2 has no clean test on real bills yet: it learned from the 101 that we have. Its tests are the public benchmark, the Indian scripts and the attacks.
<!-- end of newbills -->
- The real bills come from one pharmacy and about 25 suppliers. For new kinds of forms, expect more questions.
- If Patram and the small OCR misread a character in the same way in a bill number or a date, nothing catches it. This happened on 3 of 231 real bills.
- The labels of the real bills were made by a model that looked at each picture, with a script checking the sums. No person has checked them a second time (`bench/real/README.md`).
- Real handwriting was not tested. The benchmark has a bill book layout, but in a handwriting font.
- The GSTR-2B comparison was built from the published file format and tested with made-up files, not with a real file of the portal.
- Bahi does not decide whether a purchase may be claimed at all, for example for own use.

## Data and licences

Real bills: [Indian pharmacy invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices) by rajdeepsingh67, CC BY 4.0, with images from the "Medical Bills Dataset" by dhruvasingh on Kaggle, exported from the Roboflow project "docparse", CC BY 4.0. New real bills (B and C): 130 more pictures straight from that [Medical Bills Dataset](https://www.kaggle.com/datasets/dhruvasingh/medical-bills-dataset), MIT according to its page. Benchmark: [Indian GST invoices](https://huggingface.co/datasets/Divya52/indian-gst-invoices) by Divya52, CC BY 4.0. The pictures are not copied here; `tools/get_bills.py` fetches them. In the saved replies of Patram, phone, account and e-mail details are blanked. All bills in `demo/` are made up, with GST numbers that belong to nobody.

Model: [Patram 1.5 7B](https://huggingface.co/bharatgenai/Patram1.5-7B) by BharatGen, Apache 2.0. Engine: [llama.cpp](https://github.com/ggml-org/llama.cpp), MIT. Second witness: PP-OCRv4 through RapidOCR, Apache 2.0. The code of Bahi: MIT.
