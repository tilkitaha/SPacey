from pathlib import Path
import pandas as pd
import json
root=Path(__file__).resolve().parent
plans={}
for cap in [120,160,200]:
    a=pd.read_csv(root/f'schedule_{cap}h.csv',dtype={'toi':str})
    plans[cap]=a[['toi','start_utc','end_utc','mid_utc','future_min','sigma_min','min_alt','tmag','tic']].values.tolist()
b=pd.read_csv(root/'budgets.csv')
payload=json.dumps([plans,b.to_dict('records')])
(root/'SPacey_TESS.html').write_text((root/'template.html').read_text().replace('__PAYLOAD__',payload))
