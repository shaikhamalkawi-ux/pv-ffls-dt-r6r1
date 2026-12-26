from erir import solve,signed_residuals,classify
rows=[(0.90,0.94,0.92,0.93),(0.91,0.95,0.93,0.94),(0.90,0.92,0.95,0.96),(0.91,0.93,0.50,0.52)]
pairs=[signed_residuals(*x) for x in rows]
for mode in [0,1]:
    a,w,k=solve([p[mode] for p in pairs],1)
    print(['possible','guaranteed'][mode], 'shift',a,'dilation',w,'retained',k)
    print([classify(*p,a,w) for p in pairs])
