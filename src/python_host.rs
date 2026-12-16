// Explicit trusted-code mode only. The embedded evaluator never launches Python.
use std::io::{self, Write};
use std::process::{Command, ExitStatus, Stdio};

pub fn run(interpreter: &str, file: &str, args: &[String]) -> io::Result<ExitStatus> {
    let mut python = Command::new(interpreter);
    if file.ends_with(".py") {
        return python.arg("--").arg(file).args(args).status();
    }
    if !file.ends_with(".mojo") && !file.ends_with(".🔥") {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "expected a .py or .mojo file",
        ));
    }
    let src = std::fs::read_to_string(file)?;
    let translated = rmojo::mojo_syntax::to_python_host(&src)
        .map_err(|e| io::Error::new(io::ErrorKind::InvalidData, e))?;
    // The fixed launcher keeps user paths and arguments separate from code.
    let launcher = r#"import os, sys
sys.argv.pop(0)
__file__ = os.path.abspath(sys.argv[0])
sys.path[0] = os.path.dirname(__file__)
exec(compile(sys.stdin.buffer.read().decode('utf-8'), __file__, 'exec'))
main()
"#;
    let mut child = python
        .arg("-c")
        .arg(launcher)
        .arg(file)
        .args(args)
        .stdin(Stdio::piped())
        .spawn()?;
    let sent = child.stdin.take().unwrap().write_all(translated.as_bytes());
    let status = child.wait()?;
    if status.success() {
        sent?;
    }
    Ok(status)
}
