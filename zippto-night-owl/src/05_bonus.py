# %% [markdown]
# # 05 Bonus
# A: do night users order more by day? B: 4-week night demand forecast. C: break-even scenarios.
# %%
import pandas as pd, numpy as np, matplotlib.pyplot as plt, json
d = pd.read_csv('../data/orders_clean.csv', parse_dates=['order_date'])
# %% [markdown]
# ## A. Day ordering of night adopters (correlational)
# Adopters are compared with non-adopters who had the same pre-launch day-order count and city (difference in differences).
# The randomised answer is "Day orders per user" in notebook 04.
# %%
u = pd.read_csv('../data/customers.csv').set_index('customer_id')[['city']]
dd = d[d.is_night == 0]
u['pre'] = dd[dd.since_launch == 0].groupby('customer_id').size(); u['post'] = dd[dd.since_launch == 1].groupby('customer_id').size()
u = u.fillna({'pre':0,'post':0}); u['adopter'] = u.index.isin(d[(d.is_night == 1) & (d.since_launch == 1)].customer_id)
u['change'] = u.post - u.pre
m = u.groupby(['city','pre','adopter']).change.agg(['mean','size']).unstack().dropna()
w = m[('size',True)]; diff = m[('mean',True)] - m[('mean',False)]
est = np.average(diff, weights=w)
rng = np.random.default_rng(1); ix = rng.integers(0, len(m), (2000, len(m)))
bs = [np.average(diff.values[i], weights=w.values[i]) for i in ix]
lo, hi = np.percentile(bs, [2.5,97.5])
print(f'Extra day orders per adopter over 8 weeks: {est:.3f} (approx. 95% interval {lo:.3f} to {hi:.3f})')
print('Caveat: people self-select into night ordering, and matching on the pre-period invites regression to the mean.')
json.dump(dict(est=est, lo=lo, hi=hi), open('../data/bonus_day.json','w'))
# %% [markdown]
# ## B. 4-week night demand forecast
# Models are judged on the last 2 weeks, which are held out.
# %%
daily = d[(d.is_night == 1) & (d.since_launch == 1)].groupby(['order_date','city']).size().unstack()
def design(idx, start):
    t = (idx - start).days.to_numpy()
    return np.column_stack([t] + [(idx.dayofweek == k).astype(float) for k in range(7)])
def regress(train, idx):
    X = design(train.index, daily.index[0]); b = np.linalg.lstsq(X, train.to_numpy(float), rcond=None)[0]
    return design(idx, daily.index[0]) @ b
def naive(train, idx):
    return np.resize(train.iloc[-7:].to_numpy(float), len(idx))
def weekday_mean(train, idx):
    mean = train.iloc[-28:].groupby(train.index[-28:].dayofweek).mean(); return mean.reindex(idx.dayofweek).to_numpy()
models = {'same weekday last week':naive, 'weekday mean, last 4 weeks':weekday_mean, 'weekday + trend':regress}
train, test = daily.iloc[:-14], daily.iloc[-14:]
score = {k: sum(np.abs(f(train[c], test.index)-test[c]).sum() for c in daily)/test.values.sum()*100 for k, f in models.items()}
print('WAPE %:', {k: round(v,2) for k, v in score.items()}); best = min(score, key=score.get); print('chosen:', best)
future = pd.date_range(daily.index[-1] + pd.Timedelta('1D'), periods=28)
fc = pd.DataFrame({c: models[best](daily[c], future) for c in daily}, index=future)
err = (test.sum(axis=1) - sum(models[best](train[c], test.index) for c in daily)).abs().quantile(.9)
total = fc.sum(axis=1)
plt.figure(figsize=(9,3.5)); plt.plot(daily.sum(axis=1), label='actual'); plt.plot(total, label='forecast')
plt.fill_between(future, total-err, total+err, alpha=.25, label='rough 90% band'); plt.legend(); plt.title('Night orders per day'); plt.xticks(rotation=30)
plt.savefig('../figures/forecast.png', dpi=150, bbox_inches='tight'); plt.show()
fc.round(0).to_csv('../data/forecast.csv', index_label='date')
json.dump(dict(score=score, best=best, err=float(err)), open('../data/bonus_forecast.json','w'))
# %% [markdown]
# ## C. Break-even scenarios by store
# %%
n = d[(d.is_night == 1) & (d.since_launch == 1)]
s = n.groupby('store_id').agg(city=('city','first'), orders=('order_id','size'), nights=('order_date','nunique'), margin=('contribution_margin','sum'), store_cost=('store_cost','sum'))
s['orders_per_night'] = s.orders/s.nights; s['margin_before_store'] = (s.margin+s.store_cost)/s.orders
s['break_even_orders'] = 2300/s.margin_before_store; s['profit_per_night'] = s.margin/s.nights
display(s.sort_values('profit_per_night').round(1)); s.to_csv('../data/store_breakeven.csv')
