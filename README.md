`# MessMate - Food Delivery App for Students

## Description
MessMate is a modular Django-based platform that connects students with nearby messes and restaurants for affordable and fast food delivery.

## Tech Stack
- Python
- Django
- SQLite
- Bootstrap 5

## Setup Instructions
1. Clone the repository
2. Create a virtual environment
3. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```
4. Run migrations
   ```bash
   python manage.py migrate
   ```
5. Create a superuser
   ```bash
   python manage.py createsuperuser
   ```
6. Start the development server
   ```bash
   python manage.py runserver
   ```

## Project Structure (Apps)
- accounts: Authentication and user roles
- restaurants: Restaurant and menu management
- orders: Cart and order lifecycle
- payments: Wallet and payments
- reviews: Ratings and reviews

## Development Phases
1. Phase 1 - Project Setup (current)
2. Phase 2 - Accounts and Auth
3. Phase 3 - Restaurants and Menu
4. Phase 4 - Cart and Orders
5. Phase 5 - Payments and Wallet
6. Phase 6 - Delivery Workflow
7. Phase 7 - Reviews and Ratings
8. Phase 8 - Polishing and Deployment

## Contributing
- Use feature branches
- Add tests for new functionality
- Follow Django best practices

## License
MIT

## Phase 8: Admin Dashboard & Final Polish
- Custom admin analytics dashboard with comprehensive statistics
- Email notifications for order status updates
- Custom error pages (404, 500, 403, 400) with user-friendly messages
- Enhanced security (input sanitization, security headers, CSRF protection)
- UI/UX polish (loading states, animations, responsive design improvements)
- Form validation enhancements
- Accessibility improvements (ARIA, keyboard navigation, screen reader support)

### Current Phase
- Current Phase: Phase 8 - Complete 
- Status: MVP Ready for Deployment

## Deployment

### Local Development
1. Clone: `git clone <repo-url>`
2. Create venv: `python -m venv venv`
3. Activate venv: `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Linux/Mac)
4. Install deps: `pip install -r requirements.txt`
5. Migrate: `python manage.py makemigrations && python manage.py migrate`
6. Create superuser: `python manage.py createsuperuser`
7. Collect static: `python manage.py collectstatic`
8. Run: `python manage.py runserver`
9. Access app: http://localhost:8000
10. Admin: http://localhost:8000/admin
11. Analytics: http://localhost:8000/admin/analytics

### Production Deployment (overview)
- Set environment variables (SECRET_KEY, DATABASE_URL, EMAIL_HOST, etc.)
- Update settings for production (DEBUG=False, ALLOWED_HOSTS, SECURE_*)
- Database: PostgreSQL recommended
- Static files: WhiteNoise/CDN
- Media storage: S3 or server path
- Email: SMTP (SendGrid/Mailgun/Gmail)
- Web server: Gunicorn + Nginx (see deployment/)
- Process manager: systemd
- SSL: Let's Encrypt
- Logging/Monitoring: configure Django LOGGING and Sentry (optional)
- Run: `python manage.py check --deploy`

## Features
- User Management: Registration, login, roles (Student, Restaurant Owner, Delivery Personnel, Admin)
- Restaurant Management: CRUD, menu management, opening hours, ratings
- Order Management: Cart, checkout, order placement, tracking, history
- Payment System: Wallet, add funds, transactions
- Delivery: Assignment, status updates, tracking
- Reviews: Submit, ratings (1-5 stars), owner responses
- Admin Dashboard: Analytics, stats, management
- Email Notifications: Order status updates
- Security: CSRF, XSS protection, input sanitization, RBAC
- Responsive UI: Bootstrap 5 and modern UX

## Technology Stack
- Backend: Python 3.x, Django 5.0.x
- Database: SQLite (dev), PostgreSQL (prod)
- Frontend: HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3.2
- Auth: Django Auth with custom User model
- Payments: Custom wallet
- Email: Django email framework (console dev, SMTP prod)
- Images: Pillow

## Contributing
1. Fork repository
2. Create feature branch
3. Make changes and add tests
4. Run tests: `python manage.py test`
5. Submit pull request

## Contact
- Maintainer: MessMate Team
- Support: support@messmate.local
- Issues: GitHub issue tracker
