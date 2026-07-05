# NOVA - AI-Powered E-Commerce Platform

<p align="center">
  <img src="https://img.shields.io/badge/version-1.0.0-blue" alt="Version">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
  <img src="https://img.shields.io/badge/python-3.12%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/node-20%2B-green" alt="Node">
</p>

A production-ready, AI-powered e-commerce platform built with FastAPI and Next.js, featuring enterprise-grade scalability, security, and performance.

## Architecture

```
NOVA/
├── backend/          # FastAPI Python backend
├── frontend/         # Next.js TypeScript frontend
├── kubernetes/       # Kubernetes manifests
├── nginx/            # Nginx configuration
├── monitoring/       # Prometheus/Grafana config
├── .github/          # CI/CD workflows
├── docker-compose.yml
└── README.md
```

## Tech Stack

### Backend
- **Framework**: FastAPI 0.115 (Python 3.12)
- **Database**: PostgreSQL 16 with SQLAlchemy 2.0 (async)
- **Cache**: Redis 7
- **Search**: Elasticsearch 8
- **ORM**: SQLAlchemy 2.0 + Alembic
- **Auth**: JWT, OAuth2 (Google, GitHub, Facebook), MFA (TOTP)
- **Tasks**: Celery 5.4 with Redis broker
- **AI**: OpenAI GPT-4o integration
- **Storage**: MinIO (S3-compatible)
- **API**: REST + GraphQL (Strawberry)

### Frontend
- **Framework**: Next.js 14 (React 18)
- **Language**: TypeScript 5
- **Styling**: Tailwind CSS 3
- **State**: Zustand
- **Forms**: React Hook Form + Zod
- **Animation**: Framer Motion
- **Charts**: Recharts
- **UI**: Radix UI primitives + Lucide icons

### Infrastructure
- **Containers**: Docker + Docker Compose
- **Orchestration**: Kubernetes
- **CI/CD**: GitHub Actions
- **Monitoring**: Prometheus + Grafana
- **Reverse Proxy**: Nginx
- **CDN**: Cloudflare-ready

## Features

### Core E-Commerce
- Product catalog with categories, brands, variants
- Shopping cart with coupons and discounts
- Order management with status tracking
- Secure payment processing (Stripe, PayPal, Flutterwave, Paystack)
- User reviews and ratings
- Wishlist management
- Real-time inventory tracking
- Shipping integration

### AI-Powered
- Personalized product recommendations
- AI chatbot assistant
- Smart search with autocomplete
- Product description generation
- Review summarization
- Fraud detection
- Demand prediction
- Price optimization

### Enterprise Security
- JWT + refresh token authentication
- OAuth2 social login
- Multi-factor authentication (TOTP)
- Email verification
- Password reset flow
- Role-based access control (RBAC)
- Rate limiting
- SQL injection prevention
- XSS/CSRF protection
- CSP headers
- Activity audit logs
- Session management
- Device tracking

### Admin Dashboard
- Real-time analytics and metrics
- Revenue charts and reporting
- Product management
- User management
- Order management
- Coupon and discount management
- Review moderation
- Inventory alerts
- Customer segmentation

## Quick Start

### Prerequisites
- Python 3.12+
- Node.js 20+
- PostgreSQL 16
- Redis 7

### 1. Clone and Setup

```bash
git clone https://github.com/yourusername/nova.git
cd nova
cp .env.example .env
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 4. Docker Setup (Alternative)

```bash
docker-compose up -d
```

Visit:
- Frontend: http://localhost:3000
- API Docs: http://localhost:8000/docs
- Redoc: http://localhost:8000/redoc
- GraphQL: http://localhost:8000/graphql
- Grafana: http://localhost:3001

## API Documentation

### REST API Endpoints

#### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login |
| POST | `/api/v1/auth/logout` | Logout |
| POST | `/api/v1/auth/refresh` | Refresh tokens |
| POST | `/api/v1/auth/verify-email` | Verify email |
| POST | `/api/v1/auth/forgot-password` | Request password reset |
| POST | `/api/v1/auth/reset-password` | Reset password |
| POST | `/api/v1/auth/mfa/setup` | Setup MFA |
| POST | `/api/v1/auth/mfa/verify` | Verify MFA |
| GET | `/api/v1/auth/sessions` | List sessions |
| GET | `/api/v1/auth/login-history` | Login history |

#### Products
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/products` | List products |
| GET | `/api/v1/products/{slug}` | Get product |
| POST | `/api/v1/products` | Create product (admin) |
| PUT | `/api/v1/products/{id}` | Update product (admin) |
| DELETE | `/api/v1/products/{id}` | Delete product (admin) |
| GET | `/api/v1/products/{slug}/related` | Related products |

#### Categories
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/categories` | List categories (tree) |
| GET | `/api/v1/categories/{slug}` | Get category |
| POST | `/api/v1/categories` | Create category (admin) |
| PUT | `/api/v1/categories/{id}` | Update category (admin) |
| DELETE | `/api/v1/categories/{id}` | Delete category (admin) |

#### Cart
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/cart` | Get cart |
| POST | `/api/v1/cart/items` | Add to cart |
| PUT | `/api/v1/cart/items/{id}` | Update item |
| DELETE | `/api/v1/cart/items/{id}` | Remove item |
| DELETE | `/api/v1/cart` | Clear cart |

#### Orders
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/orders` | List orders |
| POST | `/api/v1/orders` | Create order |
| GET | `/api/v1/orders/{id}` | Get order |
| PUT | `/api/v1/orders/{id}/cancel` | Cancel order |

#### Payments
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/payments/create-intent` | Create payment |
| POST | `/api/v1/payments/confirm` | Confirm payment |
| GET | `/api/v1/payments/methods` | List payment methods |
| POST | `/api/v1/payments/refund` | Refund payment |

#### Reviews
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/reviews/product/{id}` | Product reviews |
| POST | `/api/v1/reviews` | Create review |
| PUT | `/api/v1/reviews/{id}` | Update review |
| DELETE | `/api/v1/reviews/{id}` | Delete review |

#### Admin
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/admin/dashboard/stats` | Dashboard stats |
| GET | `/api/v1/admin/dashboard/revenue` | Revenue chart |
| GET | `/api/v1/admin/dashboard/orders-summary` | Orders summary |
| GET | `/api/v1/admin/dashboard/top-products` | Top products |
| GET | `/api/v1/admin/analytics/sales` | Sales analytics |
| GET | `/api/v1/admin/analytics/inventory` | Inventory analytics |

### GraphQL API
```graphql
query {
  products(page: 1, pageSize: 10) {
    id
    name
    price
    images { url }
  }
  product(slug: "product-slug") {
    name
    description
    reviews { rating content }
  }
}
```

## Deployment

### Kubernetes
```bash
kubectl apply -f kubernetes/
kubectl apply -f kubernetes/postgres-statefulset.yml
kubectl apply -f kubernetes/backend-deployment.yml
kubectl apply -f kubernetes/frontend-deployment.yml
```

### Cloud Providers
- **AWS**: ECS/EKS with RDS PostgreSQL, ElastiCache Redis
- **GCP**: Cloud Run/GKE with Cloud SQL, Memorystore
- **Azure**: AKS with Azure Database, Cache for Redis
- **DigitalOcean**: App Platform with Managed DB
- **Render**: Web Services with PostgreSQL
- **Railway**: Direct deployment from GitHub
- **Vercel**: Frontend deployment

### Environment Variables
See `.env.example` for all configuration options.

## Testing

```bash
# Backend tests
cd backend && pytest tests/ -v

# Frontend tests
cd frontend && npm test

# E2E tests
cd frontend && npx playwright test

# Load tests (using locust)
locust -f tests/locustfile.py
```

## License

MIT License - see LICENSE file.

## Support

- Documentation: `/docs` (when running)
- Issues: GitHub Issues
- Contact: support@nova.com
