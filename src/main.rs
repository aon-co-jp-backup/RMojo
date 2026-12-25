mod python_host;

fn main() {
    let mut args: Vec<String> = std::env::args().collect();
    let mut files = std::collections::HashMap::new();
    let mut outputs = Vec::new();
    let io_flag = |arg: Option<&String>| matches!(arg.map(String::as_str), Some("--read-file" | "--write-file"));
    if args.get(1).map(String::as_str) == Some("run") && io_flag(args.get(2)) {
        let mut i = 2;
        while io_flag(args.get(i)) {
            i += 2;
        }
        if i + 1 != args.len() || args[i].starts_with("--") {
            eprintln!("usage: rmojo run [--read-file PATH | --write-file PATH]... <script>");
            std::process::exit(2);
        }
        for pair in args[2..i].chunks_exact(2) {
            let path = &pair[1];
            if pair[0] == "--write-file" {
                outputs.push(path.clone());
            } else {
                files.entry(path.clone()).or_insert_with(|| std::fs::read(path).unwrap_or_default());
            }
        }
        args.drain(2..i);
    }
    if args.get(1).map(String::as_str) == Some("run")
        && args.get(2).map(String::as_str) == Some("--python")
    {
        if args.len() < 5 {
            eprintln!("usage: rmojo run --python <interpreter> <trusted-file.py|file.mojo> [args...]");
            std::process::exit(2);
        }
        match python_host::run(&args[3], &args[4], &args[5..]) {
            Ok(status) => std::process::exit(status.code().unwrap_or(1)),
            Err(e) => {
                eprintln!("rmojo: Python host: {e}");
                std::process::exit(1);
            }
        }
    }
    rmojo::update::on_startup(&args); // 起動時の自動バージョンアップ(24時間に1回、切り離して確認。RMOJO_NO_UPDATE=1 で停止)
    match args.get(1).map(String::as_str) {
        Some(rmojo::update::WORKER_ARG) => {
            if let Err(e) = rmojo::update::run_worker() {
                if let Some(h) = std::env::var_os("HOME").or_else(|| std::env::var_os("USERPROFILE")) {
                    let _ = std::fs::write(std::path::Path::new(&h).join(".rmojo").join("last_error"), e);
                }
            }
        }
        Some("update") if rmojo::update::disabled() => println!("rmojo: 自動更新は無効です(環境変数 RMOJO_NO_UPDATE または CI が設定されています)"),
        Some("update") => match rmojo::update::run_worker() {
            Ok(Some(v)) => println!("rmojo: {v} に更新しました"),
            Ok(None) => println!("rmojo: 最新です({})", rmojo::update::CURRENT),
            Err(e) => {
                eprintln!("rmojo: 更新できません: {e}");
                std::process::exit(1);
            }
        },
        Some("--version") | Some("-V") => println!("rmojo {} (Rust, no C++)", env!("CARGO_PKG_VERSION")),
        Some("cpu") => print!("{}", open_cpu::inventory().summary()),
        Some("run") if args.len() > 2 => {
            let src = match std::fs::read_to_string(&args[2]) {
                Ok(s) => s,
                Err(e) => {
                    eprintln!("rmojo: cannot read {}: {e}", args[2]);
                    std::process::exit(2);
                }
            };
            let src = if args[2].ends_with(".mojo") || args[2].ends_with(".🔥") {
                rmojo::set_copy_mode(true);
                match rmojo::mojo_syntax::to_python(&src) {
                    Ok(s) => s,
                    Err(e) => {
                        eprintln!("{e}");
                        std::process::exit(2);
                    }
                }
            } else {
                src
            };
            // run on a big stack so deep (but bounded) recursion is safe
            let h = std::thread::Builder::new().stack_size(1 << 28).spawn(move || {
                let writer = |base: &str, rel: &str, text: &str| {
                    let requested = std::path::Path::new(base).join(rel);
                    let path = outputs.iter().map(std::path::Path::new)
                        .find(|p| p.as_os_str() == requested.as_os_str())
                        .ok_or("PermissionError: output not supplied through --write-file")?;
                    if let Some(parent) = path.parent() {
                        std::fs::create_dir_all(parent).map_err(|e| format!("IOError: {e}"))?;
                    }
                    std::fs::write(path, text).map_err(|e| format!("IOError: {e}"))
                };
                rmojo::run_source_with_io(&src, files, Some(&writer))
            });
            match h.map(|h| h.join()) {
                Ok(Ok(Ok(()))) => {}
                Ok(Ok(Err(e))) => {
                    eprintln!("{e}");
                    std::process::exit(1);
                }
                _ => {
                    eprintln!("rmojo: internal error");
                    std::process::exit(70);
                }
            }
        }
        _ => {
            eprintln!("usage: rmojo run [--read-file PATH | --write-file PATH]... <file.mojo|file.py> | rmojo run --python <interpreter> <trusted-file> [args...] | rmojo --version");
            std::process::exit(2);
        }
    }
}
