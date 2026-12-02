"""
Genera datos.json y un código QR por cada reliquia a partir de un CSV
exportado de Microsoft Lists.

Uso:
    python generar.py URL_DEL_SITIO [ARCHIVO.csv]

Ejemplo:
    python generar.py https://usuario.github.io/catalogo/ Reliquias.csv

Las imágenes exportadas desde Microsoft Lists suelen contener nombres
internos de adjuntos. Si la imagen no está descargada en imagenes/, se
conserva ese nombre como imagen_origen y se usa una imagen local existente
(imagenes/ID.*) o se crea un marcador SVG.
"""
import json
import os
import re
import sys
import html
import pandas as pd
import qrcode

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else (
    "https://github.com/MNCasaAlfredoGonzalesFlores/DifusionPatrimonial.git"
)
if not BASE_URL.endswith("/"):
    BASE_URL += "/"

ARCHIVO = sys.argv[2] if len(sys.argv) > 2 else "Reliquias.csv"

os.makedirs("imagenes", exist_ok=True)
os.makedirs("qr", exist_ok=True)

def leer_csv(ruta):
    # Los CSV de Microsoft Lists pueden venir con BOM o separador variable.
    try:
        return pd.read_csv(ruta, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(ruta, encoding="cp1252")

df = leer_csv(ARCHIVO)

def texto(valor):
    if valor is None or pd.isna(valor):
        return ""
    return str(valor).strip()

def nombre_imagen(registro, numero):
    # No se puede usar directamente el nombre Reserved_ImageAttachment...
    # porque el archivo no necesariamente está incluido en el proyecto.
    for ext in ("jpg", "jpeg", "png", "webp", "JPG", "JPEG", "PNG", "svg"):
        ruta = f"imagenes/{numero}.{ext}"
        if os.path.isfile(ruta):
            return ruta

    # Marcador visual para registros cuya fotografía no se ha descargado.
    colores = ["#8a2f29", "#3d5a4f", "#c4912c", "#4a5f8a", "#6b5540"]
    color = colores[(numero - 1) % len(colores)]
    ruta = f"imagenes/{numero}.svg"
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(
            '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" '
            'viewBox="0 0 600 800">'
            f'<rect width="600" height="800" fill="{color}"/>'
            '<rect x="22" y="22" width="556" height="756" fill="none" '
            'stroke="#f1e6cc" stroke-width="3"/>'
            '<text x="300" y="340" font-family="Georgia,serif" font-size="28" '
            'fill="#f1e6cc" text-anchor="middle" letter-spacing="5">'
            'RELIQUIA</text>'
            f'<text x="300" y="450" font-family="Georgia,serif" '
            f'font-weight="bold" font-size="90" fill="#f1e6cc" '
            f'text-anchor="middle">{html.escape(registro)}</text></svg>'
        )
    return ruta

registros = []
for indice, fila in df.iterrows():
    codigo = texto(fila.get("Registro")) or f"R{indice + 1:03d}"
    coincidencia = re.search(r"(\d+)", codigo)
    numero = int(coincidencia.group(1)) if coincidencia else indice + 1
    titulo = texto(fila.get("Nombre")) or codigo

    registros.append({
        "id": numero,
        "registro": codigo,
        "titulo": titulo,
        "descripcion": texto(fila.get("Descripción")),
        "estado": texto(fila.get("Estado")),
        "material": texto(fila.get("Material")),
        "fecha_ingreso": texto(fila.get("Ingreso")),
        "dataccion": texto(fila.get("Datacción")),
        "tipo_ingreso": texto(fila.get("Tipo de Ingreso")),
        "ubicacion": texto(fila.get("Ubicación")),
        "origen": texto(fila.get("Origen")),
        "imagen_origen": texto(fila.get("Imagen")),
        "imagen": nombre_imagen(codigo, numero),
    })

    qrcode.make(f"{BASE_URL}detalle.html?id={numero:02d}").save(
        f"qr/{numero:02d}.png"
    )

with open("datos.json", "w", encoding="utf-8") as archivo:
    json.dump(registros, archivo, ensure_ascii=False, indent=2)

print(f"{len(registros)} reliquias generadas desde {ARCHIVO}; QR apuntando a {BASE_URL}")
