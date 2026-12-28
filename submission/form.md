# Texts for the submission form

Copy each part into the field with the same name.

## Title

Bahi (बही): Reading and checking purchase bills for GST

## Theme

Track 4: Built for Bharat

## Description

**Problem.** A small shop receives paper bills from many suppliers, each with its own layout. To claim input tax credit under GST, nine values are entered by hand from every bill, and the credit depends on the supplier having reported the same bill. A document reader that does not show which values are uncertain saves little of this work, because every value still has to be checked.

**System.** Patram 1.5 reads photos, scans and PDF files of the bills on a local laptop; the bills are not uploaded. Values that pass a set of checks are written to the purchase register. The others are flagged for review, with the position on the bill, the reason and the likely values. The register is exported to Excel and can be compared with the GSTR-2B file of the GST portal to find tax credit at risk. The interface is in English and Hindi.

**Method.** Patram's transcriptions contain more of the printed values than its direct answers: 93% against 84% on 101 real bills. Each page is therefore read five times (three sets of answers and two transcriptions), and the transcribed numbers are searched for a combination in which rate × taxable value = tax, the components add up and the rounded total matches. GST numbers are checked with their check digit. Bill numbers and dates must agree across several readings. Uncertain regions are enlarged and read again. No supplier-specific templates are used.

**Results.** The bills, labels and targets were fixed before Patram read any page.

- 60 held-out real bills of a grocery shop, 535 values (other bills of this shop had been used for development): Patram alone gave 112 wrong values. Bahi accepted 463 values, 6 of them wrong, and flagged 72 for review.
- The error rate among the accepted values was 1.3%. The target of 0.5% was missed. 41 of the 60 bills needed no review.
- Public GST benchmark, 197 synthetic bills: 98.4% of the values accepted, 0 of 1,744 wrong. Patram alone: 6.9% wrong.
- 40 synthetic bills with Hindi or Kannada text: 0 of 358 accepted values wrong. Patram alone: 10.0% wrong.
- 24 adversarial bills: no wrong value was accepted. Patram alone gave a wrong answer for the targeted value on 5.

Earlier versions had 0.7% to 3.1% wrong values on other real bills. The benchmark pages had already been scored with earlier versions, but no rule was derived from them. All versions are listed in the write-up and the README.

**Benchmark and baselines.** The public benchmark is Indian GST invoices (Divya52 on Hugging Face), 261 synthetic pages with labels for the same nine values. SROIE and CORD have no labels for GST numbers or the tax split and were not used. As the benchmark contains no real photos, 345 real bills were labelled in addition. The baselines, on the same pages, are Patram asked once, Patram restricted to values with at least 95% confidence, the small OCR model alone, and Bahi with one component removed.

**Use of Patram 1.5.** Patram is used for transcription in a fixed format, for questions with JSON answers, and for a second reading of enlarged regions. It may return null, and values with low confidence are flagged. The published weights need a GPU with about 20 GB. The language model was therefore quantised to 4 bits so that the system runs on 8 GB. On 40 pages this changed 2 of 360 results.

**Speed.** On a laptop with an RTX 4060 (8 GB), a page takes 27 seconds on average (2.2 pages per minute). The electricity for 1,000 pages is estimated at about ₹7.

**Limitations.** The real bills come from two shops, a pharmacy and a grocery shop, with about 48 suppliers. On the first bills of a new type of shop, version 3 had 3.1% wrong values. Version 4 has been tested on only one held-out set of real bills. The labels were made by an AI model from the photos; a script checked the sums, but no person verified them. Only three real bills are handwritten. The prototype has not been tested with a real GSTR-2B file or with a shopkeeper.

**Reproducibility.** All outputs of Patram are saved in the repository, https://github.com/phantsam/bahi. `python evaluate.py` recomputes the results in about two minutes without a GPU. A demo with synthetic bills runs in the browser: https://phantsam.github.io/bahi/

## Instructions to run

Recompute all results (no GPU needed):

    pip install -r requirements.txt
    python evaluate.py

Run the program with synthetic bills:

    python -m bahi.server --demo

Read new bills (Windows, NVIDIA GPU with 8 GB; first accept the terms of Patram 1.5 on Hugging Face and run `hf auth login`):

    pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
    pip install -r requirements-gpu.txt
    python tools/setup_model.py
    python -m bahi.server

## Files and links

| Field | Content |
|---|---|
| Presentation | `report/slides.pdf` |
| Video URL | https://youtu.be/DvI4z2-gArs |
| Demo link | https://phantsam.github.io/bahi/ |
| Repository URL | https://github.com/phantsam/bahi |
| Additional file | `report/writeup.pdf` |
| Snapshots | `report/img/question.png`, `report/img/slide7.png`, `report/img/credit.png`, `report/img/hindi.png` |
