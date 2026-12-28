# Texts for the submission form

Copy each part into the field with the same name.

## Title

Bahi (बही): purchase bills into the books, checked

## Theme

Track 4: Built for Bharat

## Description

**The problem.** A chemist gets paper bills from two dozen suppliers, each with its own form. To claim back the GST on them, somebody types nine values from every bill, and they must match what the supplier reported. A reader that is usually right does not save this work, because nobody knows which value is wrong.

**What Bahi does.** Patram 1.5 reads photos, scans and PDF files of the bills on the shop's own laptop. Bahi writes a value into the purchase register only if the bill itself proves it, and asks about the others, with the spot on the bill, the reason and the likely answer. Then it compares the register with the GSTR-2B file of the tax portal and shows which credit is at risk. The result is an Excel file. The screen is in English and Hindi. Nothing leaves the computer.

**Why it works.** Patram's copy of a bill is better than its answers: on 101 real bills the copy holds {{real.copies.copied_pct|0}}% of the printed values, the direct answer names {{real.copies.named_pct|0}}%. So Patram reads five times, looks closer where something is in doubt, and Bahi searches the copied numbers for the one set in which rate × value = tax, the parts add up and the rounded total is right. GST numbers have a check digit; bill numbers and dates must be read the same way several times. There is no template for any supplier.

**Results.** All bills, right values and pass marks were fixed before Patram read a page.

- 60 new real bills of a grocery shop with {{grocery2.values}} values (Bahi had learned from other bills of this shop): Patram alone gets PLAINWRONG wrong. Bahi lets {{grocery2.sure_wrong}} through and asks a person about ASKED.
- Of the values that Bahi takes there, {{grocery2.wrong_pct|1}}% are wrong. Our own mark was 0.5%, so we missed it. {{grocery2.bills_no_question}} of the {{grocery2.bills}} bills need no question at all.
- Public GST benchmark, {{gst.bills}} bills: Bahi takes {{gst.taken_pct|1}}% of the values, 0 of {{gst.sure}} wrong. Patram alone: {{gst.plain_wrong|1}}% wrong.
- {{scripts.bills}} bills in Hindi or Kannada: 0 of {{scripts.sure}} wrong. Patram alone: {{scripts.plain_wrong|1}}% wrong.
- 24 bills that try to trick the reader: none gets a wrong value past Bahi, 5 get one past Patram alone.

Earlier versions got 0.7% to 3.1% wrong on other real bills. The benchmark had been scored with them before, but no rule comes from it. The write-up and the README show every version.

**Benchmarks and baselines.** Public benchmark: Indian GST invoices (Divya52 on Hugging Face), 261 pages that carry exactly our nine values. SROIE and CORD label no GST numbers and no split of the tax, so they do not fit. The gap, real photos, is filled with 345 real bills that we labelled. Baselines on the same pages: Patram asked once, Patram that takes only what it is at least 95% certain of, the small OCR alone, and Bahi with one part taken away.

**Use of Patram 1.5.** Copy prompts with a fixed format, questions with JSON answers, single spots read again enlarged, and abstention: Patram may answer null, and Bahi asks a person where Patram is unsure. Ways around its limits: it needs a card with 20 GB, so its language part runs at 4 bits and fits into 8 GB; its answers often pick the wrong amount, so the arithmetic of the bill decides over its copy; its card lists only English, yet on bills with Hindi and Kannada names none of the taken values is wrong.

**Speed.** On a laptop with an RTX 4060 (8 GB): {{sizes.Q4_K_M.seconds.mean|0}} seconds a page on average, {{sizes.Q4_K_M.seconds.pages_per_minute|1}} pages a minute, 1,000 pages for about ₹{{sizes.Q4_K_M.rupees_1000|0}} of electricity. Patram's language part is compressed to 4 bits. On 40 pages this changes the result for {{same4.values_differ}} of {{same4.values}} values compared with uncompressed Patram.

**Limits.** In a trade that it had never met, the version before got {{grocery.versions.3.wrong_pct|1}}% wrong; version 4 has one clean test on real bills so far. The real bills come from two shops, a pharmacy and a grocery shop, and about 48 suppliers. An AI model wrote down their right values from the photos and a script checked the sums; no person checked them again. Only three were written by hand. A real GSTR-2B file was not tested.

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
| Video URL | https://youtu.be/DvI4z2-gArs |
| Demo link | https://phantsam.github.io/bahi/ |
| Repository URL | https://github.com/phantsam/bahi |
| Additional file | `report/writeup.pdf` |
| Snapshots | `report/img/question.png`, `report/img/slide7.png`, `report/img/credit.png`, `report/img/hindi.png` |
