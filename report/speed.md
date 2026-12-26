Laptop with an NVIDIA RTX 4060 (8 GB), one page after the other, nothing else on the card. A page means the whole work: straightening, five answers of Patram, the second witness, and the closer look where it was needed.

| | |
|---|---|
| Seconds a page: middle / slowest tenth | {{sizes.Q4_K_M.seconds.middle|0}} / {{sizes.Q4_K_M.seconds.slow_tenth|0}} |
| Pages a minute | {{sizes.Q4_K_M.seconds.pages_per_minute|1}} |
| Memory of the card | {{sizes.Q4_K_M.memory_gb|1}} GB |
| 1,000 pages | {{sizes.Q4_K_M.hours_1000|1}} hours, {{sizes.Q4_K_M.kwh_1000|1}} kWh, about ₹{{sizes.Q4_K_M.rupees_1000|0}} of electricity |

The card's power was measured ({{sizes.Q4_K_M.watt}} W on average). {{assumed.rest_watt}} W for the rest of the laptop and ₹{{assumed.rupees_per_kwh}} per kWh are assumed. For comparison: a cloud service for invoices, Google's Invoice Parser, costs [10 US dollars for 1,000 pages](https://cloud.google.com/document-ai/pricing), and the bills leave the shop.

What compression does, measured on the same {{sizes.Q4_K_M.pages}} locked pages (15 real bills, 25 of the benchmark, fixed in PLAN.md before the first page was read). The vision part always stays at 16 bits:

SIZES

A size that does not fit on the card keeps some layers on the processor. That makes it slow, not less exact.
