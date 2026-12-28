import numpy as np, os
d=os.path.dirname(os.path.abspath(__file__))
depth=np.load(os.path.join(d,'landmarks','depth.npy'))
H,W=depth.shape; X0,X1,Z0,Z1=-0.04,0.14,1.37,1.63
def row(zlo,zhi,xlo,xhi,step=0.003):
    a=int((xlo-X0)/(X1-X0)*W); b=int((xhi-X0)/(X1-X0)*W)
    c=int((zlo-Z0)/(Z1-Z0)*H); dd=max(c+1,int((zhi-Z0)/(Z1-Z0)*H))
    sub=depth[c:dd,a:b]
    out=[]
    for i in range(0,b-a,4):
        col=sub[:,i:i+4]
        v=col[np.isfinite(col)]
        x=X0+((a+i+2)/W)*(X1-X0)
        out.append((round(float(x),3), round(float(v.min()),4) if len(v) else None))
    return out
def prof(label,zlo,zhi,xlo=-0.02,xhi=0.11):
    r=row(zlo,zhi,xlo,xhi)
    print(label)
    print('  '+' '.join(f'{x:.3f}:{y}' for x,y in r if y is not None))
print('EYE BAND z 1.495-1.515'); prof('z1.495-1.515',1.495,1.515)
print('BROW z 1.520-1.535'); prof('z1.520-1.535',1.520,1.535)
print('NOSE z 1.465-1.480'); prof('z1.465-1.480',1.465,1.480,0.0,0.09)
print('MOUTH z 1.438-1.458'); prof('z1.438-1.458',1.438,1.458,0.0,0.09)
print('CHEEK z 1.465-1.480 wide'); prof('cheek',1.465,1.480,-0.04,0.13)
# silhouette per z: leftmost/rightmost x where finite, restricting y<0
for zz in (1.39,1.40,1.41,1.42,1.43,1.44,1.45,1.46,1.47,1.48,1.49,1.50,1.51,1.52,1.53,1.54,1.56,1.58,1.60,1.62):
    c=int((zz-Z0)/(Z1-Z0)*H); sub=depth[c-1:c+2]
    cols=np.where(np.isfinite(sub).any(axis=0))[0]
    print(f'SIL z={zz:.2f}', round(float(X0+cols.min()/W*(X1-X0)),4), round(float(X0+cols.max()/W*(X1-X0)),4))
