import sys,pickle,time,numpy as np,highspy,scipy.sparse as sp
A,c,lo,hi,rl,ru=pickle.load(open("lp.pickle","rb")); meth,scale,tol,lim=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]); A=A.tocsc(); m,n=A.shape
r=np.ones(m);q=np.ones(n)
B=abs(A).copy()
for _ in range(scale):
    R=B.tocsr(); a=1/np.sqrt(np.maximum(R.max(axis=1).toarray().ravel(),1e-12)); B=sp.diags(a)@B; r*=a
    k=1/np.sqrt(np.maximum(B.tocsc().max(axis=0).toarray().ravel(),1e-12)); B=B@sp.diags(k); q*=k
S=(sp.diags(r)@A@sp.diags(q)).tocsc(); h=highspy.Highs()
for k,v in dict(output_flag=False,solver=meth,run_crossover="off",time_limit=lim,threads=4).items(): print(k,h.setOptionValue(k,v)) if k=="solver" else h.setOptionValue(k,v)
for k in ("ipm_optimality_tolerance","primal_feasibility_tolerance","dual_feasibility_tolerance","pdlp_optimality_tolerance"): h.setOptionValue(k,tol)
lp=highspy.HighsLp(); lp.num_col_=n;lp.num_row_=m;lp.sense_=highspy.ObjSense.kMaximize
lp.col_cost_=c*q;lp.col_lower_=lo/q;lp.col_upper_=hi/q;lp.row_lower_=rl*r;lp.row_upper_=ru*r
lp.a_matrix_.format_=highspy.MatrixFormat.kColwise;lp.a_matrix_.start_=S.indptr;lp.a_matrix_.index_=S.indices;lp.a_matrix_.value_=S.data
h.passModel(lp); t=time.time(); h.run(); x=np.array(h.getSolution().col_value)*q; ax=A@x; bad=np.maximum(rl-ax,ax-ru).clip(0); bb=np.maximum(lo-x,x-hi).clip(0)
print(sys.argv[1:],h.modelStatusToString(h.getModelStatus()),"%.4f"%(c@x),"%.0fs"%(time.time()-t),"rows off max %.2g sum %.3g, bounds off max %.2g"%(bad.max(),bad.sum(),bb.max()),flush=True)
