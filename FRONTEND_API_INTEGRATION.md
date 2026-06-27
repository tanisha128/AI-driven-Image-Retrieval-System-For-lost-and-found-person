# Frontend API Integration - Complete Reference

## Overview
All API endpoints from Hope in Pixels v2.1.0 are now fully accessible through the frontend application.

## Location
- **API Client**: `frontend/src/app/utils/api.ts`
- **Interactive Reference**: `frontend/src/app/screens/ApiReference.tsx`
- **Access Route**: Navigate to `/api-reference` or use the Admin Sidebar

## Available API Categories

### 1. Frontend API (Dashboard & Matches)

#### Dashboard
- **GET** `/api/dashboard/stats` - `fetchDashboardStats()`
  - Get overview statistics including persons, matches, and vector DB info

#### Matches Management
- **GET** `/api/matches` - `fetchMatches(status?, limit?, offset?)`
  - List all case matches with optional filtering
- **PUT** `/api/matches/{match_id}/confirm` - `confirmMatch(matchId)`
  - Confirm a potential match
- **PUT** `/api/matches/{match_id}/reject` - `rejectMatch(matchId)`
  - Reject a potential match

#### Pipeline Operations
- **POST** `/api/missing/report` - `reportMissingPerson(formData)`
  - Pipeline A: Store missing person with facial embedding
- **POST** `/api/found/report` - `reportFoundPerson(formData)`
  - Pipeline B: Report found person and search against stored cases
- **POST** `/api/match/run` - `runMatching(formData)`
  - Pipeline B + C: Full matching with composite scoring

---

### 2. Postgres API (Database Operations)

#### Person Records
- **GET** `/api/postgres/persons` - `fetchPersons(opts?)`
  - List all persons with filters (record_type, status, search, pagination)
- **POST** `/api/postgres/persons` - `createPerson(data)`
  - Create new person record
- **GET** `/api/postgres/persons/{person_id}` - `fetchPersonDetail(personId)`
  - Get detailed person information
- **PATCH** `/api/postgres/persons/{person_id}/status` - `updatePersonStatus(personId, newStatus)`
  - Update person status (open/matched/closed)

#### Location Management
- **POST** `/api/postgres/locations` - `createLocation(data)`
  - Add location information to a person record
  - Types: last_seen, reported_location, sighting_location

#### Identifying Marks
- **POST** `/api/postgres/scars-marks` - `createScarMark(data)`
  - Add scars or identifying marks to a person record

#### Match Results
- **POST** `/api/postgres/match-results` - `createMatchResult(data)`
  - Manually create a match result record

---

### 3. LFW Face Search (Labeled Faces in the Wild Dataset)

- **POST** `/api/lfw/search` - `searchLFWFaces(formData)`
  - Search for similar faces in the LFW dataset
- **GET** `/api/lfw/stats` - `fetchLFWStats()`
  - Get LFW collection statistics
- **GET** `/api/lfw/persons` - `fetchLFWPersons(limit?, offset?)`
  - List all persons in the LFW dataset
- **GET** `/api/lfw/persons/{person_id}` - `fetchLFWPersonDetail(personId)`
  - Get detailed information about a person in LFW dataset

---

### 4. System & Utilities

#### Health Check
- **GET** `/health` - `checkHealth()`
  - Check API health status

#### File Upload
- **POST** `/upload/multipart` - `uploadMultipart(formData)`
  - Upload file using multipart form data
- **POST** `/upload/base64` - `uploadBase64(data)`
  - Upload file using base64 encoding

---

### 5. Face Detection (YuNet Model)

- **POST** `/face-detection/yunet` - `detectFacesMultipart(formData)`
  - Detect faces in image using multipart upload
  - Returns: bbox, confidence, landmarks
- **POST** `/face-detection/yunet/base64` - `detectFacesBase64(data)`
  - Detect faces using base64 encoded image

---

### 6. Face Recognition (SFace Model)

- **POST** `/face-recognition/sface` - `recognizeFaceMultipart(formData)`
  - Extract face embeddings using multipart upload
  - Returns: embedding vector, dimension, bbox
- **POST** `/face-recognition/sface/base64` - `recognizeFaceBase64(data)`
  - Extract embeddings from base64 encoded image

---

### 7. Milvus Vector Database

- **GET** `/milvus/ping` - `pingMilvus()`
  - Check Milvus connection status
- **POST** `/milvus/init` - `initMilvus()`
  - Initialize Milvus collection

---

### 8. Cases API (Legacy/Direct Vector Store)

- **POST** `/cases/store` - `storeCaseMultipart(formData)`
  - Store missing person case with embedding
- **POST** `/cases/search` - `searchCasesMultipart(formData)`
  - Search for matching cases using sighting image
- **GET** `/cases/info` - `fetchCasesInfo()`
  - Get database information (total cases, collection name, backend)

---

## TypeScript Interfaces

All API functions are fully typed with TypeScript interfaces. Key types include:

```typescript
// Response wrapper
interface ApiResponse<T> {
  success: boolean;
  message: string;
  data: T;
  errors: string[];
}

// Domain types
interface DashboardStats { ... }
interface Match { ... }
interface PersonDetail { ... }
interface PersonLocation { ... }
interface LFWSearchResult { ... }
interface FaceDetectionResult { ... }
interface FaceRecognitionResult { ... }
interface MilvusStatus { ... }
interface CaseStoreResult { ... }
// ... and many more
```

## Usage Examples

### Basic GET Request
```typescript
import { fetchDashboardStats } from '../utils/api';

const response = await fetchDashboardStats();
if (response.success) {
  console.log(response.data.persons.total_missing);
}
```

### POST with FormData (File Upload)
```typescript
import { reportMissingPerson } from '../utils/api';

const formData = new FormData();
formData.append('file', imageFile);
formData.append('full_name', 'John Doe');
formData.append('age', '32');

const response = await reportMissingPerson(formData);
```

### POST with JSON Body
```typescript
import { createPerson } from '../utils/api';

const response = await createPerson({
  record_type: 'missing',
  full_name: 'Jane Smith',
  reported_age: 28,
  gender: 'female',
});
```

## Interactive Testing

Visit the **API Reference** page at `/api-reference` to:
- Browse all available endpoints organized by category
- View detailed descriptions and requirements
- Test endpoints interactively with sample data
- See live request/response examples
- Copy response data for debugging

## Navigation

Access the API Reference through:
1. Admin Dashboard → Sidebar → "API Reference"
2. Direct URL: `http://localhost:5173/api-reference` (dev mode)
3. Dev Test Panel → Link to API Reference

## Error Handling

All API functions return a standardized `ApiResponse<T>` format:
- `success: true` - Request succeeded
- `success: false` - Request failed
- `errors: string[]` - Array of error messages
- `message: string` - Human-readable message

Example error handling:
```typescript
const response = await fetchPersons();
if (!response.success) {
  console.error('Error:', response.message);
  response.errors.forEach(err => console.error(err));
}
```

## Benefits

✅ **Type Safety**: Full TypeScript support with IntelliSense  
✅ **Consistency**: Standardized response format across all endpoints  
✅ **Error Handling**: Built-in error handling and validation  
✅ **Documentation**: Interactive API reference with live testing  
✅ **Maintainability**: Single source of truth for API calls  
✅ **Developer Experience**: Easy to use, well-documented functions  

## Next Steps

1. Use the interactive API Reference to test endpoints
2. Integrate API calls into your React components
3. Add error boundaries and loading states
4. Implement authentication tokens if needed
5. Add request interceptors for logging/monitoring

---

**Last Updated**: May 7, 2026  
**Version**: 2.1.0  
**Status**: ✅ All endpoints integrated and accessible
