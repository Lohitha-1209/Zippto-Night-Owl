# Zippto Night Owl: are late-night orders making or losing money?

Zippto, a 10-minute grocery app, began delivering between midnight and 4 AM in four cities on 28 September 2026, and waived the delivery fee for a random half of users. This project checks whether those night orders pay for themselves.

## Links
- **Dashboard (Tableau Public):** https://public.tableau.com/app/profile/lohitha.m2387/viz/ZIPPTONIGHTOWL/ZipptoNightOwlDashboard
- **Report:** [reports/report.pdf](reports/report.pdf)
- **CFO memo:** [reports/cfo_memo.pdf](reports/cfo_memo.pdf)

## Answer
**Nights are losing money.** A night order loses ₹21.52 after costs; a day order earns ₹97.17. A night store gets about 33 orders a night and needs about 47 to break even.

**Recommendation:** end the free-delivery waiver, trial paid night delivery in Bengaluru and Mumbai for four weeks, and pause it in Gurugram and Hyderabad. The city split is a modelled scenario, not a tested result.

## The 12 questions
| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders after cleaning | 316,981 |
| 2 | Net GMV since launch | Bengaluru ₹3.21 cr, Mumbai ₹2.92 cr, Gurugram ₹1.70 cr, Hyderabad ₹1.68 cr |
| 3 | Night share of orders | 16.89% |
| 4 | Average order value | Night ₹475.08, day ₹575.30 |
| 5 | On-time rate | Night 80.31%, day 66.58% |
| 6 | Contribution margin per order | Night −₹21.52, day ₹97.17 |
| 7 | Most negative night margin | Hyderabad (−₹52.14) |
| 8 | Night repeat rate | 85.72% |
| 9 | Refund rate | Night 2.72%, day 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw rows stamped in UTC | 102,224 |
| 12 | Night orders per assigned user | Free 0.7467, control 0.6501, lift 14.85% |

Queries are in [sql/questions.sql](sql/questions.sql).

## Data cleaning
| Issue | Fix |
|---|---|
| `legacy_pos` times in UTC, `app` times in IST | Added 5h30m to UTC rows |
| Several spellings per city | Mapped to four names |
| Duplicate order rows | Kept one row per `order_id` |
| Test orders | Removed |
| Refunds stored as negative rows | Attached to the original order |
| Cancelled orders | Excluded |

Row counts before and after each step are in [notebooks/01_cleaning.ipynb](notebooks/01_cleaning.ipynb).

## Method
- **Night:** 00:00 to before 04:00 IST. **Since launch:** from 28 September 2026.
- **Margin:** 22% × (GMV − discount) + delivery fee − rider cost for the hour − ₹7 packaging − night store cost.
- **Store cost:** ₹2,300 per night store per night, shared over that night's orders. All 896 store-nights had orders.
- **Refunds:** not deducted in the headline margin. Deducting refunded GMV in full gives −₹34.44 per night order.
- **Duplicates:** 3,702 counted before removing test rows (3,685 if tests are removed first).
- **Experiment:** compared by customer, with bootstrap 95% confidence intervals and weekly lift.

## Experiment result
Free delivery raised night orders per user by 14.85% on average, but the lift fell from about 37% in week 1 to about 0% in week 8. It did not clearly change conversion or order value, and total margin per user was lower.

## Limits
Only 8 weeks of night data, both groups share stores and riders, signup date differs slightly between groups, and day-time store costs are not in the data.

## Bonus
- Day ordering of night users: no clear extra day orders.
- Four-week night demand forecast, tested on a 2-week holdout.

## Future work
An AI assistant for recommendations is planned but not yet built. A store owner would ask a question such as "Should I deliver at 1 AM in Mumbai?" and get an answer based on the order data, covering:
- whether the delivery is likely to make a profit or a loss
- the reason, using orders, costs and delivery fee
- what to change, such as the fee or the number of night orders needed
 
The figures would be calculated from the data, with the assistant explaining them.

## AI use
An AI assistant wrote the cleaning, analysis and report code and drafted the text. The Tableau dashboard was built by the author. The checks and an example of where the AI was wrong are in section 6 of the report.

## Folder guide
| Path | Contents |
|---|---|
| `notebooks/` | 01 cleaning, 02 unit economics, 03 questions, 04 experiment, 05 bonus |
| `src/` | Notebook sources and build scripts |
| `sql/` | Queries for the 12 questions |
| `reports/` | Report and CFO memo |
| `figures/` | Charts used in the report |
| `data/answers.csv` | Answer table with queries |

## How to run
1. Unzip the official dataset into `data/`.
2. `pip install -r requirements.txt`
3. `python src/build.py` runs the notebooks
