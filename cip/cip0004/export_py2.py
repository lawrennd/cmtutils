# -*- coding: utf-8 -*-
# Python 2.7 / pandas 0.19: export an old DataFrame pickle as plain Python types (protocol 2),
# decoding byte strings to unicode, so a modern Python can rebuild it without old pandas.
from __future__ import print_function
import os, sys, pickle, numpy as np, pandas as pd
D=os.path.expanduser("~/lawrennd@gmail.com/NIPS/NIPS 2014/NIPS Review Histories")
OUT="/tmp/oldpickles"
stats={"utf8":0,"latin1":0}
def text(v):
    if isinstance(v,str):  # py2 byte string
        try: s=v.decode("utf-8"); stats["utf8"]+=1; return s
        except UnicodeDecodeError: stats["latin1"]+=1; return v.decode("latin-1")
    return v
def plain(v):
    if isinstance(v,(np.integer,)): return int(v)
    if isinstance(v,(np.floating,)): return float(v)
    if isinstance(v,(np.bool_,)): return bool(v)
    return text(v)
for n in ["final_reviews","all_reviews"]:
    with open(os.path.join(D,n+".pickle"),"rb") as f: df=pickle.load(f)
    cols={}
    for i,c in enumerate(df.columns):
        s=df.iloc[:,i]
        if str(s.dtype).startswith("datetime64"):
            cols[text(c)]=("datetime64[ns]", [None if pd.isnull(x) else int(pd.Timestamp(x).value) for x in s])
        else:
            cols[text(c)]=(str(s.dtype), [plain(x) for x in s.values.tolist()])
    payload={"columns":[text(c) for c in df.columns],"index":[plain(x) for x in df.index.tolist()],
             "index_name":text(df.index.name),"data":cols}
    with open(os.path.join(OUT,n+".export.pkl"),"wb") as f: pickle.dump(payload,f,protocol=2)
    print(n,df.shape,"-> exported",dict(stats)); stats.update(utf8=0,latin1=0)
