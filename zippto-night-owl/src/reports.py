"""Build reports/report.pdf and reports/cfo_memo.pdf from notebook outputs. Run from repo root."""
import pandas as pd, json
from reportlab.lib.pagesizes import A4
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
base='/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('D',base+'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('DB',base+'DejaVuSans-Bold.ttf'))
pdfmetrics.registerFontFamily('D',normal='D',bold='DB',italic='D',boldItalic='DB')
S=getSampleStyleSheet()
for s in S.byName.values():
    s.fontName='DB' if s.name.startswith(('Heading','Title')) else 'D'
body=S['BodyText']; body.fontSize=9; body.leading=12.5
P=lambda t,s=body: Paragraph(t,s); H=lambda t: Paragraph(t,S['Heading2'])
def table(rows,widths):
    t=Table([[P(str(c)) for c in r] for r in rows],colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8e8f4')),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
def img(name,w=470):
    i=Image(f'figures/{name}.png'); i.drawHeight*=w/i.drawWidth; i.drawWidth=w; return i

memo=[P('CFO memo: Zippto Night Owl',S['Title']),
P('<b>Decision: do not run nights in their current form. End the free-delivery waiver now. Keep a paid-delivery night pilot in Bengaluru and Mumbai for 4 more weeks, and pause night service in Gurugram and Hyderabad.</b>'),
H('Evidence'),
P('1. <b>Nights lose money.</b> Night contribution is −₹21.52 per order against +₹97.17 by day, about −₹6.3 lakh over 8 weeks. Before the ₹2,300 store-night cost a night order earns ₹48.71, but stores average 32.7 orders a night and need 47.2.'),
P('2. <b>The waiver does not pay back.</b> It lifted night orders per user 14.9% on average (95% interval on the difference 0.067 to 0.127), but the weekly lift fell from 37% to 0% by week 8. Total margin per user was ₹14.16 lower (interval ₹8 to ₹20 lower). No clear effect on conversion or AOV.'),
P('3. <b>The loss is concentrated, and the habit claim is not supported.</b> Modelled with a fee for everyone, night margin per order is +₹7.90 in Bengaluru, −₹0.74 in Mumbai, −₹43.85 in Hyderabad and −₹47.92 in Gurugram. Night users often reorder at night (85.7%), but the waiver did not raise day orders (+0.03 per user, interval −0.03 to 0.09).'),
H('Expected effect'),
P('A modelled Bengaluru plus Mumbai service with a fee earns about +₹0.7 lakh over 8 weeks, against about −₹6.3 lakh today. This is a scenario, not a measured result.'),
H('Risks'),
P('• The scenario assumes control-group demand applies to everyone and ignores any demand or day-order effect of closing two cities.<br/>• Only 8 weeks of data, including the launch period; seasonality is unknown.<br/>• Both groups share stores and riders, so congestion could affect the experiment.<br/>• Mumbai is at break-even, so a small drop in demand turns it negative.'),
H('Test and stop rule'),
P('Proposal: in the 4-week pilot, continue a city only if it averages at least 47 orders per store-night, or raises fee or basket enough to make contribution positive. Otherwise close its night service.')]
SimpleDocTemplate('reports/cfo_memo.pdf',pagesize=A4,topMargin=40,bottomMargin=40).build(memo)

audit=pd.read_csv('data/audit.csv'); ans=pd.read_csv('data/answers.csv'); ex=pd.read_csv('data/experiment.csv',index_col=0)
fc=json.load(open('data/bonus_forecast.json'))
r=[P('Zippto Night Owl: analysis report',S['Title']),H('1. Data quality'),
 table([list(audit.columns)]+audit.values.tolist(),[140,65,65,65,150]),
 P('Duplicates were counted before removing test rows (3,702; 3,685 if tests are removed first). Exact-row matching finds only 1,133.'),
 H('2. Unit economics'),P('Night orders are not margin-positive: −₹21.52 per order. Deducting refunded GMV fully gives −₹34.44. Every one of the 896 store-nights had orders.'),img('waterfall'),img('heatmap'),
 H('3. The 12 questions')]
for _,a in ans.iterrows():
    r+=[P(f'<b>Q{a.q}. {a.question}</b><br/>Answer: {a.answer}'),Preformatted(a['query'],S['Code'].clone('c',fontSize=6,leading=7.5),maxLineLength=110),img(f'q{a.q}',330)]
r+=[H('4. Experiment'),P('Sample ratio p = 0.34; city p = 0.49; pre-launch orders p = 0.83 and GMV p = 0.53. Signup date differs (p = 0.009): free-delivery users signed up about 3 days later on average, small against a 13-month range but worth noting.'),
 table([['Metric','Free','Control','Difference','95% interval','p']]+[[i,f'{x.free:.3f}',f'{x.control:.3f}',f'{x["diff"]:.3f}',f'{x.ci_low:.3f} to {x.ci_high:.3f}',f'{x.p:.4f}'] for i,x in ex.iterrows()],[150,55,55,60,110,50]),
 P('p-values are bootstrap based; the smallest reportable value is 0.0005. Several metrics are tested without multiplicity correction. Margin per order compares self-selected orderers. Margin figures include store cost shared across both groups; before store cost, night margin per user is still lower with free delivery (about ₹27.9 against ₹40.3).'),
 img('novelty'),P('The lift shrinks by about 4.3 points a week (p = 0.002). The 8-week average therefore overstates the lasting effect.'),
 H('5. Bonus'),P('Day orders: the randomised comparison shows no clear effect of the waiver. A matched comparison of night adopters with non-adopters gives −0.03 extra day orders (interval −0.09 to 0.03); it is correlational.'),
 P(f"Forecast: the best of three models on a 2-week holdout was “{fc['best']}” (WAPE {fc['score'][fc['best']]:.1f}%). It repeats last week’s pattern, so it carries no trend."),img('forecast'),
 H('6. AI judgment'),
 P('<b>Where AI helped:</b> an AI assistant wrote the cleaning, analysis and report code and drafted the text.'),
 P('<b>How it was checked:</b> assertions in notebook 01 (unique IDs, matched refunds, store-cost total, city consistency), agreeing duplicate copies, and rerunning all notebooks from raw files.'),
 P('<b>Where AI was wrong:</b> its first summary reported the 14.85% lift as the effect of free delivery before checking weekly results; the lift was about zero by week 8. Its first control-group night margin (−₹8.25) also reused the store cost per order from the mixed population; recomputed for an all-control population it is −₹13.48.'),
 H('7. Dashboard'),P('Tableau Public dashboard, built by the author: <link href="https://public.tableau.com/app/profile/lohitha.m2387/viz/ZIPPTONIGHTOWL/ZipptoNightOwlDashboard">https://public.tableau.com/app/profile/lohitha.m2387/viz/ZIPPTONIGHTOWL/ZipptoNightOwlDashboard</link>')]
SimpleDocTemplate('reports/report.pdf',pagesize=A4,topMargin=36,bottomMargin=36).build(r)
