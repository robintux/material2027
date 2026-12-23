# Mis presentaciones (alternativa a Speaker Deck en GitHub Pages)

## Publicar
1. Crea un repositorio **público** en GitHub y sube todo este contenido (incluida la carpeta `.github`).
2. En *Settings > Pages > Build and deployment > Source* elige **GitHub Actions**.
3. Edita `config.yml` (autor y URL final).
4. Cada *push* a `main` reconstruye el sitio.

```bash
git init -b main && git add . && git commit -m "Primer despliegue"
git remote add origin https://github.com/USUARIO/REPO.git
git push -u origin main
```

## Subir una presentación
Copia `mi-charla.pdf` en `decks/` y, si quieres, un `mi-charla.yml` con el mismo nombre
(mira `decks/ejemplo.yml`). También puedes hacerlo desde la web: *Add file > Upload files*
(la subida web admite hasta 25 MiB por archivo; con git, hasta 100 MiB).

## Probar en tu computadora
Requiere Python 3, PyYAML, Markdown y Poppler (`pdftoppm`, `pdftotext`).

```bash
pip install pyyaml==6.0.5 markdown==3.11.4
python build.py
python -m http.server -d _site 8000
```

## Presentaciones no descargables
Con `download: false` el PDF sigue visible en el repositorio público. Para no publicarlo,
usa `python preparar.py ruta/charla.pdf nombre-corto` (el PDF debe estar fuera del repositorio)
y crea `decks/nombre-corto.yml`.
