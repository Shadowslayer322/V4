"""Registra errores detectados en el OCR local y regenera references/retroalimentacion.md."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REF_DIR = SKILL_DIR / "references"
LOG_PATH = REF_DIR / "errores_ocr.jsonl"
MD_PATH = REF_DIR / "retroalimentacion.md"

CATEGORIAS = {
    "marca_minuscula": "Componente diminuto confirmado como ruido o dibujo.",
    "mancha_compacta": "La selección cubre fondo o arte en lugar de seguir las letras.",
    "omision_texto": "Texto real no detectado por Capikoma (globos pequeños, texto bordeado, títulos, dígitos).",
    "falsa_deteccion_arte": "Trazo de dibujo, ojo, cabello, ropa o trama capturado como texto.",
    "sfx_mal_clasificado": "SFX exterior incluido como diálogo o diálogo real descartado como external_sfx.",
    "trama_como_blanco": "Globo o recuadro con trama/screentone clasificado como relleno blanco sólido en lugar de generativo.",
    "globo_negro_fallido": "Globo negro o texto blanco sobre fondo oscuro mal detectado o invertido.",
    "globo_conectado_fusionado": "Globos dobles/multilóbulo fusionados en una sola unidad o con cajas invadiéndose.",
    "furigana_cortado": "Furigana o signos finales (！？…っ) fuera de text_bbox o recortados en la máscara.",
    "error_lectura_ocr": "Texto japonés/latino mal leído por ocr-ja-manga-v6 / ocr-latin-capikoma-1.",
    "cartela_titulo": "Cartela de capítulo (FILE.0XX / título editorial) omitida, rota o sin separar del arte.",
    "contorno_globo_o_borde": "Contorno de Koharu abierto, deformado sobre borde de página o capturando picos/rayos.",
    "cuadro_typeo": "Cuadro de typeo (typeo_frame / typeo_bbox) desalineado, muy estrecho o sin stroke_px sobre dibujo.",
    "orden_lectura": "Orden RTL de paneles o globos invertido.",
}

MODULOS_POR_CATEGORIA = {
    "omision_texto": "capikoma-ocr-local/motor.py (umbral/componentes)",
    "falsa_deteccion_arte": "capikoma-ocr-local/motor.py + preparacion.py",
    "sfx_mal_clasificado": "capikoma-ocr-local/detectar_globos.py + preparacion.py",
    "trama_como_blanco": "capikoma-ocr-local/preparacion.py + limpieza_ps.py",
    "globo_negro_fallido": "capikoma-ocr-local/motor.py + preparacion.py",
    "globo_conectado_fusionado": "capikoma-ocr-local/motor.py + typeo_geometria.py",
    "furigana_cortado": "capikoma-ocr-local/motor.py (agrupación) + preparacion.py",
    "error_lectura_ocr": "capikoma-ocr-local/motor.py (lectura CTC/orientación)",
    "cartela_titulo": "puente_ocr_local.py / titulos_noa.py",
    "contorno_globo_o_borde": "capikoma-ocr-local/ballons_adapter.py + preparacion.py",
    "cuadro_typeo": "capikoma-ocr-local/typeo_geometria.py",
    "orden_lectura": "capikoma-ocr-local/motor.py / preparacion.py",
}


def cargar_registros() -> list[dict]:
    if not LOG_PATH.is_file():
        return []
    registros = []
    for line in LOG_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            registros.append(json.loads(line))
    return registros


def regenerar_markdown(registros: list[dict]) -> None:
    REF_DIR.mkdir(parents=True, exist_ok=True)
    por_cat = Counter(r["categoria"] for r in registros)
    por_mod = defaultdict(list)
    for r in registros:
        por_mod[r.get("modulo_afectado") or MODULOS_POR_CATEGORIA.get(r["categoria"], "general")].append(r)

    lines = [
        "# Retroalimentación Viva del OCR Local (`capikoma-ocr-local`)",
        "",
        "Este documento se actualiza automáticamente con `scripts/registrar_error_ocr.py` cada vez que la IA verifica visualmente un lote generado por el OCR local.",
        "**Regla de uso:** Léelo al iniciar una revisión visual para anticipar los fallos recurrentes del detector y aplicar los parches correctos (`mask_edits`, `split`, `add`, `delete`, `update`).",
        "",
        f"- **Total de incidencias registradas:** {len(registros)}",
        f"- **Última actualización:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## Frecuencia por categoría",
        "",
        "| Categoría | Casos | Módulo principal | Descripción |",
        "|---|---:|---|---|",
    ]
    for cat, desc in CATEGORIAS.items():
        cnt = por_cat.get(cat, 0)
        if cnt or registros:
            mod = MODULOS_POR_CATEGORIA.get(cat, "")
            lines.append(f"| `{cat}` | {cnt} | `{mod}` | {desc} |")

    lines.extend(["", "## Reglas aprendidas y mejoras pendientes por módulo", ""])
    if not registros:
        lines.append("_Aún no hay casos registrados. Ejecuta `registrar_error_ocr.py` tras auditar un lote._")
    else:
        for mod, items in sorted(por_mod.items()):
            lines.append(f"### `{mod}` ({len(items)} casos)")
            reglas = []
            mejoras = []
            for it in items:
                regla = (it.get("regla_correccion") or "").strip()
                mejora = (it.get("mejora_codigo") or "").strip()
                if regla and regla not in reglas:
                    reglas.append(regla)
                if mejora and mejora not in mejoras:
                    mejoras.append(mejora)
            if reglas:
                lines.append("- **Reglas para la revisión IA:**")
                for r in reglas:
                    lines.append(f"  - {r}")
            if mejoras:
                lines.append("- **Mejoras sugeridas al código/OCR local:**")
                for m in mejoras:
                    lines.append(f"  - {m}")
            lines.append("")

        lines.extend([
            "## Casos reales verificados (últimos 40)",
            "",
            "| Fecha | Serie / Pág. | Unidad | Categoría | OCR Local | Corrección IA | Acción parche | Causa probable |",
            "|---|---|---|---|---|---|---|---|",
        ])
        for r in registros[-40:]:
            fecha = r.get("fecha", "")[:10]
            serie_pag = f"{r.get('serie', '?')} · {r.get('pagina', '?')}".replace("|", "/")
            unidad = str(r.get("unidad", "-")).replace("|", "/")
            cat = f"`{r.get('categoria', '')}`"
            ocr_txt = (r.get("ocr_local") or "-").replace("\n", " ").replace("|", "/")[:45]
            corr_txt = (r.get("correccion_ia") or "-").replace("\n", " ").replace("|", "/")[:45]
            accion = f"`{r.get('accion_parche', '-')}`"
            causa = (r.get("causa_probable") or "-").replace("\n", " ").replace("|", "/")[:70]
            lines.append(f"| {fecha} | {serie_pag} | {unidad} | {cat} | {ocr_txt} | {corr_txt} | {accion} | {causa} |")

    MD_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resumen", action="store_true", help="Solo regenera retroalimentacion.md")
    parser.add_argument("--categoria", choices=sorted(CATEGORIAS.keys()))
    parser.add_argument("--serie", default="Noa-senpai")
    parser.add_argument("--pagina", default="")
    parser.add_argument("--unidad", default="-")
    parser.add_argument("--bbox", default="")
    parser.add_argument("--ocr-local", default="")
    parser.add_argument("--correccion-ia", default="")
    parser.add_argument("--causa-probable", default="")
    parser.add_argument("--modulo-afectado", default="")
    parser.add_argument("--regla-correccion", default="")
    parser.add_argument("--mejora-codigo", default="")
    parser.add_argument("--accion-parche", default="update")
    args = parser.parse_args()

    registros = cargar_registros()
    if not args.resumen:
        if not args.categoria or not args.pagina:
            parser.error("Indica --categoria y --pagina (o usa --resumen).")
        entry = {
            "fecha": datetime.now(timezone.utc).isoformat(),
            "categoria": args.categoria,
            "serie": args.serie,
            "pagina": args.pagina,
            "unidad": args.unidad,
            "bbox": args.bbox,
            "ocr_local": args.ocr_local,
            "correccion_ia": args.correccion_ia,
            "causa_probable": args.causa_probable,
            "modulo_afectado": args.modulo_afectado or MODULOS_POR_CATEGORIA.get(args.categoria, ""),
            "regla_correccion": args.regla_correccion,
            "mejora_codigo": args.mejora_codigo,
            "accion_parche": args.accion_parche,
        }
        REF_DIR.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        registros.append(entry)

    regenerar_markdown(registros)
    print(json.dumps({"registrados": len(registros), "markdown": str(MD_PATH)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
