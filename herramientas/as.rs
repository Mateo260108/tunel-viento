// Puente: el «dlltool» que trae Rust en su variante GNU llama a un ensamblador, «as», que no trae. Este le pasa el trabajo al de Zig (PyPI, en .venv).
// Lo compila herramientas/rust.py la primera vez, en .rust/puente/as.exe. Usar el dlltool de Zig entero no vale: enlaza, pero el programa revienta al arrancar.
fn main() {
    let a: Vec<String> = std::env::args().skip(1).filter(|x| x != "--64").collect();
    let s = std::process::Command::new(env!("ZIG")).args(["cc", "-target", "x86_64-windows-gnu", "-c", "-x", "assembler"]).args(a).status().expect("no encuentro zig");
    std::process::exit(s.code().unwrap_or(1));
}
