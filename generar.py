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

# Trabajar siempre en la carpeta donde está este programa, sin importar desde dónde se ejecute.
os.chdir(os.path.dirname(os.path.abspath(__file__)))

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else (
    "https://mncasaalfredogonzalesflores.github.io/DifusionPatrimonial/"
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

    qrcode.make(f"{BASE_URL}detalle.html?id={numero}").save(
    f"qr/{numero}.png"

    )

with open("datos.json", "w", encoding="utf-8") as archivo:
    json.dump(registros, archivo, ensure_ascii=False, indent=2)

print(f"{len(registros)} reliquias generadas desde {ARCHIVO}; QR apuntando a {BASE_URL}")


# ---------------------------------------------------------------------------
# AUDIOS: una página y un código QR por cada archivo de la carpeta Audios
# ---------------------------------------------------------------------------
import unicodedata
import textwrap
from PIL import Image, ImageDraw, ImageFont

CARPETA_AUDIOS = "Audios"
TABLA_AUDIOS = "audios.xlsx"
EXT_AUDIO = {
    ".mp3": "audio/mpeg", ".mp4": "audio/mp4", ".m4a": "audio/mp4",
    ".aac": "audio/aac", ".wav": "audio/wav", ".ogg": "audio/ogg",
}
COLUMNAS_AUDIO = ["Código", "Archivo", "Título", "Descripción",
                  "Title (EN)", "Description (EN)", "Archivo (EN)"]


def normal(t):
    return unicodedata.normalize("NFC", str(t)).strip().lower()


def titulo_desde_archivo(nombre):
    base = os.path.splitext(nombre)[0].strip()
    if base.lower().startswith("audio "):
        base = base[6:].strip()
    return base[:1].upper() + base[1:]


def fuente(tam):
    for nombre in ("arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def centrado(dibujo, x, y, texto, fnt):
    ancho = dibujo.textlength(texto, font=fnt)
    dibujo.text((x - ancho / 2, y), texto, font=fnt, fill="black")


def hoja_de_codigos(items):
    """Hojas A4 listas para imprimir: 12 códigos por hoja con su título."""
    ancho, alto = 1654, 2339
    cols, filas = 3, 4
    por_hoja = cols * filas
    cab = 170
    cw, ch = ancho // cols, (alto - cab) // filas
    rutas = []
    for p in range(0, len(items), por_hoja):
        hoja = Image.new("RGB", (ancho, alto), "white")
        d = ImageDraw.Draw(hoja)
        d.text((60, 60), "Códigos QR de los audios", font=fuente(54), fill="black")
        for i, (cod, titulo, url) in enumerate(items[p:p + por_hoja]):
            c, f = i % cols, i // cols
            x0, y0 = c * cw, cab + f * ch
            qr = qrcode.make(url).convert("RGB").resize((330, 330), Image.NEAREST)
            hoja.paste(qr, (x0 + (cw - 330) // 2, y0 + 10))
            centrado(d, x0 + cw // 2, y0 + 350, cod, fuente(30))
            y = y0 + 392
            for linea in textwrap.wrap(titulo, 26)[:2]:
                centrado(d, x0 + cw // 2, y, linea, fuente(28))
                y += 34
        ruta = f"qr_audios/hoja_{p // por_hoja + 1}.png"
        hoja.save(ruta)
        rutas.append(ruta)
    return rutas


def generar_audios():
    if not os.path.isdir(CARPETA_AUDIOS):
        print(f"No hay carpeta {CARPETA_AUDIOS}: se omiten los audios.")
        return
    os.makedirs("qr_audios", exist_ok=True)

    archivos = sorted(
        f for f in os.listdir(CARPETA_AUDIOS)
        if os.path.splitext(f)[1].lower() in EXT_AUDIO
    )

    # La tabla audios.xlsx guarda el código de cada audio para que su QR no cambie
    # nunca, aunque se agreguen audios, se cambie el título o se reordenen filas.
    filas = []
    if os.path.isfile(TABLA_AUDIOS):
        tabla = pd.read_excel(TABLA_AUDIOS, dtype=str).fillna("")
        for col in COLUMNAS_AUDIO:
            if col not in tabla.columns:
                tabla[col] = ""
        filas = tabla[COLUMNAS_AUDIO].to_dict("records")

    numeros = []
    for f in filas:
        m = re.search(r"(\d+)", f["Código"])
        if m:
            numeros.append(int(m.group(1)))
    siguiente = max(numeros or [0]) + 1

    conocidos = {normal(f["Archivo"]) for f in filas}
    # Un archivo puesto en la columna "Archivo (EN)" es la versión en inglés de otro audio:
    # no se publica como un audio aparte.
    en_uso = {normal(f["Archivo (EN)"]) for f in filas if f["Archivo (EN)"].strip()}
    for nombre in archivos:
        if normal(nombre) not in conocidos and normal(nombre) not in en_uso:
            filas.append({"Código": "", "Archivo": nombre,
                          "Título": titulo_desde_archivo(nombre), "Descripción": "",
                          "Title (EN)": "", "Description (EN)": "", "Archivo (EN)": ""})
    for f in filas:
        if not f["Código"].strip():
            f["Código"] = f"A{siguiente:02d}"
            siguiente += 1

    existentes = {normal(a): a for a in archivos}
    publicados, para_hoja, omitidos, vistos = [], [], [], set()
    for f in filas:
        real = existentes.get(normal(f["Archivo"]))
        if not real:
            omitidos.append(f["Archivo"])
            continue
        cod = f["Código"].strip()
        if cod in vistos:
            print(f"AVISO: el código {cod} está repetido en {TABLA_AUDIOS}; se omite {real}.")
            continue
        vistos.add(cod)
        titulo = f["Título"].strip() or titulo_desde_archivo(real)
        url = f"{BASE_URL}audio.html?id={cod}"
        en_real = ""
        if f["Archivo (EN)"].strip():
            en_real = existentes.get(normal(f["Archivo (EN)"]), "")
            if not en_real:
                print(f"AVISO: no se encontró {f['Archivo (EN)']} en {CARPETA_AUDIOS}; el audio {cod} usará el archivo principal.")
        publicados.append({
            "id": cod,
            "titulo": titulo,
            "descripcion": f["Descripción"].strip(),
            "titulo_en": f["Title (EN)"].strip(),
            "descripcion_en": f["Description (EN)"].strip(),
            "archivo": f"{CARPETA_AUDIOS}/{real}",
            "archivo_en": f"{CARPETA_AUDIOS}/{en_real}" if en_real else "",
            "tipo": EXT_AUDIO[os.path.splitext(real)[1].lower()],
        })
        qrcode.make(url).save(f"qr_audios/{cod}.png")
        para_hoja.append((cod, titulo, url))

    with open("audios.json", "w", encoding="utf-8") as archivo:
        json.dump(publicados, archivo, ensure_ascii=False, indent=2)

    hojas = hoja_de_codigos(para_hoja)

    try:
        from openpyxl import load_workbook
        pd.DataFrame(filas, columns=COLUMNAS_AUDIO).to_excel(TABLA_AUDIOS, index=False)
        libro = load_workbook(TABLA_AUDIOS)
        hoja = libro.active
        for letra, ancho in zip("ABCDEFG", (10, 46, 34, 50, 34, 50, 46)):
            hoja.column_dimensions[letra].width = ancho
        libro.save(TABLA_AUDIOS)
    except PermissionError:
        print(f"AVISO: cierre {TABLA_AUDIOS} en Excel y ejecute de nuevo para guardar la tabla.")

    for nombre in omitidos:
        print(f"AVISO: {nombre} ya no está en la carpeta {CARPETA_AUDIOS}; no se publica.")
    print(f"{len(publicados)} audios generados; QR en la carpeta qr_audios "
          f"({len(hojas)} hoja(s) para imprimir).")


generar_audios()
