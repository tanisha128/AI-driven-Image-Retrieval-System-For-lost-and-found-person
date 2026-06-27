# API Quick Reference Card

## 🚀 Quick Access
- **Interactive Tester**: Navigate to `/api-reference` in the frontend
- **API Client**: `frontend/src/app/utils/api.ts`
- **Admin Sidebar**: Click "API Reference" menu item

## 📦 Import & Use

```typescript
import * as api from './utils/api';

// Examples:
const stats = await api.fetchDashboardStats();
const matches = await api.fetchMatches('pending');
const persons = await api.fetchPersons({ status: 'open', limit: 20 });
const health = await api.checkHealth();
```

## 🔥 Most Common Endpoints

| Function | HTTP | Purpose |
|----------|------|---------|
| `fetchDashboardStats()` | GET | Dashboard overview |
| `fetchMatches(status?, limit?, offset?)` | GET | List matches |
| `reportMissingPerson(formData)` | POST | Pipeline A |
| `reportFoundPerson(formData)` | POST | Pipeline B |
| `fetchPersons(opts)` | GET | List persons |
| `fetchPersonDetail(id)` | GET | Person details |
| `confirmMatch(id)` | PUT | Confirm match |
| `rejectMatch(id)` | PUT | Reject match |

## 📋 All 40+ Endpoints Available

### Frontend API (7 endpoints)
- Dashboard stats, matches CRUD, pipelines A/B/C

### Postgres API (8 endpoints)  
- Persons CRUD, locations, scars/marks, match results

### LFW Search (4 endpoints)
- Face search, stats, person listing

### System (3 endpoints)
- Health check, multipart/base64 upload

### Face Detection (2 endpoints)
- YuNet multipart/base64

### Face Recognition (2 endpoints)
- SFace multipart/base64

### Milvus (2 endpoints)
- Ping, initialize

### Cases (3 endpoints)
- Store, search, info

## 💡 Response Format

All functions return:
```typescript
interface ApiResponse<T> {
  success: boolean;    // true if OK
  message: string;     // human message
  data: T;            // actual data
  errors: string[];   // error array
}
```

## 🎯 File Upload Pattern

```typescript
const formData = new FormData();
formData.append('file', imageFile);
formData.append('full_name', 'John Doe');

const response = await api.reportMissingPerson(formData);
```

## 📝 JSON Body Pattern

```typescript
const response = await api.createPerson({
  record_type: 'missing',
  full_name: 'Jane Smith',
  reported_age: 28,
});
```

## ✅ Error Handling

```typescript
const response = await api.fetchPersons();

if (response.success) {
  // Use response.data
  console.log(response.data.persons);
} else {
  // Handle error
  console.error(response.message);
  response.errors.forEach(err => console.error(err));
}
```

## 🧪 Testing

1. Go to `/api-reference` in browser
2. Select file for upload-based endpoints
3. Click "Test" button on any endpoint
4. View live request/response
5. Copy response JSON

## 📱 Routes Added

```typescript
/api-reference     → API Reference (NEW)
/dev-test          → Dev Test Panel
/admin             → Admin Dashboard  
/cases             → Cases List
/cases/:id         → Case Details
/matches/:id       → Match Review
/landing           → Landing Page
/mobile-sighting   → Mobile Sighting
/report-sighting   → Report Sighting
```

## 🔗 Navigation

**Admin Sidebar** now includes:
- Overview
- Cases  
- Sightings
- Matches
- Dev Test Panel
- **API Reference** ← NEW
- Settings

---

**Status**: ✅ All 40+ endpoints accessible  
**Version**: 2.1.0  
**Last Update**: May 7, 2026
