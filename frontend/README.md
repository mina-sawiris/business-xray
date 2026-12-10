# Business X-Ray dashboard (frontend)

React 19 + Vite. Three pages, switched by the URL hash:

| Page | File | Data |
|---|---|---|
| Commerce overview (`#overview`) | `src/pages/CommerceOverview.jsx` | `/api/commerce`, `/api/orders/monthly`, `/api/categories/performance` |
| Customer complaints (`#complaints`) | `src/pages/Complaints.jsx` | `/api/complaints/*` |
| Delivery analytics (`#delivery`) | `src/pages/DeliveryAnalytics.jsx` | `/api/delivery`, `/api/categories/performance`, `/api/reviews/examples` |

`src/components/AiChat.jsx` is the AI assistant panel on the Complaints and Delivery pages. It posts to `/api/chat`.

```bash
npm install
npm run dev      # http://localhost:5173, /api -> 127.0.0.1:8000, /api/chat -> 127.0.0.1:8001
npm run lint
npm run build
```
