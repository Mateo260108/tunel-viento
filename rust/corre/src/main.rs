//! corre <orden.txt> — lanza un núcleo WGSL (`main`, grupo 0) y devuelve sus búferes.
//! Orden, una cosa por línea: archivo WGSL; gráfica (trozo de su nombre, o `-`); grupos de trabajo «x y z»; y por cada búfer «número r|rw archivo». Los `rw` se reescriben en su archivo.
//! Sale con 4 y el mensaje del compilador si el WGSL está mal, y con 5 si no hay gráfica.
use std::time::Instant;
use wgpu::util::DeviceExt;

fn fallo(codigo: i32, texto: impl std::fmt::Display) -> ! { println!("{texto}"); std::process::exit(codigo) }

/// Compila el WGSL aparte, antes de usarlo: wgpu solo dice que hay un error, y esto dice cuál y en qué línea.
fn revisa(fuente: &str) {
    use wgpu::naga::{front::wgsl, valid::{Capabilities, ValidationFlags, Validator}};
    let m = wgsl::parse_str(fuente).unwrap_or_else(|e| fallo(4, format!("WGSL ERROR (the code does not compile):\n{}", e.emit_to_string(fuente))));
    if let Err(e) = Validator::new(ValidationFlags::all(), Capabilities::all()).validate(&m) { fallo(4, format!("WGSL ERROR (the types or the names are wrong):\n{}", e.emit_to_string(fuente))) }
}

fn main() {
    let ruta = std::env::args().nth(1).unwrap_or_else(|| fallo(2, "falta la orden"));
    let orden = std::fs::read_to_string(&ruta).unwrap_or_else(|e| fallo(2, format!("{ruta}: {e}")));
    let l: Vec<&str> = orden.lines().filter(|l| !l.trim().is_empty()).collect();
    let fuente = std::fs::read_to_string(l[0]).unwrap_or_else(|e| fallo(2, format!("{}: {e}", l[0])));
    revisa(&fuente);
    let g: Vec<u32> = l[2].split_whitespace().map(|x| x.parse().unwrap()).collect();
    let b: Vec<(u32, bool, String)> = l[3..].iter().map(|l| { let mut p = l.splitn(3, ' '); (p.next().unwrap().parse().unwrap(), p.next() == Some("rw"), p.next().unwrap().to_string()) }).collect();

    let inst = wgpu::Instance::new(wgpu::InstanceDescriptor::new_without_display_handle());
    let todas = pollster::block_on(inst.enumerate_adapters(wgpu::Backends::VULKAN | wgpu::Backends::DX12));
    let quiere = l[1].to_lowercase();
    let a = todas.iter().find(|a| quiere == "-" || a.get_info().name.to_lowercase().contains(&quiere)).unwrap_or_else(|| fallo(5, format!("no hay ninguna grafica «{quiere}»: {:?}", todas.iter().map(|a| a.get_info().name).collect::<Vec<_>>())));
    let (d, cola) = pollster::block_on(a.request_device(&wgpu::DeviceDescriptor { required_limits: a.limits(), ..Default::default() })).unwrap_or_else(|e| fallo(5, e));
    d.on_uncaptured_error(std::sync::Arc::new(|e: wgpu::Error| fallo(4, format!("WGSL ERROR: {e}"))));

    let m = d.create_shader_module(wgpu::ShaderModuleDescriptor { label: Some("pieza"), source: wgpu::ShaderSource::Wgsl(fuente.into()) });
    let entradas: Vec<_> = b.iter().map(|(k, rw, _)| wgpu::BindGroupLayoutEntry { binding: *k, visibility: wgpu::ShaderStages::COMPUTE, ty: wgpu::BindingType::Buffer { ty: wgpu::BufferBindingType::Storage { read_only: !rw }, has_dynamic_offset: false, min_binding_size: None }, count: None }).collect();
    let bl = d.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor { label: None, entries: &entradas });
    let pl = d.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor { label: None, bind_group_layouts: &[Some(&bl)], ..Default::default() });
    let p = d.create_compute_pipeline(&wgpu::ComputePipelineDescriptor { label: None, layout: Some(&pl), module: &m, entry_point: Some("main"), compilation_options: Default::default(), cache: None });
    let bufs: Vec<wgpu::Buffer> = b.iter().map(|(_, _, f)| d.create_buffer_init(&wgpu::util::BufferInitDescriptor { label: None, contents: &std::fs::read(f).unwrap_or_else(|e| fallo(2, format!("{f}: {e}"))), usage: wgpu::BufferUsages::STORAGE | wgpu::BufferUsages::COPY_SRC })).collect();
    let bg = d.create_bind_group(&wgpu::BindGroupDescriptor { label: None, layout: &bl, entries: &b.iter().zip(&bufs).map(|((k, _, _), q)| wgpu::BindGroupEntry { binding: *k, resource: q.as_entire_binding() }).collect::<Vec<_>>() });

    let t = Instant::now();
    let mut e = d.create_command_encoder(&Default::default());
    { let mut c = e.begin_compute_pass(&Default::default()); c.set_pipeline(&p); c.set_bind_group(0, &bg, &[]); c.dispatch_workgroups(g[0], g[1], g[2]); }
    let vuelta: Vec<_> = b.iter().zip(&bufs).filter(|((_, rw, _), _)| *rw).map(|((_, _, f), q)| {
        let r = d.create_buffer(&wgpu::BufferDescriptor { label: None, size: q.size(), usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST, mapped_at_creation: false });
        e.copy_buffer_to_buffer(q, 0, &r, 0, q.size()); (f, r)
    }).collect();
    cola.submit([e.finish()]);
    for (_, r) in &vuelta { r.map_async(wgpu::MapMode::Read, .., |x| x.unwrap()); }
    d.poll(wgpu::PollType::Wait { submission_index: None, timeout: None }).unwrap();
    for (f, r) in &vuelta { std::fs::write(f, &r.get_mapped_range(..).unwrap()[..]).unwrap(); }
    println!("{} · {:?} · {:.1} ms", a.get_info().name, a.get_info().backend, t.elapsed().as_secs_f64() * 1e3);
}
