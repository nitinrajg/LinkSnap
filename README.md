<p align="center">
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL"/>
  <img src="https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white" alt="Redis"/>
  <img src="https://img.shields.io/badge/Nginx-009639?style=for-the-badge&logo=nginx&logoColor=white" alt="Nginx"/>
</p>

<h1 align="center">🔗 LinkSnap - URL Shortener</h1>

<p align="center">
  <strong>Production-ready URL shortener with analytics, caching, and a beautiful modern UI</strong>
</p>

---

## ✨ Features

- **URL Shortening** - Transform long URLs into short, shareable links
- **Custom Aliases** - Create memorable custom short codes
- **Click Analytics** - Track clicks, creation date, and last access
- **Modern UI** - Glassmorphism design with dark theme
- **Redis Caching** - Lightning-fast redirects
- **Docker Compose** - Single command deployment

---

## 🚀 Quick Start

```bash
# Clone and start
git clone https://github.com/nitinrajg/linksnap.git
cd linksnap
docker-compose up -d --build
```

| Service | URL |
|---------|-----|
| 🌐 **Frontend** | http://localhost |
| 📚 **API Docs** | http://localhost/docs |
| 🗄️ **pgAdmin** | http://localhost:8080 |

---

## 🏗️ Architecture

```
Client → Nginx → FastAPI Backend → PostgreSQL
                      ↓
                    Redis (Cache)
                      ↓
                   Worker (Analytics)
```

---

## 📡 API Reference

### Create Short URL
```http
POST /shorten
Content-Type: application/json

{"url": "https://example.com/long-url", "custom_code": "mylink"}
```

### Redirect
```http
GET /{short_code}  →  307 Redirect
```

### Get Statistics
```http
GET /stats/{short_code}
```

### Delete URL
```http
DELETE /delete/{short_code}
```

---

## � Docker Commands

```bash
docker-compose up -d           # Start
docker-compose logs -f         # View logs
docker-compose down -v         # Stop & reset
docker-compose ps              # Check status
```

---

## 🧪 Testing

```bash
pip install pytest requests
pytest tests/test_api.py -v
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | HTML, CSS, JavaScript |
| Backend | FastAPI, SQLAlchemy, Pydantic |
| Database | PostgreSQL 16 |
| Cache | Redis 7 |
| Proxy | Nginx |
| Container | Docker, Docker Compose |

---

<p align="center">Made with ❤️</p>
