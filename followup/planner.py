"""One telescope, 30 nights. Fixed UTC scenario and deterministic catalog filters."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
import astropy.units as u
from astropy.coordinates import EarthLocation, SkyCoord, AltAz, get_sun
from astropy.time import Time
from astropy.utils import iers
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix
iers.conf.auto_download=False
iers.conf.auto_max_age=None
HERE=Path(__file__).resolve().parent
SITE=EarthLocation.from_geodetic(-16.5*u.deg,28.3*u.deg,2300*u.m)
START=Time('2027-01-01T12:00:00',scale='utc').jd
END=START+30
FUTURE=Time('2029-01-01',scale='tdb').jd
GAP=10/1440

def sigma(epoch_error,period_error,n):
    return 1440*np.hypot(epoch_error,period_error*n)

def windows():
    path=HERE/'tess.csv'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='3a300831120d961758dd3c985c22a716f4026c1224046b3e72148cd0ec08342b'
    raw=pd.read_csv(path,dtype={'toi':str})
    d=raw.dropna().copy()
    assert d.tfopwg_disp.eq('PC').all() and d.toi.is_unique
    d['e0']=d[['pl_tranmiderr1','pl_tranmiderr2']].abs().max(axis=1)
    d['ep']=d[['pl_orbpererr1','pl_orbpererr2']].abs().max(axis=1)
    d=d.query('st_tmag<=13 and pl_trandep>=1000 and pl_orbper>0 and pl_trandurh>0 and e0>0 and ep>0').copy()
    d['future_min']=sigma(d.e0,d.ep,np.rint((FUTURE-d.pl_tranmid)/d.pl_orbper))
    data=[]
    for r in d.itertuples():
        p=r.pl_orbper
        for n in range(int(np.ceil((START-.02-r.pl_tranmid)/p)),int(np.ceil((END+.02-r.pl_tranmid)/p))):
            err=sigma(r.e0,r.ep,n)
            half=r.pl_trandurh*30+20+2*err
            if half<360:
                data.append((r.toi,r.tid,r.ra,r.dec,r.st_tmag,r.pl_trandep,r.pl_tranmid+n*p,err,r.future_min,half))
    w=pd.DataFrame(data,columns='toi tic ra dec tmag depth_ppm bjd sigma_min future_min half'.split())
    # Invert BJD_TDB = JD_TDB(observer) + barycentric light travel time.
    coords=SkyCoord(w.ra.values*u.deg,w.dec.values*u.deg)
    t=Time(w.bjd.values,format='jd',scale='tdb',location=SITE)
    obs=t
    for _ in range(2):
        obs=t-obs.light_travel_time(coords,kind='barycentric')
    w['mid']=obs.utc.jd
    w['start']=w.mid-w.half/1440
    w['end']=w.mid+w.half/1440
    w=w[(w.start>=START)&(w.end<=END)].copy()
    for endpoint in ['start','end']:
        frame=AltAz(obstime=Time(w[endpoint].values,format='jd',scale='utc'),location=SITE)
        w['sun_'+endpoint]=get_sun(frame.obstime).transform_to(frame).alt.deg
        w['alt_'+endpoint]=SkyCoord(w.ra.values*u.deg,w.dec.values*u.deg).transform_to(frame).alt.deg
    w=w[(w.sun_start<=-18)&(w.sun_end<=-18)&(w.alt_start>=30)&(w.alt_end>=30)].copy()
    # Check the whole padded exposure, including both endpoints, every <=10 min.
    grid=np.linspace(w.start.values,w.end.values,73)
    frame=AltAz(obstime=Time(grid,format='jd',scale='utc'),location=SITE)
    w['min_alt']=SkyCoord(w.ra.values*u.deg,w.dec.values*u.deg).transform_to(frame).alt.deg.min(axis=0)
    w['max_sun']=get_sun(frame.obstime).transform_to(frame).alt.deg.max(axis=0)
    w=w[(w.min_alt>=30)&(w.max_sun<=-18)].sort_values(['start','toi']).reset_index(drop=True)
    w['urgent']=w.future_min>=30
    return w,dict(archive=len(raw),screened=len(d),windows=len(w),unique=w.toi.nunique(),urgent=w[w.urgent].toi.nunique())

def solve(w,cap=None):
    # Each start defines an interval clique. Include ten minutes for changeover.
    n=len(w)
    groups=list(w.groupby('toi').indices.values())
    A=lil_matrix((len(groups)+n,n))
    for j,g in enumerate(groups):
        A[j,g]=1
    for j,s in enumerate(w.start):
        A[j+len(groups),np.flatnonzero((w.start<=s)&(w.end+GAP>s))]=1
    # Lexicographic objective. Fractional penalty below one across all rows.
    weight=(n+1)*w.urgent.astype(int)+1-(w.end-w.start)/(n+1)
    constraints=[LinearConstraint(A.tocsr(),0,1)]
    if cap is not None:
        weight=(n+1)*w.urgent.astype(int)+1
        constraints.append(LinearConstraint([24*(w.end-w.start).values],0,cap))
    fit=milp(-weight.to_numpy(),integrality=np.ones(n),bounds=Bounds(0,1),
             constraints=constraints,options={'mip_rel_gap':0 if cap is None else 0.00005})
    if not fit.success:
        raise RuntimeError(fit.message)
    if cap is not None:
        assert fit.fun-fit.mip_dual_bound < .99
    return fit.x>.5

def greedy(w,keys,asc,cap=np.inf):
    keep=np.zeros(len(w),bool)
    used=set()
    for r in w.sort_values(keys,ascending=asc).itertuples():
        if (r.end-r.start)*24<=cap and r.toi not in used and not (keep & (w.start<r.end+GAP) & (w.end+GAP>r.start)).any():
            keep[r.Index]=True
            used.add(r.toi)
            cap-=(r.end-r.start)*24
    return keep

def main():
    w,stats=windows()
    w['earliest']=greedy(w,['end','toi'],[True,True])
    w['risk_first']=greedy(w,['future_min','end'],[False,True])
    w['priority_earliest']=greedy(w,['urgent','end'],[False,True])
    w['optimized']=solve(w)
    for k in ['earliest','risk_first','priority_earliest','optimized']:
        a=w[w[k]]
        stats[k]=dict(targets=len(a),urgent=int(a.urgent.sum()),hours=round(float((a.end-a.start).sum()*24),2))
    for k in ['start','mid','end']:
        w[k+'_utc']=Time(w[k].values,format='jd',scale='utc',precision=0).isot
    print(stats)
    w.to_csv(HERE/'opportunities.csv',index=False)
    w[w.optimized].to_csv(HERE/'schedule.csv',index=False)
    (HERE/'benchmark.json').write_text(json.dumps(stats,indent=2))
if __name__=='__main__':
    main()
