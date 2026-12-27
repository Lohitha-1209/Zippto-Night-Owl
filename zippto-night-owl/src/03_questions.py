# %% [markdown]
# # 03 The 12 questions (M3)
# Each answer comes from the SQL shown, run with DuckDB on the cleaned data, followed by a chart.
# %%
import duckdb, pandas as pd, matplotlib.pyplot as plt
con = duckdb.connect()
con.execute("create table o as select * from read_csv_auto('../data/orders_clean.csv', sample_size=-1)")
con.execute("create table raw as select * from read_csv_auto('../data/orders.csv', all_varchar=true)")
con.execute("create table e as select * from read_csv_auto('../data/experiment_assignment.csv')")
N = "case when is_night=1 then 'Night' else 'Day' end as period"
S = "from o where since_launch=1"
Q = [
('Delivered orders after cleaning', "select count(*) as orders from o",
 "select week_no as x, count(*) as y from o group by 1 order by 1"),
('Net GMV by city since launch (₹)', f"select city, round(sum(gmv-refund),2) as net_gmv {S} group by 1 order by 2 desc", None),
('Night share of orders (%)', f"select round(100*avg(is_night),2) as pct {S}", f"select {N}, count(*) {S} group by 1"),
('AOV night and day (₹)', f"select {N}, round(avg(gmv),2) as aov {S} group by 1 order by 1", None),
('On-time % night and day', f"select {N}, round(100*avg(on_time),2) as pct {S} group by 1 order by 1", None),
('Contribution margin per order (₹)', f"select {N}, round(avg(contribution_margin),2) as margin {S} group by 1 order by 1", None),
('Most negative night margin city (₹ per order)', f"select city, round(avg(contribution_margin),2) as margin {S} and is_night=1 group by 1 order by 2", None),
('Night repeat rate (%)', f"select round(100*avg((n>=2)::int),2) as pct from (select customer_id, count(*) n {S} and is_night=1 group by 1)",
 f"select case when n>=5 then '5+' else n::varchar end, count(*) from (select customer_id, count(*) n {S} and is_night=1 group by 1) group by 1 order by 1"),
('Refund rate night and day (%)', f"select {N}, round(100*sum(refund)/sum(gmv),2) as pct {S} group by 1 order by 1", None),
('Duplicate order rows removed', "select count(*)-count(distinct order_id) as duplicates from raw",
 "select 'exact row copies', (select count(*) from raw)-(select count(*) from (select distinct * from raw)) union all select 'by order_id', count(*)-count(distinct order_id) from raw"),
('Raw rows stamped in UTC', "select count(*) as utc_rows from raw where created_at like '%Z'",
 "select source_system, count(*) from raw group by 1"),
('Night orders per assigned user and lift', """with n as (select customer_id, count(*) k from o where since_launch=1 and is_night=1 group by 1),
g as (select experiment_group, avg(coalesce(k,0)) as per_user from e left join n using(customer_id) group by 1)
select experiment_group, round(per_user,4) as per_user, round(100*(per_user/(select per_user from g where experiment_group='control')-1),2) as lift_pct from g order by 1""", None),
]
# %%
def answer_text(df):
    return '; '.join(', '.join(f'{v:,}' if isinstance(v,(int,float)) else str(v) for v in row) for row in df.astype(object).values.tolist())
rows = []
for i, (title, sql, viz) in enumerate(Q, 1):
    res = con.execute(sql).df(); print(f'\nQ{i}. {title}\n{sql}'); display(res)
    v = con.execute(viz or sql).df()
    plt.figure(figsize=(8,3))
    x, y = v.iloc[:,0].astype(str), v.iloc[:,1 if v.shape[1] > 1 else 0]
    plt.bar(x, y, color='slateblue'); plt.title(f'Q{i}. {title}'); plt.savefig(f'../figures/q{i}.png', dpi=130, bbox_inches='tight'); plt.show()
    rows.append(dict(q=i, question=title, answer=answer_text(res), query=sql))
pd.DataFrame(rows).to_csv('../data/answers.csv', index=False)
open('../sql/questions.sql','w').write('\n\n'.join(f"-- Q{r['q']}. {r['question']}\n{r['query']};" for r in rows))
