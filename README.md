# Rust-Desk de Euromobilia

Cliente de soporte remoto **solo entrante** para los equipos de Euromobilia.
Es una modificación de [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.5
(commit `c8fcee54fa301850cbe22190e0c2dc38ba4f67bf`). No es un producto oficial de
RustDesk ni cuenta con su respaldo.

## Qué cambia

- Solo acepta conexiones; no permite conectarse a otros equipos.
- Servidor, clave pública y consola de Euromobilia integrados.
- Ajustes de red ocultos, sin inicio de sesión ni libreta de direcciones.
- Nombre e iconos propios.
- El ID inicial es el nombre del equipo.

Se mantienen los avisos de sesión activa, la autoría y el copyright originales.

## Compilar

**Actions → Compilar Soporte Euromobilia → Run workflow.** El instalador MSI queda
en la sección *Artifacts* de la ejecución.

## Archivos

| Archivo | Función |
|---|---|
| `marca/configuracion.json` | Servidor, clave pública y opciones |
| `marca/` | Logo e iconos |
| `aplicar.py` | Aplica los cambios al código oficial |
| `.github/workflows/compilar.yml` | Receta de compilación |

**No subir nunca** contraseñas, la clave privada del servidor (`id_ed25519`) ni certificados de firma.

## Licencia

AGPL-3.0, igual que RustDesk. El código de RustDesk pertenece a sus autores. La marca
y el logo de Euromobilia pertenecen a la empresa y no se ceden con esta licencia.
