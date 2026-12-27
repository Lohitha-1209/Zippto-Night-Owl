# %% [markdown]
# # 04 Experiment readout (M4): free night delivery vs control
# Unit of randomisation is the customer, so all intervals resample or compare customers.
# %%
import pandas as pd, numpy as np, matplotlib.pyplot as plt, json
from scipy import stats
d = pd.read_csv('../data/orders_clean.csv'); e = pd.read_csv('../data/experiment_assignment.csv').set_index('customer_id')
c = pd.read_csv('../data/customers.csv').set_index('customer_id')
pre = d[d.since_launch == 0].groupby('customer_id'); post = d[d.since_launch == 1]
night = post[post.is_night == 1].groupby('customer_id'); day = post[post.is_night == 0].groupby('customer_id')
u = e[['experiment_group']].join(c)
u['pre_orders'] = pre.size(); u['pre_gmv'] = pre.gmv.sum()
u['night_orders'] = night.size(); u['night_gmv'] = night.gmv.sum(); u['night_margin'] = night.contribution_margin.sum()
u['day_orders'] = day.size(); u['total_margin'] = post.groupby('customer_id').contribution_margin.sum()
num = ['pre_orders','pre_gmv','night_orders','night_gmv','night_margin','day_orders','total_margin']
u[num] = u[num].fillna(0); u['converted'] = (u.night_orders > 0).astype(int)
T = u.experiment_group.eq('free_delivery')
# %% [markdown]
# ## Randomisation checks
# %%
counts = u.experiment_group.value_counts(); print(counts, '\nSample ratio p =', stats.chisquare(counts).pvalue)
for col in ['pre_orders','pre_gmv']:
    a, b = u[T][col], u[~T][col]; print(col, round(a.mean(),3), round(b.mean(),3), 'p =', round(stats.ttest_ind(a,b,equal_var=False).pvalue,3))
tab = pd.crosstab(u.city, u.experiment_group); print(tab, '\ncity p =', stats.chi2_contingency(tab).pvalue)
sd = pd.to_datetime(u.signup_date); age = (sd - sd.min()).dt.days
print('signup date p =', stats.ttest_ind(age[T], age[~T], equal_var=False).pvalue)
# %% [markdown]
# ## Effects with 95% confidence intervals (bootstrap by customer)
# %%
rng = np.random.default_rng(42); B = 4000
def boot(num, den):
    out = []
    for mask in (T, ~T):
        x = u.loc[mask, num].to_numpy(float); y = np.ones_like(x) if den is None else u.loc[mask, den].to_numpy(float)
        ix = rng.integers(0, len(x), (B, len(x)))
        sx = np.array([x[i].sum() for i in ix]); sy = np.array([y[i].sum() for i in ix])
        out.append((x.sum()/y.sum(), sx/sy))
    (t, tb), (k, kb) = out; diff = tb - kb
    lo, hi = np.percentile(diff, [2.5,97.5]); pv = min(1, 2*min((diff <= 0).mean(), (diff >= 0).mean()))
    return dict(free=t, control=k, diff=t-k, ci_low=lo, ci_high=hi, p=max(pv, 2/B), lift_pct=100*(t/k-1))
metrics = {'Conversion (share with a night order)':('converted',None), 'Night orders per user':('night_orders',None),
 'Night AOV (₹)':('night_gmv','night_orders'), 'Night margin per order (₹)':('night_margin','night_orders'),
 'Night margin per user (₹)':('night_margin',None), 'Day orders per user':('day_orders',None), 'Total margin per user (₹)':('total_margin',None)}
res = pd.DataFrame({k: boot(*v) for k, v in metrics.items()}).T
display(res.round(4)); res.to_csv('../data/experiment.csv')
# %% [markdown]
# Margin per order compares only people who ordered, so treat it as descriptive. Per-user metrics are the randomised comparison.
# ## Novelty effect: weekly lift
# %%
g = post[post.is_night == 1].groupby(['customer_id','week_no']).size().unstack(fill_value=0).reindex(u.index, fill_value=0)
weekly = []
for w in g.columns:
    a, b = g.loc[T, w], g.loc[~T, w]; ma, mb = a.mean(), b.mean()
    se = (ma/mb)*np.sqrt(a.var()/len(a)/ma**2 + b.var()/len(b)/mb**2)
    weekly.append(dict(week=int(w)-8, lift=100*(ma/mb-1), low=100*(ma/mb-1-1.96*se), high=100*(ma/mb-1+1.96*se)))
weekly = pd.DataFrame(weekly); display(weekly.round(2)); weekly.to_csv('../data/weekly_lift.csv', index=False)
fit = stats.linregress(weekly.week, weekly.lift); print('slope (points per week)', round(fit.slope,2), 'p =', round(fit.pvalue,3))
plt.figure(figsize=(8,3.5)); plt.errorbar(weekly.week, weekly.lift, [weekly.lift-weekly.low, weekly.high-weekly.lift], marker='o', capsize=4)
plt.axhline(0, color='black', lw=.8); plt.xlabel('Week since launch'); plt.ylabel('Lift %'); plt.title('Night orders per user: weekly lift')
plt.savefig('../figures/novelty.png', dpi=150, bbox_inches='tight'); plt.show()
