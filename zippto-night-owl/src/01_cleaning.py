# %% [markdown]
# # 01 Data cleaning (M1)
# Raw files are in `data/`. Output: `data/orders_clean.csv`, used by every later notebook.
# Run with **Restart and Run All**.
# %%
import pandas as pd, numpy as np, json
o = pd.read_csv('../data/orders.csv')
print(o.shape); display(o.head()); display(o.isna().sum()); display(o.status.value_counts())
log = []
def record(step, before, affected, after, fix):
    log.append(dict(issue=step, rows_before=before, rows_affected=int(affected), rows_after=after, fix=fix))
# %% [markdown]
# ## Step 1: UTC and IST mixed
# `legacy_pos` rows are stamped in UTC (they end in Z); `app` rows are IST. A 00:00–04:00 window would be 5h30m wrong without converting.
# %%
utc = o.source_system.eq('legacy_pos')
assert (o.created_at.str.endswith('Z') == utc).all()
o['ts'] = pd.to_datetime(o.created_at.str.rstrip('Z'), format='mixed')
o.loc[utc, 'ts'] += pd.Timedelta('5h30min')
record('UTC timestamps', len(o), utc.sum(), len(o), 'add 5h30m to legacy_pos')
# %% [markdown]
# ## Step 2: city spellings
# %%
print(o.city.value_counts())
cmap = {'mumbai':'Mumbai','bombay':'Mumbai','bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
        'gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}
new = o.city.str.strip().str.lower().map(cmap)
assert new.notna().all()
record('City spellings', len(o), (new != o.city).sum(), len(o), 'map to 4 names'); o['city'] = new
# %% [markdown]
# ## Step 3: duplicate rows
# One row is kept per `order_id`. Copies can differ in time format or city spelling, so this runs after steps 1 and 2.
# %%
print('exact raw duplicates only:', pd.read_csv('../data/orders.csv').duplicated().sum())
dupmask = o.order_id.duplicated(keep=False)
cols = ['customer_id','store_id','status','gmv','discount','delivery_fee','ts','city','is_test']
diff = (o[dupmask].groupby('order_id')[cols].nunique() > 1).sum()
print('columns that disagree between copies:'); print(diff[diff > 0])
n = len(o); o = o.drop_duplicates('order_id'); record('Duplicate order rows', n, n-len(o), len(o), 'keep first per order_id')
# %% [markdown]
# ## Step 4: test orders
# %%
print(o[o.is_test].head()); n = len(o); o = o[~o.is_test]; record('Test orders', n, n-len(o), len(o), 'drop is_test = True')
# %% [markdown]
# ## Step 5: refunds stored as negative rows
# `<order_id>-R` rows are attached to the original order, so they take its time and city.
# %%
ref = o[o.status.eq('REFUNDED')].copy(); ref['base'] = ref.order_id.str.replace(r'-R$', '', regex=True)
n = len(o); d = o[o.status.eq('DELIVERED')].copy()
assert ref.base.isin(d.order_id).all() and (ref.gmv < 0).all()
d['refund'] = d.order_id.map(-ref.groupby('base').gmv.sum()).fillna(0)
record('Refund rows folded into orders', n, len(ref), n-len(ref), 'refund column on original order')
m = n-len(ref); record('Cancelled orders', m, m-len(d), len(d), 'exclude')
# %% [markdown]
# ## Step 6: costs, flags and checks
# Night store cost is spread over the orders of each store-night. Contribution margin follows the cost sheet and does not deduct refunds (a sensitivity is in notebook 02).
# %%
LAUNCH = pd.Timestamp('2026-09-28')
cs = json.load(open('../data/cost_sheet.json'))
rider = pd.read_csv('../data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
stores = pd.read_csv('../data/stores.csv'); exp = pd.read_csv('../data/experiment_assignment.csv')
d['hour'] = d.ts.dt.hour; d['order_date'] = d.ts.dt.normalize()
d['week_no'] = (d.order_date - pd.Timestamp('2026-08-03')).dt.days // 7 + 1
d['is_night'] = (d.hour < 4).astype(int); d['since_launch'] = (d.ts >= LAUNCH).astype(int)
assert d.delivered_minutes.notna().all()
d['on_time'] = (d.delivered_minutes <= d.promised_minutes).astype(int)
d['rider_cost'] = d.hour.map(rider); d['packaging_cost'] = cs['packaging_cost_per_order']
night = (d.is_night == 1) & (d.since_launch == 1)
night_stores = stores[stores.night_enabled].store_id
assert d[night].store_id.isin(night_stores).all()
nights = (d.order_date.max() - LAUNCH).days + 1
used = d[night].groupby(['store_id','order_date']).ngroups
print('nights', nights, '| store-nights', len(night_stores)*nights, '| with orders', used)
assert used == len(night_stores)*nights   # if this fails, idle store-nights must be added separately
d['store_cost'] = 0.0
d.loc[night, 'store_cost'] = cs['night_store_cost_per_store_per_night_inr'] / d[night].groupby(['store_id','order_date']).order_id.transform('size')
d['contribution_margin'] = cs['gross_margin_on_goods']*(d.gmv-d.discount) + d.delivery_fee - d.rider_cost - d.packaging_cost - d.store_cost
d = d.merge(exp[['customer_id','experiment_group']], on='customer_id', how='left', validate='many_to_one')
assert d.order_id.is_unique and d.experiment_group.notna().all()
assert d.store_id.isin(stores.store_id).all()
assert (d.store_id.map(stores.set_index('store_id').city.map(lambda c: cmap[c.strip().lower()])) == d.city).all()
assert abs(d.store_cost.sum() - len(night_stores)*nights*2300) < 1
# %%
audit = pd.DataFrame(log); display(audit); audit.to_csv('../data/audit.csv', index=False)
print('clean delivered orders:', len(d))
d.to_csv('../data/orders_clean.csv', index=False)
