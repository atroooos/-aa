# Atros Stars (Webhook version for Render)

Deploy instructions:
1. Push this repository to GitHub.
2. On Render, create a new **Web Service** and connect your repo.
3. Ensure Environment Variables (if you prefer not to embed token):
   - BOT_TOKEN (optional, token is embedded in code)
   - KASPI_NUMBER (optional)
   - OWNER_ID (optional)
   - STAR_PRICE (optional)
4. Start command is set in render.yaml / Procfile: `gunicorn main:app`.
