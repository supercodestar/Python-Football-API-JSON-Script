# ValueShots Backend (football-data.org)

Simple FastAPI backend that exposes a single endpoint:

  GET /shots?match_id=XXXXX

It uses the football-data.org API and returns last-5 shots averages
for the home and away teams of the given match id.

## Setup

1. Create a virtualenv and install dependencies

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Copy the env template and set your key:

   ```powershell
   copy .env.example .env
   notepad .env  # pegá tu token de football-data.org en API_FOOTBALL_KEY
   ```

3. Run locally:

   ```powershell
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

4. Test:

   - http://localhost:8000/health
   - http://localhost:8000/shots?match_id=1035050

## Frontend

- `frontend/ValueShots_DIAMANTE_FINAL.html` ahora puede cargar los promedios directo desde el backend. Ingresa un `match_id` y presiona **Cargar del backend**.
- El archivo `frontend/app-config.js` define `window.APP_CONFIG.apiBaseUrl`. Por defecto usa el mismo origen (o `http://localhost:8000`). Cambia ese valor cuando publiques el backend en otra URL (por ejemplo `https://valueshots-backend.onrender.com`).
- El botón **Analizar tiros** sigue usando los campos editables para calcular el pick; puedes ajustar línea y cuotas después de importar los promedios.

## Render deployment (example)

Create a free Render Web Service with the following settings:

- Build command:

  pip install -r requirements.txt

- Start command:

  uvicorn app.main:app --host 0.0.0.0 --port 10000

- Environment variable:

  API_FOOTBALL_KEY=your_real_api_key_here

### Optional static frontend on Render

The repo incluye `render.yaml` con dos servicios:

- `valueshots-backend`: servicio web Python (free tier) que monta la API en `/shots`.
- `valueshots-frontend`: sitio estático (free tier) que sirve la carpeta `frontend/`.

Pasos rápidos:

1. Sube el repo a GitHub.
2. En Render → **New +** → **Blueprint**, apunta al repo y selecciona `render.yaml`.
3. Añade el valor real de `API_FOOTBALL_KEY` en la sección de env vars del servicio backend.
4. Una vez desplegado, edita `frontend/app-config.js` en la rama principal (o crea un override) para que `apiBaseUrl` apunte al dominio del backend (p. ej. `https://valueshots-backend.onrender.com`).

Render habilita automáticamente HTTPS. El frontend podrá consumir el backend gracias al middleware CORS habilitado en `app/main.py`.

