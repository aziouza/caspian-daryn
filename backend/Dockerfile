FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FONT_DIR=/srv/fonts
WORKDIR /srv
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 appuser
COPY backend/app /srv/app
COPY assets/caspian-daryn.webp /srv/app/static/caspian-daryn.webp
COPY assets/fonts/IBM-Plex-Sans-Regular.ttf assets/fonts/IBM-Plex-Sans-Bold.ttf assets/fonts/OFL.txt /srv/fonts/
USER appuser
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
