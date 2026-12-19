# -*- coding: utf-8 -*-
from __future__ import print_function
import os, sys, pickle, pandas as pd
D=os.path.expanduser("~/lawrennd@gmail.com/NIPS/NIPS 2014/NIPS Review Histories")
for n in ["final_reviews.pickle","all_reviews.pickle"]:
    p=os.path.join(D,n)
    try:
        with open(p,"rb") as f: df=pickle.load(f)
    except Exception as e:
        print(n,"FAILED",type(e).__name__,e); continue
    print("==",n,type(df).__name__,df.shape)
    print("index:",df.index.dtype,df.index.name,list(df.index[:3]),"...",list(df.index[-2:]))
    print("columns:",list(df.columns))
    print("dtypes:",dict(df.dtypes.astype(str).value_counts()))
    for c in df.columns[:30]:
        if str(df[c].dtype).startswith("datetime"): print("  datetime col",c,df[c].min(),df[c].max())
