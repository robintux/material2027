#!/usr/bin/env python3
"""Prepara una presentación NO descargable: guarda imágenes y texto, nunca el PDF.

Uso:  python preparar.py /ruta/fuera/del/repo/charla.pdf nombre-corto [--sin-texto]
"""
import sys
from pathlib import Path
from build import ROOT, render, run

pdf, name = Path(sys.argv[1]), sys.argv[2]
folder = ROOT / "decks" / name
folder.mkdir()
render(pdf, folder)
if "--sin-texto" not in sys.argv:
    (folder / "texto.txt").write_text(
        run("pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"), encoding="utf-8")
print(f"Creado {folder}. Añade decks/{name}.yml y haz commit (sin el PDF).")
