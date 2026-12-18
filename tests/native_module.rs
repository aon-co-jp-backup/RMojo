use rmojo::{compile_source, mojo_syntax, Value};

fn call(src: &str) -> Result<Value, String> {
    compile_source(src)?.call("check", &[])
}

#[test]
fn linked_core_handles_aliases_and_limits() {
    let result = call("import rfastapi as api\ndef check():\n    return api.parse_int(' -9_223_372_036_854_775_808 ')");
    assert_eq!(result.unwrap(), Value::Int(i64::MIN));
    for value in ["9223372036854775808", "3.2", "x"] {
        assert!(call(&format!(
            "import rfastapi\ndef check():\n    return rfastapi.parse_int('{value}')"
        ))
        .unwrap_err()
        .contains("ValueError"));
    }
}

#[test]
fn mojo_import_uses_the_same_core() {
    let src = mojo_syntax::to_python(
        r#"from std.python import Python
def check() raises:
    var api = Python.import_module("rfastapi")
    return api.backend() + ":" + api.query_last("q=1&q=%E6%97%A5+2", "q")
"#,
    )
    .unwrap();
    assert_eq!(call(&src).unwrap(), Value::Str("rust:日 2".into()));
}

#[test]
fn local_import_and_missing_key() {
    assert_eq!(
        call("def check():\n    import rfastapi\n    return rfastapi.query_last('p=', 'q')")
            .unwrap(),
        Value::Null
    );
    assert_eq!(
        call("import rfastapi\ndef check():\n    return rfastapi.query_decode('a%2Bb+c')").unwrap(),
        Value::Str("a+b c".into())
    );
}

#[test]
fn rejects_unlinked_modules_and_invalid_calls() {
    for src in [
        "import os\ndef check():\n    return 1",
        "from std.python import Python\ndef check():\n    return Python.import_module('os')",
        "import rfastapi\ndef check():\n    return rfastapi.backend(1)",
        "import rfastapi\ndef check():\n    return rfastapi.missing()",
    ] {
        assert!(call(src).is_err(), "{src}");
    }
}

#[test]
fn rfarea_native_render_and_grid() {
    let src = mojo_syntax::to_python(
        "import rfarea as ui\ndef check():\n    return ui.render_text('<&>')\n",
    )
    .unwrap();
    assert_eq!(call(&src).unwrap(), Value::Str("&lt;&amp;&gt;".into()));
    assert_eq!(
        call("import rfarea\ndef check():\n    return rfarea.grid_cell(6, 30, 7)").unwrap(),
        Value::Int(36)
    );
    assert_eq!(
        call("import rfarea\ndef check():\n    return rfarea.grid_cell(-1, 0, 7)").unwrap(),
        Value::Int(-1)
    );
}

#[test]
fn native_page_escapes_metadata_and_text() {
    let src = "import rfarea\ndef check():\n    return rfarea.render_page('<title>', '<b>Hello</b>')";
    let Value::Str(html) = call(src).unwrap() else { panic!("expected HTML") };
    assert!(html.contains("&lt;title&gt;") && html.contains("&lt;b&gt;Hello&lt;/b&gt;"));
}
