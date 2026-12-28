# Texts for the submission form

Nothing here has been sent. Copy each part into the field with the same name.

## Title

Bahi (बही): purchase bills into the books, checked

## Theme

Track 4: Built for Bharat

## Description

**The problem.** A chemist gets paper bills from two dozen suppliers, each with its own form. To claim back the GST on them, somebody types nine values from every bill, and they must match what the supplier reported. A reader that is usually right does not save this work, because nobody knows which value is wrong.

**What Bahi does.** Patram 1.5 reads photos, scans and PDF files of the bills on the shop's own laptop. Bahi writes a value into the purchase register only if the bill itself proves it, and asks about the others, with the spot on the bill, the reason and the likely answer. Then it compares the register with the GSTR-2B file of the tax portal and shows which credit is at risk. The result is an Excel file. The screen is in English and Hindi. Nothing leaves the computer.

**Why it works.** Patram's copy of a bill is better than its answers: on the real bills A the copy holds {{real.copies.copied_pct|0}}% of the printed values, the direct answer names {{real.copies.named_pct|0}}%. So Patram reads five times, looks closer where something is in doubt, and Bahi searches the copied numbers for the one set in which rate × value = tax, the parts add up and the rounded total is right. GST numbers have a check digit; bill numbers and dates must be read the same way several times. There is no template for any supplier.

**Results on locked test sets**, fixed before Patram read a page of them. Our mark for wrong values was at most 0.5% of the taken ones. All four versions missed it on real bills. After each miss we froze a new version and gave it bills that it had never seen. Bills A to C are from a pharmacy. Version 3 then read the bills of a grocery shop, a trade that it had never met, and did worse there. Version 4, the current one, learned from those and was tested on {{grocery2.bills}} other bills of that shop. It passes our marks for values taken and for bills without a question, and misses the one for wrong values. All scores stay:

RESULTLINES

**Speed.** On a laptop with an RTX 4060 (8 GB): {{sizes.Q4_K_M.seconds.mean|0}} seconds a page on average, {{sizes.Q4_K_M.seconds.pages_per_minute|1}} pages a minute, 1,000 pages for about ₹{{sizes.Q4_K_M.rupees_1000|0}} of electricity. Patram's language part is compressed to 4 bits. On 40 pages this changes the result for {{same4.values_differ}} of {{same4.values}} values compared with uncompressed Patram.

**Limits.** NEWBILLS The real bills come from two shops, a pharmacy and a grocery shop, and about 48 suppliers. Only three of the real bills were written by hand. A real GSTR-2B file was not tested.

**Check it yourself.** Every reply of Patram is saved in the repository, https://github.com/phantsam/bahi. `python evaluate.py` prints every number in about two minutes, without a graphics card. The demo runs in the browser: https://phantsam.github.io/bahi/

## Instructions to run

Every number, no graphics card:

    pip install -r requirements.txt
    python evaluate.py

The program with made-up bills:

    python -m bahi.server --demo

Your own bills, NVIDIA card with 8 GB, Windows (accept the terms of Patram 1.5 on Hugging Face first, then `hf auth login`):

    pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
    pip install -r requirements-gpu.txt
    python tools/setup_model.py
    python -m bahi.server

## Files and links

| Field | What to put there |
|---|---|
| Presentation | `report/slides.pdf` |
| Video URL | upload `media/bahi.mp4` first, then paste its link |
| Demo link | https://phantsam.github.io/bahi/ |
| Repository URL | https://github.com/phantsam/bahi |
| Additional file | `report/writeup.pdf` |
| Snapshots | `report/img/question.png`, `report/img/credit.png`, `report/img/hindi.png` |
