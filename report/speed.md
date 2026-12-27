Laptop with an NVIDIA RTX 4060 (8 GB), one page after the other, nothing else on the card. A page means the whole work: straightening, five answers of Patram, the second witness, and the closer look where it was needed. The times are from version 3. Version 4 reads the pages in the same way, and its closer looks took less time on every test set.

| | |
|---|---|
| Seconds a page: average | {{sizes.Q4_K_M.seconds.mean|0}} |
| Half of the pages took at most / one in ten took longer than | {{sizes.Q4_K_M.seconds.middle|0}} / {{sizes.Q4_K_M.seconds.slow_tenth|0}} seconds |
| Pages a minute | {{sizes.Q4_K_M.seconds.pages_per_minute|1}} |
| Memory of the card | {{sizes.Q4_K_M.memory_gb|1}} GB |
| 1,000 pages | {{sizes.Q4_K_M.hours_1000|1}} hours, {{sizes.Q4_K_M.kwh_1000|1}} kWh, about ₹{{sizes.Q4_K_M.rupees_1000|0}} of electricity |

The large grocery photos took {{grocery.seconds.mean|0}} seconds on average the first time and {{grocery2.seconds.mean|0}} the second time, with other programs open. The card's power was measured ({{sizes.Q4_K_M.watt}} W on average). {{assumed.rest_watt}} W for the rest of the laptop and ₹{{assumed.rupees_per_kwh}} per kWh are assumed. For comparison: a cloud service for invoices, Google's Invoice Parser, costs [10 US dollars for 1,000 pages](https://cloud.google.com/document-ai/pricing), and the bills leave the shop.

What compression does, measured on the same {{sizes.Q4_K_M.pages}} pages (15 real bills A, 25 of the benchmark, chosen in PLAN.md before the first page was read). This compares the sizes and is no further test. The pages were read and checked with version 3. The vision part always stays at 16 bits:

SIZES

From 4 bits up, every size takes the same number of values, and none of them is wrong. 3 bits takes a few less. Only 3 and 4 bits fit on the card: larger sizes keep some layers on the processor and take 3 to 5 times as long. 

**4 bits against uncompressed Patram.** The published weights do not fit into the memory of this laptop. So `tools/uncompressed.py` sends all pages through the original 16-bit layers one layer at a time, and repeats this until the uncompressed model agrees with every token of every text. The result is the text that it writes itself. Compression to 4 bits changes something in {{same.texts_differ}} of {{same.texts}} texts: table signs, the order of the parts, a line left out, single characters. After the checks of version 3, all {{same.values_same}} of {{same.values}} values are the same, and so is every decision to take or to ask. With the rules of version 4 it is {{same4.values_same}} of {{same4.values}}. The two others are on one bill: neither model reads the supplier's GST number right there, and Bahi asks for it both times, but it asks about the buyer's only once.
