# Google Maps Scraper

Scraper de Google Maps que lee URLs de búsqueda desde una hoja de Google Sheets, extrae los resultados usando SerpAPI y los guarda automáticamente en otra hoja.

## ¿Qué hace?

1. Lee URLs de Google Maps de la hoja **"Add your search url here"**
2. Para cada URL extrae el keyword y las coordenadas geográficas
3. Consulta SerpAPI paginando todos los resultados
4. Guarda los negocios encontrados en la hoja **"Results"** (sin duplicados)
5. Marca cada búsqueda como ✅ o ❌ según el resultado

## Requisitos

- Python 3.10+
- Cuenta en [SerpAPI](https://serpapi.com) (tiene plan gratuito)
- Google Service Account con acceso a Google Sheets

---

## Configuración paso a paso

### 1. Clonar el repositorio

```bash
git clone <url-del-repo>
cd scrapper
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar las variables de entorno

Copiá el archivo de ejemplo y completá tus valores:

```bash
cp .env.example .env
```

Editá `.env`:

```
SERPAPI_KEY=tu_api_key_de_serpapi
SPREADSHEET_URL=https://docs.google.com/spreadsheets/d/TU_ID/edit
```

### 4. Configurar Google Service Account

1. Entrá a [Google Cloud Console](https://console.cloud.google.com)
2. Creá un proyecto (o usá uno existente)
3. Habilitá las APIs: **Google Sheets API** y **Google Drive API**
4. Creá una **Service Account**: IAM y administración → Cuentas de servicio → Crear
5. Generá una clave JSON: en la service account → Claves → Agregar clave → JSON
6. Guardá ese archivo como `credentials.json` en la raíz del proyecto

### 5. Configurar la hoja de Google Sheets

Descargá la plantilla incluida en el repositorio (`scrapper-template.xlsx`) y subila a Google Drive como Google Sheets, o creá una Spreadsheet manualmente con dos hojas:

**Hoja 1 — `Add your search url here`**

Pegá URLs de búsqueda de Google Maps en la columna URL y dejá Status vacío.

![Add your search url here](fotos/pagina-add-your-search-url-here.png)

**Hoja 2 — `Results`**

Dejala vacía, el script la completa automáticamente.

![Results](fotos/pagina-results.png)

Luego **compartí la hoja** con el email de tu Service Account (el que figura en `credentials.json` como `client_email`), con permiso de editor.

---

## Uso

```bash
python scrapper.py
```

El script procesa todas las filas de la hoja de búsqueda que tengan el campo **Status** vacío.

---

## Estructura del proyecto

```
scrapper/
├── scrapper.py              # Script principal
├── scrapper-template.xlsx   # Plantilla de Google Sheets
├── requirements.txt         # Dependencias
├── .env.example             # Plantilla de variables de entorno
├── fotos/                   # Capturas de pantalla
```
