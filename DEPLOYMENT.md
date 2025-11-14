# Deployment Guide for MessMate

## Prerequisites
- Python 3.11+
- PostgreSQL 14+
- Nginx (or Apache)
- Domain and SSL (Let's Encrypt)

## 1) Server Setup
- Update: `sudo apt update && sudo apt upgrade`
- Install deps: `sudo apt install python3-pip python3-venv nginx postgresql postgresql-contrib`
- Create user and app dir:
  - `sudo useradd -m -s /bin/bash messmate`
  - `sudo mkdir -p /var/www/messmate && sudo chown -R messmate:messmate /var/www/messmate`

## 2) Database
- `sudo -u postgres createdb messmate`
- `sudo -u postgres createuser messmate`
- `sudo -u postgres psql -c "ALTER USER messmate WITH PASSWORD 'secure_password';"`
- `sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE messmate TO messmate;"`

## 3) Application Setup
- Clone repo into `/var/www/messmate`
- Create venv: `python3 -m venv /var/www/messmate/venv`
- Activate: `source /var/www/messmate/venv/bin/activate`
- Install: `pip install -r requirements.txt`
- Configure env (.env): SECRET_KEY, DEBUG, ALLOWED_HOSTS, DATABASE_URL, EMAIL_*, etc.
- Migrate: `python manage.py migrate`
- Superuser: `python manage.py createsuperuser`
- Collect static: `python manage.py collectstatic --noinput`
- Test run: `python manage.py runserver 0.0.0.0:8000`

## 4) Gunicorn
- Install: `pip install gunicorn`
- Config: see `deployment/gunicorn.conf.py`
- Test: `gunicorn messmate.wsgi:application --config deployment/gunicorn.conf.py`
- Create a systemd service (example):
```
[Unit]
Description=MessMate Gunicorn
After=network.target

[Service]
User=messmate
Group=www-data
WorkingDirectory=/var/www/messmate
Environment="PATH=/var/www/messmate/venv/bin"
ExecStart=/var/www/messmate/venv/bin/gunicorn messmate.wsgi:application --config deployment/gunicorn.conf.py
Restart=always

[Install]
WantedBy=multi-user.target
```
- `sudo systemctl daemon-reload && sudo systemctl enable messmate && sudo systemctl start messmate`

## 5) Nginx
- Example server block:
```
server {
    listen 80;
    server_name example.com www.example.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name example.com www.example.com;

    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;

    location /static/ { alias /var/www/messmate/staticfiles/; expires 30d; }
    location /media/  { alias /var/www/messmate/media/;       expires 7d; }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```
- `sudo nginx -t && sudo systemctl reload nginx`

## 6) SSL
- `sudo apt install certbot python3-certbot-nginx`
- `sudo certbot --nginx -d example.com -d www.example.com`
- `sudo certbot renew --dry-run`

## 7) Security Hardening
- `DEBUG=False`, set `ALLOWED_HOSTS`
- Enable HTTPS flags in settings
- Strong SECRET_KEY from env
- Firewall (UFW), Fail2ban
- File permissions (600 for .env)

## 8) Monitoring & Logging
- Configure Django LOGGING
- Log rotation (logrotate)
- Sentry (optional)
- Backups (cron with pg_dump)

## 9) Performance
- Gzip in Nginx
- Browser caching for static
- Redis for cache (optional)
- Optimize queries (select_related/prefetch_related)

## 10) Validation
- `python manage.py check --deploy`
- Test full app flows, error pages, emails
- Load test with `ab`/Locust
