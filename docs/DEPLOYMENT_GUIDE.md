# Production Deployment Guide

1. **MySQL 8.0**: Run `docs/mysql_setup.sql`, configure `backend/.env` with `DB_ENGINE=mysql`, and execute `python manage.py migrate` + `python manage.py seed_platform`.
2. **Backend & Workers**: Serve Django WSGI/ASGI behind Nginx, and start Celery worker (`celery -A config worker -l info`) with Redis.
3. **Frontend**: Build static assets (`npm run build` in `frontend/`) and serve `frontend/dist/`.
