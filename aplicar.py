#!/usr/bin/env python3
"""Convierte el codigo oficial de RustDesk en el cliente 'solo entrante' de Euromobilia.

Uso: python3 aplicar.py RUTA_DEL_CODIGO_DE_RUSTDESK
Si el codigo oficial cambia y un punto ya no coincide, se detiene sin compilar a medias.
No toca ni falsifica la verificacion de firma de los clientes generados con RustDesk Pro:
este cliente lleva su configuracion integrada y no lee custom.txt.
"""
import json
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
assert config["app-name"].isalnum(), "app-name: solo letras y numeros"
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
        '"FileDescription", "Soporte Euromobilia (basado en RustDesk)"')
replace(rc, '"ProductName", "RustDesk"', f'"ProductName", "{config["app-name"]}"')
replace(rc, '"OriginalFilename", "rustdesk.exe"', f'"OriginalFilename", "{config["app-name"]}.exe"')

# 3. El instalador conserva el titular original del copyright.
replace("res/msi/preprocess.py",
        '    license_content = re.sub(r"Purslane(?: Tech Pte\\.)? Ltd", app_name, license_content, flags=re.IGNORECASE)\n',
        "")

# 4. Imagenes.
for name, targets in {
    "icon.ico": ["res/icon.ico", "flutter/windows/runner/resources/app_icon.ico"],
    "tray-icon.ico": ["res/tray-icon.ico"],
    "icon.png": ["res/icon.png", "flutter/assets/icon.png"],
    "icon.svg": ["flutter/assets/icon.svg"],
    "logo.png": ["flutter/assets/logo.png"],
}.items():
    for target in targets:
        shutil.copyfile(BRAND / name, ROOT / target)

print("Cambios aplicados correctamente.")
