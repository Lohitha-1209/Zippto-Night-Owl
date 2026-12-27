# %% [markdown]
# # 02 Unit economics (M2)
# Margin = 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost.
# %%
import pandas as pd, numpy as np, matplotlib.pyplot as plt
d = pd.read_csv('../data/orders_clean.csv'); p = d[d.since_launch == 1].copy()
p['gross_margin'] = .22*(p.gmv-p.discount)
p['period'] = np.where(p.is_night == 1, 'Night', 'Day')
steps = p.groupby('period')[['gmv','discount','gross_margin','delivery_fee','rider_cost','packaging_cost','store_cost','contribution_margin']].mean()
display(steps.T.round(2))
# %% [markdown]
# ## Waterfall for one night order
# %%
r = steps.loc['Night']
parts = [('Gross margin',r.gross_margin),('Delivery fee',r.delivery_fee),('Rider',-r.rider_cost),('Packaging',-r.packaging_cost),('Night store',-r.store_cost)]
base = 0; plt.figure(figsize=(9,4))
for name, v in parts:
    plt.bar(name, abs(v), bottom=min(base, base+v), color='seagreen' if v > 0 else 'indianred'); base += v
plt.bar('Contribution', base, color='slateblue'); plt.axhline(0, color='black', lw=.8)
plt.title(f'Night order: ₹{base:.2f} per order'); plt.ylabel('₹'); plt.savefig('../figures/waterfall.png', dpi=150, bbox_inches='tight'); plt.show()
# %% [markdown]
# ## By hour band and city
# %%
p['hour_band'] = pd.cut(p.hour, [-1,3,7,11,15,19,23], labels=['00-04','04-08','08-12','12-16','16-20','20-24'])
t = p.pivot_table(index='city', columns='hour_band', values='contribution_margin', aggfunc='mean', observed=True)
display(t.round(2)); t.round(2).to_csv('../data/margin_city_band.csv')
plt.figure(figsize=(9,3.5)); plt.imshow(t, cmap='RdYlGn', vmin=-120, vmax=120, aspect='auto')
plt.xticks(range(t.shape[1]), t.columns); plt.yticks(range(len(t)), t.index)
for i in range(t.shape[0]):
    for j in range(t.shape[1]): plt.text(j, i, f'{t.iat[i,j]:.0f}', ha='center', va='center')
plt.title('Margin per order (₹) by city and hour band'); plt.savefig('../figures/heatmap.png', dpi=150, bbox_inches='tight'); plt.show()
# %% [markdown]
# ## Break-even and refund sensitivity
# %%
n = p[p.is_night == 1]; store_nights = n.groupby(['store_id','order_date']).ngroups
before = (n.contribution_margin + n.store_cost).mean()
print('margin before store cost', round(before,2), '| orders per store-night', round(len(n)/store_nights,1), '| break-even', round(2300/before,1))
for label, share in [('refunds ignored',0), ('lose 22% margin on refund',.22), ('lose full refunded GMV',1)]:
    print(label, (p.contribution_margin - share*p.refund).groupby(p.period).mean().round(2).to_dict())
