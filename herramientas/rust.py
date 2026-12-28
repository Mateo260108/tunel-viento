"""El Rust del proyecto, que vive en .rust/ y no está en el PATH.

python herramientas/rust.py test --release ...      igual que «cargo test --release ...»
Desde un test en Python (así prueba delegar.py los encargos en Rust): from rust import cargo; assert cargo("test", "-q", "-p", "nucleo").returncode == 0

Instalado con rustup, variante x86_64-pc-windows-gnu: no pide Visual Studio ni el SDK de Windows. Rehacerlo: BASE.md, «Entorno».
"""
import os, pathlib, shutil, subprocess, sys

CASA = pathlib.Path("C:/Users/USER/Documents/Proyectos/tunel-viento")      # absoluto: la copia en la que prueba delegar.py no lleva .rust ni .venv
RUST, PUENTE, ZIG = CASA / ".rust", CASA / ".rust/puente/as.exe", CASA / ".venv/Lib/site-packages/ziglang/zig.exe"
PROPIOS = RUST / "rustup/toolchains/stable-x86_64-pc-windows-gnu/lib/rustlib/x86_64-pc-windows-gnu/bin/self-contained"      # aquí está su dlltool, que busca el ensamblador en su misma carpeta
RAIZ = pathlib.Path(__file__).resolve().parents[1]


def entorno():
    zig = {} if RAIZ == CASA else {k: str(RAIZ / ".tmp/zig") for k in ("ZIG_GLOBAL_CACHE_DIR", "ZIG_LOCAL_CACHE_DIR")}      # la rama de Qwen4 no puede escribir fuera de su carpeta
    return os.environ | zig | {"RUSTUP_HOME": str(RUST / "rustup"), "CARGO_HOME": str(RUST / "cargo"), "PATH": f"{PUENTE.parent};{RUST / 'cargo/bin'};{os.environ['PATH']}"}


def destino(): return pathlib.Path(os.environ.get("CARGO_TARGET_DIR") or CASA / "target")      # donde deja lo compilado: en la copia de delegar.py, en la carpeta de siempre (.rust/cargo/config.toml)


def cargo(*a, cwd=RAIZ, **k):
    if not PUENTE.exists():
        PUENTE.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(PROPIOS / "dlltool.exe", PUENTE.parent)
        subprocess.run([str(RUST / "cargo/bin/rustc.exe"), "-O", str(CASA / "herramientas/as.rs"), "-o", str(PUENTE)], env=entorno() | {"ZIG": str(ZIG)}, check=True)
    return subprocess.run([str(RUST / "cargo/bin/cargo.exe"), *a], cwd=cwd, env=entorno(), **k)


if __name__ == "__main__":
    sys.exit(cargo(*sys.argv[1:], cwd=pathlib.Path.cwd()).returncode)
