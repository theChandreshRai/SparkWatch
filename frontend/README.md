# SparkWatch Frontend

Smart electricity and water monitoring for campus buildings — *"See every unit. Save every drop."*

## Getting Started

Run the following commands inside the `frontend/` directory:

```bash
npm install
npm run dev
```

Then open the local URL printed by Vite (usually `http://localhost:5173`).

Sign in with a backend account after starting PostgreSQL and the FastAPI server. Login, buildings, readings, dashboard totals, and usage charts use the backend API. Alerts remain a later integration step.

## Folder Structure

```text
frontend/
├── index.html
├── package.json
├── tailwind.config.js
├── vite.config.js
└── src/
    ├── components/   # Reusable UI pieces (Logo, StatCard, UsageChart, badges)
    ├── context/      # Auth / app React Context
    ├── layouts/      # AppLayout, Sidebar, Navbar
    ├── mocks/        # Mock JSON/JS data matching backend database shapes
    ├── pages/        # Route pages (Dashboard, Readings, Buildings, Alerts, Login)
    ├── services/     # dataSource.js — single adapter swapped when backend API is ready
    └── utils/        # Timezone formatting (Asia/Kolkata) and small helpers
```
