# Labels of the 101 locked real bills

The bills are phone photos and scans of purchase bills of one pharmacy in Surat (2021 to 2024), published under CC BY 4.0. They come from about 25 suppliers with their own printed forms.
We do not copy the pictures here: `python tools/get_bills.py` fetches them from the place where they were published.

**How the labels were made.** On 26 Dec 2026, before Patram had read any of these bills:

1. A text model (DeepSeek) drafted labels from the text that came with the dataset.
2. An AI model looked at the picture of every bill and wrote the final value. No person has checked them a second time.
3. A script checked every row: GST check digit, rate x taxable value = tax, and the sum against the total. Every place where draft and label differed was looked at again.

**Rules**

- A value is written as printed. `-` means it is not printed on the page. `?` means it is printed but cannot be read by anyone (a punch hole goes through it); such a value is not scored.
- `a|b` means both are right. This is used when the bill itself prints two forms (692.96 in the line, 693.00 in the tax table), when zero and the letter O cannot be told apart, or when only the sum of both taxes is printed (then half of it or "not printed" are both right).
- `invoice_no` is the supplier's number without a following "/Credit".
- `taxable_value` is the sum over all tax rates after discount. If the bill prints only its parts, their sum counts.
- `grand_total` is the rounded amount to pay for this bill, never an old balance.
- `hold-13` is page 1 of 2, so its totals are not on the page. The top of `blind-078` is cut off.

The 33 `bill-*` pages of the same dataset were used to build the program. They are never reported as results.
