# Retail Growth Analytics

**Business question:** a UK online gift shop can contact only some of its
customers. Who should it try to keep, and how can it check that this works?

Done with SQL on **541,909 real sales lines**, a backtest and a dashboard.

![Dashboard](results/figures/dashboard.png)

Open [`dashboard.html`](dashboard.html) after downloading it. It works offline.

## What I found

- **A few customers bring most of the money.** The top 10% made 60% of
  customer sales. 65% of customers ordered more than once.
- **New customers leave early.** In most monthly groups, only about 1 in 5
  bought again in the next month.
- **A simple rule was as good as machine learning.** I stood on 1 September
  2011 and picked 20% of customers with each method. Then I checked the next
  three months:

  | How to choose 20% of customers | Share of future sales |
  |---|---|
  | Money spent before | **68%** |
  | RFM score | 65% |
  | Logistic regression | 65% |
  | Number of orders | 64% |
  | Last purchase date | 48% |
  | Random | 20% |

  The first four are close to each other. I would use money spent, because
  everybody in a company understands it.

## What I would do

1. **Protect the best customers.** This group made 68% of later sales.
2. **Test a message to "Good but leaving" customers.** They ordered often, but
   not recently. Send it to a random half and compare the halves.
3. **Know the limit of the test.** The group has 282 people. To see an effect of
   15 points, each half needs 153 people, and there are only 141. A small effect
   would stay hidden, so a "no difference" result would not prove much.
4. **Do not trust the ranking alone.** Many people on the list would buy anyway.
   Only a random test shows what the message changes.

For money: if a contact costs £5 and the margin is 30%, the message pays for
itself when 2.2 more people in 100 buy. **The £5 and the 30% are my assumptions,
not data.** Change them in `retail/run.py`.

## The SQL

| File | Shows |
|---|---|
| [`00_model.sql`](sql/00_model.sql) | cleaning rules, clean tables, indexes |
| [`01_monthly.sql`](sql/01_monthly.sql) | sales, cancellations, change per month (`LAG`) |
| [`02_retention.sql`](sql/02_retention.sql) | cohort retention (`FIRST_VALUE`) |
| [`03_customers.sql`](sql/03_customers.sql) | RFM scores and groups (`NTILE`), with a cutoff date |
| [`04_future.sql`](sql/04_future.sql) | what happened after the cutoff |
| [`05_concentration.sql`](sql/05_concentration.sql) | share of sales by customer group |
| [`06_countries.sql`](sql/06_countries.sql) | countries |
| [`07_bought_together.sql`](sql/07_bought_together.sql) | product pairs and lift (self join) |

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest                      # tests, no download needed
python -m retail.run        # downloads 45 MB once, then takes about 10 seconds
python -m retail.dashboard  # writes dashboard.html
```

## Data

*Online Retail*, D. Chen, UCI Machine Learning Repository,
[doi.org/10.24432/C5BW33](https://doi.org/10.24432/C5BW33), CC BY 4.0. The code
downloads a public copy and checks its SHA-256. The file is not stored here.

Cleaning: exact copies are counted once; postage, fees and other lines that are
not products are removed; cancellations are subtracted. The rules are explained
in `00_model.sql`, and the tests check them on small examples.

## Limits

- About one year of data, so I cannot compare one Christmas with another.
- A quarter of the lines have no customer number. They are in the sales totals
  but not in the customer results.
- The backtest uses one cutoff date, before the busy season.
- December 2011 has only 9 days.

## License

Code: MIT. This is a personal project, not a university submission.
