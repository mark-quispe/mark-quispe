"""Tarjetas de proyecto animadas: arte ASCII + texto, en versión clara y oscura.

Se ejecuta a mano cuando cambia un proyecto (no en GitHub Actions):

    python .github/scripts/proyectos.py

Usa las animaciones ASCII de art/ y genera art/proyecto-<nombre>-<tema>.webp.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import FUENTES, TEMAS  # noqa: E402

S = 2          # se dibuja al doble para que el texto se vea nítido
DURACION = 110  # ms por fotograma

PROYECTOS = [
    {
        "archivo": "academic-search-rag", "ascii": "art/tormenta_ascii.webp", "recorte": (0, 0, 420, 600),
        "ancho": 830, "alto": 350, "titulo": "Academic Search RAG", "destacado": True,
        "texto": "API grupal que responde preguntas en lenguaje natural sobre las mallas curriculares "
                 "de la UNMSM: identifica cursos, ciclos y carreras a partir de planes de estudio, "
                 "mallas y sumillas de la Facultad de Ciencias Matemáticas, y cita el documento "
                 "oficial y la página de donde sale cada respuesta.",
        "chips": ["Python", "FastAPI", "RAG"],
    },
    {
        "archivo": "claude-plan-limits", "ascii": "art/girasol_ascii_compacto.webp", "recorte": None,
        "ancho": 410, "alto": 350, "titulo": "Claude Plan Limits",
        "texto": "Una barra en Claude Code que muestra cuánto llevas del límite de 5 horas y del semanal, cuándo se reinician, los tokens de la sesión y cuánto costaría por API.",
        "chips": ["Claude Code", "TypeScript"],
    },
    {
        "archivo": "claude-chat-notes", "ascii": "art/rosa_ascii.webp", "recorte": None,
        "ancho": 410, "alto": 350, "titulo": "Claude Chat Notes",
        "texto": "Un panel en Claude Code donde guardas lo que resaltas de las respuestas de Claude; Haiku ordena las notas por tema y proyecto.",
        "chips": ["Claude Code", "TypeScript"],
    },
]


def letra(size, peso=400, cursiva=False):
    archivo = "EBGaramond-Italic[wght].ttf" if cursiva else "EBGaramond[wght].ttf"
    f = ImageFont.truetype(str(FUENTES / archivo), int(size * S))
    f.set_variation_by_axes([peso])
    return f


def partir(d, texto, fuente, ancho_max):
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if actual and d.textlength(prueba, font=fuente) > ancho_max:
            lineas.append(actual)
            actual = palabra
        else:
            actual = prueba
    return lineas + ([actual] if actual else [])


def fondo(p, t, ascii_w):
    """Todo lo fijo de la tarjeta: panel, texto y etiquetas."""
    W, H = p["ancho"], p["alto"]
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((S, S, W * S - S, H * S - S), radius=6 * S, fill=t["fondo"],
                        outline=t["borde"], width=int(1.5 * S))
    for x, y in [(8, 8), (W - 8, 8), (8, H - 8), (W - 8, H - 8)]:
        d.polygon([(x * S, (y - 4) * S), ((x + 4) * S, y * S), (x * S, (y + 4) * S), ((x - 4) * S, y * S)],
                  fill=t["oro"])
    # Recuadro oscuro del ASCII (oscuro también en el tema claro, para que el ASCII se lea)
    d.rounded_rectangle((16 * S, 16 * S, (16 + ascii_w) * S, (H - 16) * S), radius=4 * S,
                        fill="#0f0c0b", outline=t["borde"], width=S)
    x = 16 + ascii_w + 26
    ancho_texto = W - x - 28
    y = 34
    if p.get("destacado"):
        d.text((x * S, (y + 12) * S), "PROYECTO DESTACADO", font=letra(12, 600), fill=t["oro"], anchor="ls")
        y += 26
    tamaño = 30 if p.get("destacado") else 24
    d.text((x * S, (y + tamaño) * S), p["titulo"], font=letra(tamaño, 600), fill=t["titulo"], anchor="ls")
    y += tamaño + 14
    d.rectangle((x * S, y * S, (x + 40) * S, y * S + 2 * S), fill=t["acento"])
    y += 14
    f = letra(18 if p.get("destacado") else 16.5)
    alto_linea = 26 if p.get("destacado") else 23
    for linea in partir(d, p["texto"], f, ancho_texto * S)[:7]:
        y += alto_linea
        d.text((x * S, y * S), linea, font=f, fill=t["texto"], anchor="ls")
    # Etiquetas y enlace al pie
    cx, fc = x, letra(14)
    base = H - 26
    for chip in p["chips"]:
        w = d.textlength(chip, font=fc) / S + 22
        d.rounded_rectangle((cx * S, (base - 21) * S, (cx + w) * S, (base + 6) * S), radius=13 * S,
                            fill=t["chip"], outline=t["borde"], width=S)
        d.text(((cx + 11) * S, base * S), chip, font=fc, fill=t["texto"], anchor="ls")
        cx += w + 8
    if p.get("destacado"):
        d.text(((W - 28) * S, base * S), "Ver repositorio ↗", font=letra(14, 400, True), fill=t["oro"], anchor="rs")
    return img


def generar(p, tema):
    t = TEMAS[tema]
    anim = Image.open(p["ascii"])
    W, H = p["ancho"], p["alto"]
    caja_h = H - 32 - 8
    primer = anim.convert("RGBA")
    if p["recorte"]:
        primer = primer.crop(p["recorte"])
    escala = caja_h * S / primer.height
    ascii_w = int(primer.width * escala / S) + 8
    base = fondo(p, t, ascii_w)
    frames = []
    for i in range(anim.n_frames):
        anim.seek(i)
        fr = anim.convert("RGBA")
        if p["recorte"]:
            fr = fr.crop(p["recorte"])
        fr = fr.resize((int(fr.width * escala), int(fr.height * escala)), Image.LANCZOS)
        img = base.copy()
        img.alpha_composite(fr, ((16 + 4) * S + ((ascii_w - 8) * S - fr.width) // 2, 20 * S))
        frames.append(img.resize((img.width * 5 // 8, img.height * 5 // 8), Image.LANCZOS))  # más liviano
    salida = Path(f"art/proyecto-{p['archivo']}-{tema}.webp")
    frames[0].save(salida, save_all=True, append_images=frames[1:], duration=DURACION, loop=0,
                   quality=80, method=4)
    return salida


for p in PROYECTOS:
    for tema in TEMAS:
        s = generar(p, tema)
        print(s, s.stat().st_size // 1024, "KB")
