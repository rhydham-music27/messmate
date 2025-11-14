# Testing Strategy

## Testing Types
- Unit Tests: models, forms, utilities
- Integration Tests: end-to-end flows (order placement, review submission)
- Functional Tests: user interactions, navigation
- Security Tests: auth, authorization, CSRF, XSS, SQL injection
- Performance Tests: page load, DB query counts

## Running Tests
- Run all tests: `python manage.py test`
- Run specific app: `python manage.py test accounts`
- Run specific test: `python manage.py test accounts.tests.TestUserModel`
- Coverage: `coverage run --source='.' manage.py test && coverage report`
- Verbose: `python manage.py test --verbosity=2`

## Coverage Goals
- Models: 90%+
- Forms: 85%+
- Views: 80%+
- Utilities: 95%+

## Fixtures
- users.json, restaurants.json, orders.json, reviews.json
- Load: `python manage.py loaddata users.json`

## Manual Checklist
- Registration/Login/Logout
- Role-based access controls
- Menu CRUD and uploads
- Cart add/update/remove
- Checkout: wallet and cash
- Order status updates and tracking
- Wallet add funds, transaction history
- Reviews create/edit/delete, owner response
- Admin analytics and links
- Email notifications on order status changes
- Error pages (400/403/404/500)
- Mobile responsiveness and accessibility

## CI Recommendations
- Run tests and coverage on each push (GitHub Actions)
- Linting (flake8, black, pylint)
- Security checks (bandit, safety)
- Deploy to staging on success
