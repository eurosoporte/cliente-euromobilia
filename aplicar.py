#!/usr/bin/env python3
"""Convierte el codigo oficial de RustDesk en el cliente 'solo entrante' de Euromobilia.

Uso: python3 aplicar.py RUTA_DEL_CODIGO_DE_RUSTDESK
Si el codigo oficial cambia y un punto ya no coincide, se detiene sin compilar a medias.
No toca ni falsifica la verificacion de firma de los clientes generados con RustDesk Pro:
este cliente lleva su configuracion integrada y no lee custom.txt.
"""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
BRAND = Path(__file__).resolve().parent / "marca"


def replace(rel, old, new):
    path = ROOT / rel
    text = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    if text.count(old) != 1:
        sys.exit(f"ERROR: {rel}: se esperaba 1 coincidencia y hay {text.count(old)}:\n{old}")
    text = text.replace(old, new)
    if crlf:
        text = text.replace("\n", "\r\n")
    path.write_bytes(text.encode("utf-8"))


config = json.loads((BRAND / "configuracion.json").read_text(encoding="utf-8"))
assert re.fullmatch(r"[A-Za-z][A-Za-z0-9-]+", config["app-name"]), "app-name: letras, numeros y guion, sin espacios"
assert config["app-name"] != "RustDesk", "app-name: ese nombre es el del cliente oficial y chocaria con el"
assert config["conn-type"] == "incoming"
shutil.copyfile(BRAND / "configuracion.json", ROOT / "res/cliente.json")

# 1. Configuracion integrada en el programa.
src = "src/common.rs"
text = (ROOT / src).read_bytes().decode("utf-8").replace("\r\n", "\n")
start = text.index("pub fn load_custom_client() {")
end = text.index("fn read_custom_client_advanced_settings(")
replace(src, text[start:end], '''pub fn load_custom_client() {
    match serde_json::from_str::<std::collections::HashMap<String, serde_json::Value>>(
        include_str!("../res/cliente.json"),
    ) {
        Ok(data) => apply_custom_client(data),
        Err(err) => log::error!("Failed to parse built-in client config: {}", err),
    }
}

''')
replace(src, '''    let Ok(mut data) =
        serde_json::from_slice::<std::collections::HashMap<String, serde_json::Value>>(&data)
    else {
        log::error!("Failed to parse custom client config");
        return;
    };

''', '''    let Ok(data) =
        serde_json::from_slice::<std::collections::HashMap<String, serde_json::Value>>(&data)
    else {
        log::error!("Failed to parse custom client config");
        return;
    };
    apply_custom_client(data);
}

fn apply_custom_client(mut data: std::collections::HashMap<String, serde_json::Value>) {
''')

# 2. Datos del ejecutable. Se conserva el copyright original.
rc = "flutter/windows/runner/Runner.rc"
replace(rc, '"CompanyName", "Purslane Tech Pte. Ltd."', '"CompanyName", "Euromobilia"')
replace(rc, '"FileDescription", "RustDesk Remote Desktop"',
        '"FileDescription", "Rust-Desk de Euromobilia (basado en RustDesk)"')
replace(rc, '"ProductName", "RustDesk"', f'"ProductName", "{config["app-name"]}"')
replace(rc, '"OriginalFilename", "rustdesk.exe"', f'"OriginalFilename", "{config["app-name"]}.exe"')

# 3. El instalador conserva el titular original del copyright.
replace("res/msi/preprocess.py",
        '    license_content = re.sub(r"Purslane(?: Tech Pte\\.)? Ltd", app_name, license_content, flags=re.IGNORECASE)\n',
        "")

# 4. El logotipo se reduce con suavizado.
replace("flutter/lib/common.dart", """          final image = Image.asset(
            asset,
            fit: BoxFit.contain,
""", """          final image = Image.asset(
            asset,
            fit: BoxFit.contain,
            filterQuality: FilterQuality.medium,
""")

# 5. El ID inicial es el nombre del equipo. Si ya lo usa otro equipo, el servidor lo
#    rechaza y el programa pasa por si solo a un ID numerico.
cfg = "libs/hbb_common/src/config.rs"
replace(cfg, """        #[cfg(not(any(target_os = "android", target_os = "ios")))]
        {
            let mut id = 0u32;
            if let Ok(Some(ma))""", """        #[cfg(not(any(target_os = "android", target_os = "ios")))]
        {
            if let Some(id) = whoami::fallible::hostname()
                .ok()
                .and_then(|name| Self::id_from_hostname(&name))
            {
                log::info!("Generated id {} from hostname", id);
                return Some(id);
            }
            let mut id = 0u32;
            if let Ok(Some(ma))""")
replace(cfg, "    fn get_auto_id() -> Option<String> {\n", """    // The ID must start with a letter and have 6 to 16 characters.
    #[cfg(not(any(target_os = "android", target_os = "ios")))]
    fn id_from_hostname(hostname: &str) -> Option<String> {
        let name = hostname.trim_end_matches('\\0').to_ascii_lowercase();
        if crate::is_valid_custom_id(&name) {
            return Some(name);
        }
        let name = format!("em-{}", name);
        if crate::is_valid_custom_id(&name) {
            Some(name)
        } else {
            None
        }
    }

    fn get_auto_id() -> Option<String> {
""")

# 6. Imagenes.
for name, targets in {
    "icon.ico": ["res/icon.ico", "flutter/windows/runner/resources/app_icon.ico"],
    "tray-icon.ico": ["res/tray-icon.ico"],
    # icon.png NO va en flutter/assets: el programa lo reduciria sin suavizar y se veria
    # pixelado en la bandeja. Sin el, usa tray-icon.ico y el SVG, que son nitidos.
    "icon.png": ["res/icon.png"],
    "icon.svg": ["flutter/assets/icon.svg"],
    "logo.png": ["flutter/assets/logo.png"],
}.items():
    for target in targets:
        shutil.copyfile(BRAND / name, ROOT / target)

print("Cambios aplicados correctamente.")
