"""Cuanto roce de mas da la ley de pared por no contar la subida de presion, en puntos tipicos del 4412. Segundos, en el procesador."""
# roce que sale de la velocidad a 1,6 celdas (y = 1.6/240 cuerdas), con y sin subida de presion. Unidades: cuerda y viento = 1, nu = 1/8e5
import numpy as np
nu=1/8e5; K=0.41; yr=1.6/240
def u_en(tw,px,modo):
    y=np.r_[0,np.geomspace(1e-7,yr,1500)]; t=tw+(px*y if modo else 0*y); ut=np.sqrt(np.maximum(tw,1e-12))
    # viscosidad turbulenta: SA de equilibrio, kappa y ut fv1; con presion, velocidad de roce local sqrt(|t|)
    us=np.sqrt(np.abs(t)) if modo==2 else ut; X=K*y*us/nu; nt=nu*X*(X**3/(X**3+7.1**3)); g=t/(nu+nt); return (0.5*(g[1:]+g[:-1])*np.diff(y)).sum()
def busca(u,px,modo):
    a,b=1e-7,1e-2
    for _ in range(60):
        m=0.5*(a+b)
        if u_en(m,px,modo)>u: b=m
        else: a=m
    return m
print("x/c   ue    due/ds   u(ref)  Cf ley hoy | con presion, nut de la pared | con presion, nut local | esfuerzo en la referencia / pared")
for x,ue,du,th,H in ((0.3,1.44,-0.35,1.04e-3,1.40),(0.6,1.26,-0.58,2.3e-3,1.41),(0.8,1.13,-0.75,3.5e-3,1.45),(0.9,1.04,-1.05,4.6e-3,1.52),(0.95,0.966,-1.5,5.9e-3,1.60)):
    d=th*H*(H+1)/(H-1); ur=ue*min(1,(yr/d))**((H-1)/2); px=-ue*du; c=[busca(ur,px,m) for m in (0,1,2)]; print("%.2f  %.2f  %+.2f   %.3f   "%(x,ue,du,ur)+"   |   ".join("%.2f"%(2e3*q/ue**2) for q in c)+"   |  %.1f"%((c[2]+yr*px)/c[2]))
