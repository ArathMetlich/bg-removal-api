# 🚀 Guía de Despliegue

Guía completa para desplegar la API de Eliminación de Fondos en diferentes plataformas.

## 📑 Tabla de Contenidos

- [Despliegue Local](#despliegue-local)
- [Docker](#docker)
- [Render](#render)
- [Railway](#railway)
- [Google Cloud Run](#google-cloud-run)
- [AWS EC2](#aws-ec2)
- [Heroku](#heroku)
- [DigitalOcean](#digitalocean)

---

## 🏠 Despliegue Local

### Requisitos
- Python 3.11+
- 2GB RAM mínimo
- 1GB espacio en disco

### Pasos

```bash
# 1. Clonar repositorio
git clone <tu-repo>
cd background-removal-api

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables
cp .env.example .env
# Editar .env con tus valores

# 5. Ejecutar
python main_improved.py

# Acceder en: http://localhost:8000
```

---

## 🐳 Docker

### Docker Simple

```bash
# Construir
docker build -t bg-removal-api .

# Ejecutar
docker run -d \
  --name bg-removal \
  -p 8000:8000 \
  -e MAX_FILE_SIZE_MB=15 \
  -e CORS_ORIGINS="https://tuapp.com" \
  bg-removal-api

# Verificar
curl http://localhost:8000/health
```

### Docker Compose

```bash
# Iniciar
docker-compose up -d

# Logs
docker-compose logs -f

# Detener
docker-compose down

# Actualizar
docker-compose pull
docker-compose up -d --force-recreate
```

### Docker con volúmenes persistentes

```yaml
# docker-compose.yml
services:
  api:
    image: bg-removal-api
    volumes:
      - ./cache:/app/cache
      - ./logs:/app/logs
    environment:
      - CACHE_DIR=/app/cache
```

---

## ☁️ Render

[Render.com](https://render.com) - Despliegue gratuito con auto-deploy

### 1. Preparar Repositorio

Crear `render.yaml`:

```yaml
services:
  - type: web
    name: bg-removal-api
    env: docker
    plan: starter
    dockerfilePath: ./Dockerfile
    envVars:
      - key: PORT
        value: 8000
      - key: MAX_FILE_SIZE_MB
        value: 10
      - key: CORS_ORIGINS
        value: https://tu-frontend.com
    healthCheckPath: /health
```

### 2. Desplegar

1. Push a GitHub
2. Ir a [Render Dashboard](https://dashboard.render.com)
3. New → Web Service
4. Conectar repositorio
5. Render detectará `render.yaml` automáticamente
6. Deploy!

### Costos
- **Free Tier**: Incluido (con limitaciones)
- **Starter**: $7/mes
- **Standard**: $25/mes

---

## 🚂 Railway

[Railway.app](https://railway.app) - Despliegue fácil con $5 gratis

### Opción 1: CLI

```bash
# Instalar Railway CLI
npm i -g @railway/cli

# Login
railway login

# Inicializar
railway init

# Desplegar
railway up

# Agregar variables de entorno
railway variables set MAX_FILE_SIZE_MB=15
railway variables set CORS_ORIGINS="https://tuapp.com"
```

### Opción 2: GitHub

1. Push a GitHub
2. [Railway Dashboard](https://railway.app/new)
3. Deploy from GitHub repo
4. Configurar variables en Settings
5. Deploy automático en cada push

### Costos
- **Hobby**: $5 crédito gratis/mes
- Después: ~$0.000231/GB-hr

---

## ☁️ Google Cloud Run

Serverless, paga solo por uso

### 1. Preparar

```bash
# Instalar gcloud CLI
# https://cloud.google.com/sdk/docs/install

# Login
gcloud auth login

# Configurar proyecto
gcloud config set project TU-PROJECT-ID
```

### 2. Construir y Subir

```bash
# Habilitar servicios
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com

# Construir imagen
gcloud builds submit --tag gcr.io/TU-PROJECT-ID/bg-removal-api

# Desplegar
gcloud run deploy bg-removal-api \
  --image gcr.io/TU-PROJECT-ID/bg-removal-api \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --max-instances 10 \
  --set-env-vars="MAX_FILE_SIZE_MB=10,CORS_ORIGINS=https://tuapp.com"
```

### 3. Configurar Dominio (Opcional)

```bash
gcloud run domain-mappings create \
  --service bg-removal-api \
  --domain api.tudominio.com \
  --region us-central1
```

### Costos
- **Free Tier**: 2M requests/mes
- Después: $0.00002400/request

---

## 🖥️ AWS EC2

Máquina virtual tradicional

### 1. Crear Instancia

```bash
# Lanzar EC2 (Ubuntu 22.04, t3.medium)
# Security Group: Allow TCP 8000, 22

# Conectar
ssh -i tu-key.pem ubuntu@TU-IP
```

### 2. Instalar Dependencias

```bash
# Actualizar sistema
sudo apt update && sudo apt upgrade -y

# Instalar Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# Instalar Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 3. Desplegar

```bash
# Clonar repo
git clone <tu-repo>
cd background-removal-api

# Configurar .env
nano .env

# Iniciar con Docker Compose
docker-compose up -d

# Configurar auto-inicio
sudo systemctl enable docker
```

### 4. Nginx Reverse Proxy (Opcional)

```bash
# Instalar Nginx
sudo apt install nginx -y

# Configurar
sudo nano /etc/nginx/sites-available/bg-removal
```

```nginx
server {
    listen 80;
    server_name api.tudominio.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```bash
# Habilitar sitio
sudo ln -s /etc/nginx/sites-available/bg-removal /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Costos
- **t3.medium**: ~$30/mes
- **t3.small**: ~$15/mes

---

## 🟣 Heroku

Plataforma clásica (ya no tiene free tier)

### 1. Preparar

```bash
# Instalar Heroku CLI
curl https://cli-assets.heroku.com/install.sh | sh

# Login
heroku login
```

### 2. Crear App

```bash
# Crear app
heroku create tu-app-name

# Agregar buildpack
heroku stack:set container

# Configurar variables
heroku config:set MAX_FILE_SIZE_MB=10
heroku config:set CORS_ORIGINS="https://tuapp.com"
```

### 3. Desplegar

```bash
# Push
git push heroku main

# Verificar
heroku logs --tail
heroku open
```

### Costos
- **Basic**: $7/mes
- **Standard**: $25/mes

---

## 🌊 DigitalOcean

Droplets y App Platform

### Opción 1: App Platform (PaaS)

```yaml
# .do/app.yaml
name: bg-removal-api
services:
  - name: api
    dockerfile_path: Dockerfile
    github:
      repo: tu-usuario/tu-repo
      branch: main
      deploy_on_push: true
    health_check:
      http_path: /health
    envs:
      - key: MAX_FILE_SIZE_MB
        value: "10"
      - key: CORS_ORIGINS
        value: "https://tuapp.com"
    instance_count: 1
    instance_size_slug: basic-xs
```

1. Push a GitHub
2. [DigitalOcean Apps](https://cloud.digitalocean.com/apps)
3. Create App from GitHub
4. Usar `app.yaml` o configurar manualmente
5. Deploy!

### Opción 2: Droplet (IaaS)

Similar a AWS EC2:

```bash
# Crear Droplet Ubuntu 22.04
# SSH y seguir pasos de AWS EC2
```

### Costos
- **App Platform Basic**: $5/mes
- **Droplet Basic**: $6/mes

---

## 🔧 Configuración Post-Despliegue

### SSL/HTTPS

#### Con Certbot (EC2, DigitalOcean Droplet)

```bash
# Instalar Certbot
sudo apt install certbot python3-certbot-nginx -y

# Obtener certificado
sudo certbot --nginx -d api.tudominio.com

# Auto-renovación
sudo certbot renew --dry-run
```

### Monitoreo

#### Uptimerobot (Gratis)

1. [UptimeRobot](https://uptimerobot.com)
2. Add Monitor → HTTP(s)
3. URL: `https://tu-api.com/health`
4. Check every 5 minutes

#### CloudWatch (AWS)

```bash
# Instalar agente
sudo apt install amazon-cloudwatch-agent -y

# Configurar logs
```

### Backups

```bash
# Cron job para backups
0 2 * * * docker-compose exec api backup.sh
```

---

## 📊 Comparación de Plataformas

| Plataforma | Costo/mes | Setup | Escalabilidad | Free Tier |
|------------|-----------|-------|---------------|-----------|
| Local | $0 | ⭐⭐ | ⭐ | ✅ |
| Docker | $0 | ⭐⭐⭐ | ⭐⭐ | ✅ |
| Render | $7+ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ✅ Limited |
| Railway | $5+ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ✅ $5 |
| Cloud Run | Variable | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ✅ Generoso |
| AWS EC2 | $15+ | ⭐⭐ | ⭐⭐⭐⭐⭐ | ✅ 12 meses |
| Heroku | $7+ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ❌ |
| DigitalOcean | $5+ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ❌ |

### Recomendaciones

**Para Desarrollo:**
- 🏆 **Local** o **Docker**

**Para Prototipo/Demo:**
- 🏆 **Render** (free tier) o **Railway** ($5 gratis)

**Para Producción Pequeña:**
- 🏆 **Render** ($7) o **Cloud Run** (serverless)

**Para Producción Grande:**
- 🏆 **Google Cloud Run** (auto-scale) o **AWS EC2** (control total)

**Para Presupuesto Ajustado:**
- 🏆 **Railway** ($5/mes) o **DigitalOcean App Platform** ($5/mes)

---

## 🆘 Troubleshooting

### Puerto en uso
```bash
# Matar proceso en puerto 8000
sudo lsof -ti:8000 | xargs kill -9
```

### Out of Memory
```bash
# Aumentar swap (Linux)
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

### Docker sin root
```bash
sudo usermod -aG docker $USER
newgrp docker
```

---

¿Necesitas ayuda? Abre un [issue](https://github.com/tu-repo/issues)!
