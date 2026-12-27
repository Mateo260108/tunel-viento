"""Los tests corren en el procesador: Qwen4 ocupa la gráfica mientras se comprueban sus encargos. TUNEL_GPU=1 los deja usarla."""
import os, pathlib, sys

if os.environ.get("TUNEL_GPU") != "1":
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ), str(RAIZ / "herramientas"), str(RAIZ / "prototipo")]
