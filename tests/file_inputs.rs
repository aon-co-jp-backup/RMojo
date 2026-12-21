use rmojo::{run_source, run_source_with_files};
use std::collections::HashMap;

#[test]
fn snapshots_are_exact_and_local_to_one_run() {
    let src = "x = read_utf8_or_ascii('a')\nif x != '???A':\n    raise ValueError('wrong fallback')\n";
    let files = HashMap::from([("a".to_owned(), vec![0xc3, 0xa9, 0xff, b'A'])]);
    run_source_with_files(src, files.clone()).unwrap();
    assert!(run_source(src).unwrap_err().contains("PermissionError"));
    assert!(run_source_with_files("print(read_utf8_or_ascii('./a'))", files)
        .unwrap_err().contains("PermissionError"));
    assert!(run_source("read_utf8_or_ascii(3)").unwrap_err().contains("TypeError"));
}

#[test]
fn writer_requires_a_host_and_propagates_errors() {
    let src = "write_text_file('out', 'a', 'text')";
    assert!(run_source(src).unwrap_err().contains("PermissionError"));
    let reject = |base: &str, rel: &str, data: &str| {
        assert_eq!((base, rel, data), ("out", "a", "text"));
        Err("output denied".to_owned())
    };
    assert!(rmojo::run_source_with_io(src, HashMap::new(), Some(&reject))
        .unwrap_err().contains("output denied"));
}
