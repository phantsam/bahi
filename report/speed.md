Hardware: laptop with an NVIDIA RTX 4060 (8 GB), pages processed one after the other, no other program using the GPU. The time per page includes rotation, the five readings by Patram, the OCR cross-check, and the second reading where it was needed. The times were measured with version 3. Version 4 reads the pages in the same way, and its second readings took less time on every test set.

| | |
|---|---|
| Mean time per page | {{sizes.Q4_K_M.seconds.mean|0}} seconds |
| Median / 90th percentile | {{sizes.Q4_K_M.seconds.middle|0}} / {{sizes.Q4_K_M.seconds.slow_tenth|0}} seconds |
| Pages per minute | {{sizes.Q4_K_M.seconds.pages_per_minute|1}} |
| GPU memory | {{sizes.Q4_K_M.memory_gb|1}} GB |
| 1,000 pages | {{sizes.Q4_K_M.hours_1000|1}} hours, {{sizes.Q4_K_M.kwh_1000|1}} kWh, about ₹{{sizes.Q4_K_M.rupees_1000|0}} of electricity |

The large grocery photos took {{grocery.seconds.mean|0}} seconds on average in the first test and {{grocery2.seconds.mean|0}} in the second, with other programs running. The power of the GPU was measured ({{sizes.Q4_K_M.watt}} W on average); {{assumed.rest_watt}} W for the rest of the laptop and ₹{{assumed.rupees_per_kwh}} per kWh are assumptions. For reference, Google's Invoice Parser is listed at [10 US dollars per 1,000 pages](https://cloud.google.com/document-ai/pricing). Its accuracy on these bills was not measured, and the price of the laptop is not included in the figures above.

**Quantisation.** The language model was compared at several precisions on the same {{sizes.Q4_K_M.pages}} pages (15 from real bills A and 25 from the benchmark, chosen in PLAN.md before the first page was read). The pages were read and checked with version 3. The vision encoder always runs at 16 bits. The comparison concerns model size only and is not an additional accuracy test.

SIZES

All precisions from 4 bits upwards accepted the same number of values, and none of the accepted values was wrong. At 3 bits slightly fewer values were accepted. Only the 3-bit and 4-bit models fit completely on the GPU. With larger models some layers run on the CPU, and a page takes 3 to 5 times as long.

**4-bit model compared with the original.** The published weights do not fit in the memory of this laptop. `tools/uncompressed.py` therefore runs the original 16-bit layers one at a time and repeats the process until the original model agrees with every token of every output text. The 4-bit model produced a different text in {{same.texts_differ}} of {{same.texts}} cases; the differences include table symbols, the order of sections, a missing line and single characters. After the checks of version 3, all {{same.values_same}} of {{same.values}} values and all decisions were identical. With version 4, {{same4.values_same}} of {{same4.values}} were identical. The two differences are on one bill, where neither model reads the supplier's GST number correctly. It is flagged in both cases, while the buyer's number is flagged in only one.
