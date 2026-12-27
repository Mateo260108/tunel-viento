"""Las ecuaciones de la capa fina con la velocidad que da NeuralFoil, sin tunel, y con ruido como el de la malla: si aqui saltan bien, lo que falle es de la malla. Uso: python prototipo/cierre_neuralfoil.py (segundos, en el procesador)"""
import os,sys; os.environ["CUDA_VISIBLE_DEVICES"]="-1"; sys.path[:0]=[".","herramientas","prototipo","tests"]
import numpy as np, warnings; warnings.simplefilter("ignore")
import warp as wp; wp.config.quiet=True
import neuralfoil as nf
from glb import leer
from corte import soldar
from diagnostico import contorno
from test_cierres import lleva
v,f=soldar(*leer("salida/perfil.glb")["curvado"]); v=v[:,[0,2,1]]*[1,-1,1]-[0,0,90]; p,_,_=contorno(v,f,-80); X=np.asarray(nf.bl_x_points); m=len(p)//2
for a in (0,4,8):
    B=nf.get_aero_from_coordinates(p,alpha=a,Re=8e5,model_size="xxxlarge",include_boundary_layer=True)
    for cara,I,nom,xt in (("arriba",np.arange(m,-1,-1),"upper","Top_Xtr"),("abajo",np.arange(m,len(p)),"lower","Bot_Xtr")):
        D=B["boundary_layer"][nom]; q=p[I]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; g=np.arange(float(np.interp(0.03,q[:,0],s)),0.99,1.5/240); xx=np.interp(g,s,q[:,0]); ue=np.abs(np.interp(xx,X,np.ravel(D["ue_over_vinf"]))); th0=float(np.interp(xx[0],X,np.ravel(D["theta"]))); h0=float(np.interp(xx[0],X,np.ravel(D["H"]))); r=[]
        for ruido in (0,0.002,0.005):
            t=[]
            for sem in range(1 if ruido==0 else 12):
                e=np.random.default_rng(sem).standard_normal(len(g)); e=np.convolve(np.r_[e,e,e],np.exp(-0.5*(np.arange(-6,7)/1.7)**2),"same")[len(g):2*len(g)]; e/=e.std(); E=lleva(g*240,0.1*ue*(1+ruido*e),3e-5,9.0,e0=(th0*240,h0,0,0)); k=np.argmax(E[:,3]>0.5); t.append(xx[k] if E[k,3]>0.5 else 1.0)
            r.append("%.2f%%: %.3f"%(100*ruido,np.mean(t)))
        print("%d grados, %s: NeuralFoil %.3f | mis ecuaciones con su velocidad y ruido de "%(a,cara,float(np.ravel(B[xt])[0])),"  ".join(r))
