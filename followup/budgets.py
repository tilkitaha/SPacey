from planner import HERE, greedy,solve
import pandas as pd

def run():
    w=pd.read_csv(HERE/'opportunities.csv',dtype={'toi':str})
    rows=[]
    for cap in [120,160,200]:
        for name,keep in [('priority_earliest',greedy(w,['urgent','end'],[False,True],cap)),('priority_shortest',greedy(w,['urgent','half','end'],[False,True,True],cap)),('optimized',solve(w,cap))]:
            a=w[keep]
            assert a.toi.is_unique and (a.end-a.start).sum()*24<=cap+1e-6
            rows.append(dict(cap=cap,policy=name,targets=len(a),urgent=int(a.urgent.sum()),hours=round((a.end-a.start).sum()*24,2)))
            print(rows[-1],flush=True)
            if name=='optimized':
                a.to_csv(HERE/f'schedule_{cap}h.csv',index=False)
    pd.DataFrame(rows).to_csv(HERE/'budgets.csv',index=False)
if __name__=='__main__':
    run()
