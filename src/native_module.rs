//! Statically linked modules only. No interpreter, dynamic loading or process launch.
use super::{Er, Stmt, R, V};
use rfastapi_core as core_api;
use std::rc::Rc;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum NativeModule {
    Python,
    RFastApi,
    RFaRea,
}

pub(super) fn bindings(stmt: &Stmt) -> R<Vec<(String, NativeModule)>> {
    let aliases = match stmt {
        Stmt::Import(i) => {
            return i
                .names
                .iter()
                .map(|a| {
                    let module = match a.name.as_str() {
                        "rfastapi" => NativeModule::RFastApi,
                        "rfarea" => NativeModule::RFaRea,
                        _ => {
                            return Err(format!(
                                "ImportError: unsupported native import '{}'",
                                a.name
                            )
                            .into())
                        }
                    };
                    Ok((a.asname.as_ref().unwrap_or(&a.name).to_string(), module))
                })
                .collect()
        }
        Stmt::ImportFrom(i)
            if i.level.map_or(0, |n| n.to_u32()) == 0
                && matches!(
                    i.module.as_ref().map(|s| s.as_str()),
                    Some("std.python" | "python")
                ) =>
        {
            &i.names
        }
        _ => return Err("ImportError: unsupported native import".into()),
    };
    aliases
        .iter()
        .map(|a| {
            if a.name.as_str() != "Python" {
                return Err(format!("ImportError: unsupported native import '{}'", a.name).into());
            }
            Ok((
                a.asname.as_ref().unwrap_or(&a.name).to_string(),
                NativeModule::Python,
            ))
        })
        .collect()
}

impl NativeModule {
    pub(super) fn name(self) -> &'static str {
        match self {
            Self::Python => "std.python.Python",
            Self::RFastApi => "rfastapi",
            Self::RFaRea => "rfarea",
        }
    }

    pub(super) fn call(self, method: &str, args: &[V]) -> R<V> {
        let text = |s: String| V::S(Rc::new(s));
        let decode = |v: Vec<u8>| text(String::from_utf8_lossy(&v).into_owned());
        let invalid = || {
            Er::from(format!(
                "TypeError: invalid arguments to {}.{method}",
                self.name()
            ))
        };
        match (self, method, args) {
            (Self::Python, "import_module", [V::S(name)]) if name.as_str() == "rfarea" => {
                Ok(V::Module(Self::RFaRea))
            }
            (Self::RFaRea, "render_page", [V::S(title), V::S(body)]) => {
                use rfarea::Component;
                if title.len() + body.len() > 1 << 20 {
                    return Err("ValueError: input exceeds 1 MiB".into());
                }
                let safe_title = rfarea::Text(title).render();
                let safe_body = rfarea::Text(body).render();
                Ok(text(format!(
                    "<!doctype html><html><head><title>{safe_title}</title></head><body>{safe_body}</body></html>"
                )))
            }
            (Self::RFaRea, "render_text", [V::S(s)]) => {
                use rfarea::Component;
                if s.len() > 1 << 20 {
                    return Err("ValueError: input exceeds 1 MiB".into());
                }
                Ok(text(rfarea::Text(s).render()))
            }
            (Self::RFaRea, "grid_cell", [V::I(a), V::I(b), V::I(c)]) => {
                let (Ok(offset), Ok(index), Ok(columns)) =
                    (u32::try_from(*a), u32::try_from(*b), u32::try_from(*c))
                else {
                    return Ok(V::I(-1));
                };
                Ok(V::I(rfarea::grid_cell(offset, index, columns).into()))
            }
            (Self::RFaRea, "render_page" | "render_text" | "grid_cell", _) => Err(invalid()),
            (Self::Python, "import_module", [V::S(name)]) if name.as_str() == "rfastapi" => {
                Ok(V::Module(Self::RFastApi))
            }
            (Self::Python, "import_module", [V::S(name)]) => {
                Err(format!("ImportError: unsupported native module '{name}'").into())
            }
            (Self::Python, "import_module", _) => Err(invalid()),
            (Self::RFastApi, "backend", []) => Ok(text("rust".into())),
            (Self::RFastApi, "parse_int", [V::S(s)]) => core_api::parse_int(s.as_bytes())
                .map(V::I)
                .map_err(|e| Er::from(format!("ValueError: {e:?}"))),
            (Self::RFastApi, "query_decode", [V::S(s)]) if s.len() <= core_api::MAX_INPUT => {
                Ok(decode(core_api::query_decode(s.as_bytes())))
            }
            (Self::RFastApi, "query_last", [V::S(q), V::S(k)])
                if q.len() <= core_api::MAX_INPUT && k.len() <= core_api::MAX_INPUT =>
            {
                Ok(core_api::query_last(q.as_bytes(), k.as_bytes()).map_or(V::N, decode))
            }
            (Self::RFastApi, "backend" | "parse_int" | "query_decode" | "query_last", _) => {
                Err(invalid())
            }
            _ => Err(format!("AttributeError: {} has no method '{method}'", self.name()).into()),
        }
    }
}
