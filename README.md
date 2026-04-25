# 🛍 Lumière E-Commerce

A professional full-stack e-commerce application built with Flask, SQLite3, and vanilla JavaScript. Features a clean minimalist ivory theme with smooth animations.

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.8+ installed

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the App
```bash
python run.py
```

The app will auto-initialize the database with sample data on first run.

- **Store:** http://localhost:5000
- **Admin Panel:** http://localhost:5000/admin

---

## 🔑 Demo Credentials

| Role  | Email             | Password  |
|-------|-------------------|-----------|
| Admin | admin@shop.com    | admin123  |

Register a new user at http://localhost:5000/auth/register

---

## 📁 Project Structure

```
ecommerce/
├── run.py                    # Entry point
├── .env                      # Environment config
├── requirements.txt          # Python dependencies
│
├── app/                      # Flask application
│   ├── __init__.py           # App factory
│   ├── auth/routes.py        # Login, Register, Logout
│   ├── shop/routes.py        # Product, Cart, Orders
│   ├── admin/routes.py       # Admin CRUD
│   └── api/routes.py         # REST API endpoints
│
├── database/
│   └── models.py             # DB schema + init
│
├── templates/
│   ├── base.html             # Base layout (nav, footer, toasts)
│   ├── 404.html / 500.html   # Error pages
│   ├── auth/                 # Login, Register
│   ├── shop/                 # Index, Products, Detail, Cart, Checkout, Orders
│   └── admin/                # Dashboard, Products, Orders, Users
│
├── static/
│   ├── css/
│   │   ├── main.css          # Main stylesheet (minimalist ivory theme)
│   │   └── admin.css         # Admin panel styles
│   ├── js/
│   │   ├── main.js           # Toast, search, scroll reveal, AJAX cart
│   │   └── admin.js          # Admin sidebar, confirm dialogs
│   └── images/products/      # Product images
│
└── uploads/                  # User-uploaded product images
```

---

## ✨ Features

### User Side
- User registration & login (session-based)
- Secure password hashing (Werkzeug)
- Product listing with search & category filter
- Product detail page with related products
- Add to Cart (AJAX + fallback)
- Update / remove cart items
- Checkout with shipping details
- Order placement & history
- Order status tracking

### Admin Panel (/admin)
- Dashboard with stats (users, products, orders, revenue)
- Add / Edit / Delete products with image upload
- View all orders with status management
- View registered users
- Low stock alerts

### API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/products | List/search products |
| GET | /api/products/:id | Product detail |
| GET | /api/cart | Get user cart |
| POST | /api/cart/add | Add item to cart |
| DELETE | /api/cart/remove/:id | Remove cart item |
| GET | /api/categories | List categories |

---

## 🎨 UI/UX Features
- Ivory / soft neutral minimalist theme
- Smooth product card hover effects with overlay
- Animated hero with morphing blob
- Toast notification system
- Scroll-reveal animations
- Mobile responsive layout
- Loading button states
- Real-time cart count updates

---

## 🔧 Configuration (.env)

```env
SECRET_KEY=your-super-secret-key
DATABASE_PATH=database/ecommerce.db
UPLOAD_FOLDER=uploads
DEBUG=True
PORT=5000
```

---

## 🔒 Security
- Werkzeug password hashing (PBKDF2-SHA256)
- Flask-WTF CSRF protection (can be enabled)
- Parameterized SQL queries (injection prevention)
- Session-based authentication
- Admin role protection
- Input validation on all forms
- XSS: Jinja2 auto-escaping
