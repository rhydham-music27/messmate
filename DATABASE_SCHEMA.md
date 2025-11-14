# MessMate Database Schema Plan

## 1. Accounts App Models

### User Model (extends AbstractUser)
- Fields: username, email, password, first_name, last_name, phone_number, role (choices: STUDENT, RESTAURANT_OWNER, DELIVERY_PERSONNEL, ADMIN), address, profile_picture, is_active, date_joined, last_login
- Relationships: OneToOne with Wallet, ForeignKey to Orders, Reviews
- Methods: get_full_name(), get_role_display()
- Meta: ordering by date_joined, indexes on email and role

## 2. Restaurants App Models

### Restaurant Model
- Fields: name, description, owner (ForeignKey to User), address, phone_number, email, image, opening_time, closing_time, is_active, average_rating (calculated), total_reviews, created_at, updated_at
- Relationships: ForeignKey to User (owner), reverse relation to MenuItem, Order, Review
- Methods: calculate_average_rating(), is_open(), get_menu_items()
- Meta: ordering by average_rating descending, indexes on owner and is_active

### MenuItem Model
- Fields: restaurant (ForeignKey to Restaurant), name, description, price, category (choices: APPETIZER, MAIN_COURSE, DESSERT, BEVERAGE, SNACK), image, is_available, is_vegetarian, preparation_time, created_at, updated_at
- Relationships: ForeignKey to Restaurant, reverse relation to OrderItem, CartItem
- Methods: get_display_price(), mark_unavailable()
- Meta: ordering by category then name, indexes on restaurant and is_available

## 3. Orders App Models

### Cart Model
- Fields: user (ForeignKey to User), created_at, updated_at
- Relationships: ForeignKey to User, reverse relation to CartItem
- Methods: get_total_price(), get_item_count(), clear_cart()
- Meta: unique constraint on user

### CartItem Model
- Fields: cart (ForeignKey to Cart), menu_item (ForeignKey to MenuItem), quantity, added_at
- Relationships: ForeignKey to Cart and MenuItem
- Methods: get_subtotal(), update_quantity()
- Meta: unique constraint on cart and menu_item combination

### Order Model
- Fields: order_number (unique), customer (ForeignKey to User), restaurant (ForeignKey to Restaurant), status (choices: PLACED, PREPARING, READY, OUT_FOR_DELIVERY, DELIVERED, CANCELLED), delivery_address, delivery_personnel (ForeignKey to User, nullable), payment_method (choices: CASH, WALLET), total_amount, delivery_fee, tax_amount, discount_amount, special_instructions, placed_at, updated_at, delivered_at
- Relationships: ForeignKey to User (customer and delivery_personnel), Restaurant, Payment, reverse relation to OrderItem
- Methods: generate_order_number(), calculate_total(), update_status(), can_cancel(), get_status_display()
- Meta: ordering by placed_at descending, indexes on customer, restaurant, status, order_number

### OrderItem Model
- Fields: order (ForeignKey to Order), menu_item (ForeignKey to MenuItem), quantity, price_at_purchase, subtotal
- Relationships: ForeignKey to Order and MenuItem
- Methods: calculate_subtotal()
- Meta: no specific ordering

## 4. Payments App Models

### Wallet Model
- Fields: user (OneToOneField to User), balance, created_at, updated_at
- Relationships: OneToOne with User, reverse relation to Payment
- Methods: add_funds(amount), deduct_funds(amount), get_balance(), has_sufficient_balance(amount)
- Meta: unique constraint on user

### Payment Model
- Fields: transaction_id (unique), order (ForeignKey to Order), wallet (ForeignKey to Wallet, nullable), payment_method (choices: CASH, WALLET), amount, status (choices: PENDING, COMPLETED, FAILED, REFUNDED), payment_type (choices: ORDER_PAYMENT, WALLET_TOPUP, REFUND), created_at, completed_at
- Relationships: ForeignKey to Order and Wallet
- Methods: generate_transaction_id(), mark_completed(), mark_failed(), process_refund()
- Meta: ordering by created_at descending, indexes on order, wallet, status, transaction_id

## 5. Reviews App Models

### Review Model
- Fields: order (OneToOneField to Order), restaurant (ForeignKey to Restaurant), customer (ForeignKey to User), rating (IntegerField, choices 1-5), comment, owner_response (nullable), created_at, updated_at, responded_at
- Relationships: OneToOne with Order, ForeignKey to Restaurant and User
- Methods: can_edit(), add_owner_response(response)
- Meta: ordering by created_at descending, indexes on restaurant, customer, rating, unique constraint on order

## Relationships Summary
- User → Wallet (OneToOne)
- User → Restaurant (OneToMany as owner)
- User → Order (OneToMany as customer)
- User → Order (OneToMany as delivery_personnel)
- User → Review (OneToMany)
- Restaurant → MenuItem (OneToMany)
- Restaurant → Order (OneToMany)
- Restaurant → Review (OneToMany)
- MenuItem → OrderItem (OneToMany)
- MenuItem → CartItem (OneToMany)
- Cart → CartItem (OneToMany)
- Order → OrderItem (OneToMany)
- Order → Payment (OneToOne)
- Order → Review (OneToOne)
- Wallet → Payment (OneToMany)

## Database Indexes Strategy
- Primary indexes on all foreign keys (automatic)
- Composite indexes on frequently queried combinations (user+status, restaurant+is_available)
- Unique constraints on business logic fields (order_number, transaction_id, user wallet)

## Data Integrity Considerations
- Cascade deletes for dependent records (OrderItem when Order deleted)
- Protect deletes for critical references (User cannot be deleted if has orders)
- Default values for status fields
- Validation in model clean() methods
- Database-level constraints for business rules
