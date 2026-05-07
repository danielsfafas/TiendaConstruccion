# Ferretería Lozmar — PRD

## Original Problem Statement
Build a modern, interactive web store for a construction products store with full admin panel.
Stack: React + FastAPI + MongoDB. JWT admin auth. Brand colors taken from user-provided image:
orange `#F26522` + dark navy `#0F1419`. Spanish UI. Industrial brutalist design.

User update (Iteration 2): "Quitar todo el carrito — esto es solo publicidad/escaparate, no venta.
Hacer visible el acceso administrador. Admin debe poder gestionar datos de contacto y horarios."

## User Personas
- **Visitor / Customer**: browses catalog, filters by category/price, sees product details, contacts via WhatsApp/phone
- **Administrator**: manages products (CRUD with multi-image upload + rich text), categories (CRUD + reorder), site contact info, business hours

## Core Requirements
- Multi-category product catalog with filters (q, category, price range, in-stock, featured, sort)
- Product detail with image gallery, technical specifications, brand, SKU
- Admin login (JWT, bcrypt, idempotent seed from .env)
- Admin dashboard with KPI cards + recent products + inventory value
- Admin Products CRUD: rich text description, base64 multi-image upload, specs key/value
- Admin Categories CRUD with up/down reorder
- Admin Site Settings: business name, tagline, phone, WhatsApp, email, address, city, map URL, social, hours, about
- Public Contact page reading from settings
- Industrial brutalist UI (Oswald + IBM Plex Sans, sharp edges, hard borders, offset shadows)
- Spanish copy throughout, mobile responsive

## What's Been Implemented (2026-05-07)
- Backend: `/api/auth/login`, `/api/auth/me`, `/api/auth/logout`, `/api/categories` CRUD + reorder, `/api/products` CRUD + filters, `/api/admin/stats`, `/api/settings` GET (public) + PUT (admin)
- Backend: bcrypt password hashing, JWT 8h expiry, admin seed from `.env`, sample data seed (8 categories + 18 products), settings seed, idempotent image-URL migration (deprecated source.unsplash.com → picsum.photos)
- Frontend: Home, Catalog, Category, Product Detail, Contact, Admin Login, Admin Dashboard, Admin Products, Admin Categories, Admin Settings
- Cart REMOVED entirely; replaced with WhatsApp + phone CTAs on product cards & detail
- Header has visible orange-bordered "Admin" button
- Footer reads from settings
- 42/42 backend pytest pass; full frontend flow verified by testing agent

## Test Credentials
`admin@lozmar.com` / `lozmar2026` (also in `/app/memory/test_credentials.md`)

## Backlog (Future)
- **P1**: Replace picsum.photos placeholders with real product photography (admin upload workflow already supports base64)
- **P1**: Add brute-force lockout on login (`login_attempts` collection)
- **P2**: Email/SMS notifications when customer submits a quote inquiry
- **P2**: SEO: per-product meta tags, sitemap.xml, robots.txt
- **P2**: Product comparisons; promotional banner editor
- **P2**: Subcategory-level navigation in catalog (parent_id field already in DB)
- **P3**: Google Analytics + lead tracking
- **P3**: Multi-admin role support
