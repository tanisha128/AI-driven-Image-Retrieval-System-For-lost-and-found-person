/**
 * api.ts — Central API client for Hope in Pixels
 * All backend calls go through here. Base URL is proxied via vite.config.ts in dev,
 * and via VITE_API_BASE_URL env var in production.
 */

const BASE = import.meta.env.VITE_API_BASE_URL ?? '';

// ─── Standard response shape ─────────────────────────────────────────────────
export interface ApiResponse<T = unknown> {
  success: boolean;
  message: string;
  data: T;
  errors: string[];
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function normalizeErrorPayload(payload: unknown, status: number): { message: string; errors: string[] } {
  const fallback = `HTTP ${status}`;

  // FastAPI validation errors are often arrays of detail objects.
  if (Array.isArray(payload)) {
    const msgs = payload
      .map((item) => (isRecord(item) && typeof item.msg === 'string' ? item.msg : null))
      .filter((msg): msg is string => Boolean(msg));
    const message = msgs[0] ?? fallback;
    return { message, errors: msgs.length > 0 ? msgs : [message] };
  }

  if (typeof payload === 'string') {
    return { message: payload, errors: [payload] };
  }

  if (!isRecord(payload)) {
    return { message: fallback, errors: [fallback] };
  }

  const nested =
    (isRecord(payload.error) ? payload.error : undefined) ??
    (isRecord(payload.detail) ? payload.detail : undefined) ??
    payload;

  const message =
    (typeof nested.message === 'string' && nested.message) ||
    (typeof nested.error === 'string' && nested.error) ||
    fallback;

  if (Array.isArray(nested.errors)) {
    const errors = nested.errors.filter((e): e is string => typeof e === 'string' && e.length > 0);
    if (errors.length > 0) return { message, errors };
  }

  if (Array.isArray(nested.detail)) {
    const errors = nested.detail
      .map((item) => (isRecord(item) && typeof item.msg === 'string' ? item.msg : null))
      .filter((msg): msg is string => Boolean(msg));
    if (errors.length > 0) return { message: errors[0], errors };
  }

  return { message, errors: [message] };
}

// ─── Domain types ─────────────────────────────────────────────────────────────
export interface DashboardStats {
  persons: {
    total_missing: number;
    total_found: number;
    open_cases: number;
    matched_cases: number;
    resolved_cases: number;
  };
  matches: {
    strong_matches: number;
    possible_matches?: number;
    no_match_candidates?: number;
    pending_review: number;
    confirmed?: number;
    rejected: number;
    total: number;
  };
  vector_db: {
    total_vectors: number;
    backend: string;
  };
}

export interface Match {
  match_id: string;
  person_id: string;
  sighting_id: string;
  score: number;
  status: 'pending' | 'confirmed' | 'rejected';
  label: 'STRONG_MATCH' | 'POSSIBLE_MATCH' | 'NO_MATCH';
  created_at: string | null;
  missing_image_path?: string | null;
  found_image_path?: string | null;
  missing_full_name?: string | null;
  found_full_name?: string | null;
}

export interface MatchesResponse {
  total: number;
  limit: number;
  offset: number;
  matches: Match[];
}

export function resolveApiAssetUrl(path: string | null | undefined): string | null {
  if (!path) return null;
  if (path.startsWith('http://') || path.startsWith('https://')) return path;

  // Fix absolute windows paths coming from the database
  if (path.includes('dataset\\') || path.includes('dataset/')) {
    const parts = path.replace(/\\/g, '/').split('/dataset/');
    if (parts.length > 1) {
      path = `/dataset/${parts[1]}`;
    }
  } else if (path.includes('uploads\\') || path.includes('uploads/')) {
    const parts = path.replace(/\\/g, '/').split('/uploads/');
    if (parts.length > 1) {
      path = `/uploads/${parts[1]}`;
    }
  }

  if (!BASE) return path;

  // If BASE includes /api, asset paths still live at root (/uploads, /dataset).
  if (path.startsWith('/')) {
    if (BASE.startsWith('http://') || BASE.startsWith('https://')) {
      try {
        const origin = new URL(BASE).origin;
        return `${origin}${path}`;
      } catch {
        return path;
      }
    }
    return path;
  }

  return `${BASE.replace(/\/$/, '')}/${path}`;
}

export interface TopMatch {
  person_id: string;
  score: number;
  label: string;
  badge_color: 'green' | 'yellow' | 'red';
  badge_label: string;
  full_name?: string;
  gender?: string;
  age?: number;
}

export interface SearchResult {
  top_matches: TopMatch[];
  total_candidates: number;
  threshold_decision: string;
}

export interface MissingReportResult {
  person_id: string;
  chroma_doc_id: string;
  message: string;
}

// ─── Persons ──────────────────────────────────────────────────────────────────

export interface PersonLocation {
  location_id: string;
  location_type: string;
  latitude: number | null;
  longitude: number | null;
  address: string | null;
  city: string | null;
  state: string | null;
  country: string | null;
}

export interface PersonSummary {
  person_id: string;
  record_type: 'missing' | 'found';
  full_name: string;
  reported_age: number | null;
  gender: string | null;
  status: 'open' | 'matched' | 'closed';
  date_of_incident: string | null;
  date_of_upload: string | null;
  created_at: string | null;
  image_path: string | null;
}

export interface PersonDetail extends PersonSummary {
  embedding_id: string | null;
  reporter_name: string | null;
  reporter_contact: string | null;
  locations: PersonLocation[];
  recent_matches: {
    match_id: string;
    sighting_id: string;
    score: number;
    status: string;
    created_at: string | null;
  }[];
}

export interface PersonsResponse {
  total: number;
  limit: number;
  offset: number;
  persons: PersonSummary[];
}


// ─── HTTP helpers ─────────────────────────────────────────────────────────────

async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<ApiResponse<T>> {
  const url = `${BASE}${path}`;
  const res = await fetch(url, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init.headers ?? {}),
    },
  });

  let body: unknown;
  try {
    body = await res.json();
  } catch {
    throw new Error(`Server returned non-JSON response (${res.status})`);
  }

  // Backend error responses from HTTPException have detail as the envelope
  if (!res.ok) {
    const detail = isRecord(body) ? ((body.detail ?? body.error ?? body) as unknown) : body;
    const { message, errors } = normalizeErrorPayload(detail, res.status);
    return { success: false, message, data: undefined as T, errors };
  }

  // Unwrap standard envelope { success, message, data, errors }
  if ((body as any)?.success !== undefined) {
    return body as ApiResponse<T>;
  }

  // Legacy endpoints not yet wrapped — treat whole body as data
  return { success: true, message: 'OK', data: body as T, errors: [] };
}

// ─── API functions ────────────────────────────────────────────────────────────

/** GET /api/dashboard/stats */
export async function fetchDashboardStats(): Promise<ApiResponse<DashboardStats>> {
  return request<DashboardStats>('/api/dashboard/stats');
}

/** GET /api/matches */
export async function fetchMatches(
  status?: string,
  limit = 50,
  offset = 0,
): Promise<ApiResponse<MatchesResponse>> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (status && status !== 'all') params.set('status', status);
  return request<MatchesResponse>(`/api/matches?${params}`);
}

/** PUT /api/matches/{id}/confirm */
export async function confirmMatch(matchId: string): Promise<ApiResponse<unknown>> {
  return request(`/api/matches/${matchId}/confirm`, { method: 'PUT' });
}

/** PUT /api/matches/{id}/reject */
export async function rejectMatch(matchId: string): Promise<ApiResponse<unknown>> {
  return request(`/api/matches/${matchId}/reject`, { method: 'PUT' });
}

/** POST /api/missing/report — multipart */
export async function reportMissingPerson(
  formData: FormData,
): Promise<ApiResponse<MissingReportResult>> {
  return request<MissingReportResult>('/api/missing/report', {
    method: 'POST',
    body: formData,
    // DO NOT set Content-Type — let browser set multipart boundary
  });
}

/** POST /api/found/report — multipart */
export async function reportFoundPerson(
  formData: FormData,
): Promise<ApiResponse<SearchResult>> {
  return request<SearchResult>('/api/found/report', {
    method: 'POST',
    body: formData,
  });
}

/** POST /api/match/run — multipart */
export async function runMatching(
  formData: FormData,
): Promise<ApiResponse<SearchResult>> {
  return request<SearchResult>('/api/match/run', {
    method: 'POST',
    body: formData,
  });
}

/** GET /api/postgres/persons — list with filters */
export async function fetchPersons(
  opts: {
    record_type?: string;
    status?: string;
    search?: string;
    limit?: number;
    offset?: number;
  } = {},
): Promise<ApiResponse<PersonsResponse>> {
  const p = new URLSearchParams();
  if (opts.record_type) p.set('record_type', opts.record_type);
  if (opts.status && opts.status !== 'all') p.set('status', opts.status);
  if (opts.search) p.set('search', opts.search);
  if (opts.limit)  p.set('limit', String(opts.limit));
  if (opts.offset) p.set('offset', String(opts.offset));
  return request<PersonsResponse>(`/api/postgres/persons?${p}`);
}

/** GET /api/postgres/persons/{person_id} — detail */
export async function fetchPersonDetail(personId: string): Promise<ApiResponse<PersonDetail>> {
  return request<PersonDetail>(`/api/postgres/persons/${personId}`);
}

/** PATCH /api/postgres/persons/{person_id}/status */
export async function updatePersonStatus(
  personId: string,
  newStatus: 'open' | 'matched' | 'closed',
): Promise<ApiResponse<unknown>> {
  return request(`/api/postgres/persons/${personId}/status?new_status=${newStatus}`, {
    method: 'PATCH',
  });
}

// ─── Postgres Create Operations ───────────────────────────────────────────────

export interface PersonCreate {
  record_type: 'missing' | 'found';
  full_name?: string;
  reported_age?: number;
  gender?: string;
  date_of_incident?: string;
  reporter_name?: string;
  reporter_contact?: string;
  image_path?: string;
}

export interface LocationCreate {
  person_id: string;
  location_type: 'last_seen' | 'reported_location' | 'sighting_location';
  latitude?: number;
  longitude?: number;
  address?: string;
  city?: string;
  state?: string;
  country?: string;
}

export interface ScarMarkCreate {
  person_id: string;
  description: string;
  body_part?: string;
}

export interface MatchResultCreate {
  person_id: string;
  sighting_id: string;
  similarity_score: number;
  label?: string;
}

/** POST /api/postgres/persons — Create Person */
export async function createPerson(data: PersonCreate): Promise<ApiResponse<PersonDetail>> {
  return request<PersonDetail>('/api/postgres/persons', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

/** POST /api/postgres/locations — Create Location */
export async function createLocation(data: LocationCreate): Promise<ApiResponse<PersonLocation>> {
  return request<PersonLocation>('/api/postgres/locations', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

/** POST /api/postgres/scars-marks — Create Scar Mark */
export async function createScarMark(data: ScarMarkCreate): Promise<ApiResponse<unknown>> {
  return request('/api/postgres/scars-marks', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

/** POST /api/postgres/match-results — Create Match Result */
export async function createMatchResult(data: MatchResultCreate): Promise<ApiResponse<unknown>> {
  return request('/api/postgres/match-results', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

// ─── LFW Face Search API ──────────────────────────────────────────────────────

export interface LFWPerson {
  person_id: string;
  name: string;
  image_count: number;
}

export interface LFWPersonDetail extends LFWPerson {
  location?: PersonLocation;
}

export interface LFWStats {
  total_persons: number;
  total_vectors: number;
  collection_name: string;
}

export interface LFWSearchResult {
  person_id: string;
  name: string;
  score: number;
  distance: number;
}

/** POST /api/lfw/search — Search similar faces in LFW dataset */
export async function searchLFWFaces(formData: FormData): Promise<ApiResponse<LFWSearchResult[]>> {
  return request<LFWSearchResult[]>('/api/lfw/search', {
    method: 'POST',
    body: formData,
  });
}

/** GET /api/lfw/stats — LFW collection statistics */
export async function fetchLFWStats(): Promise<ApiResponse<LFWStats>> {
  return request<LFWStats>('/api/lfw/stats');
}

/** GET /api/lfw/persons — List all persons in LFW dataset */
export async function fetchLFWPersons(
  limit = 100,
  offset = 0,
): Promise<ApiResponse<{ total: number; persons: LFWPerson[] }>> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  return request(`/api/lfw/persons?${params}`);
}

/** GET /api/lfw/persons/{person_id} — Get person details + location */
export async function fetchLFWPersonDetail(personId: string): Promise<ApiResponse<LFWPersonDetail>> {
  return request<LFWPersonDetail>(`/api/lfw/persons/${personId}`);
}

// ─── Health & Utilities ────────────────────────────────────────────────────────

export interface HealthResponse {
  status: string;
  timestamp: string;
}

/** GET /health — Health check */
export async function checkHealth(): Promise<ApiResponse<HealthResponse>> {
  return request<HealthResponse>('/health');
}

// ─── Upload Endpoints ──────────────────────────────────────────────────────────

export interface Base64UploadRequest {
  image_base64: string;
  filename?: string;
}

export interface UploadResponse {
  filename: string;
  path: string;
  size: number;
}

/** POST /upload/multipart — Upload file as multipart */
export async function uploadMultipart(formData: FormData): Promise<ApiResponse<UploadResponse>> {
  return request<UploadResponse>('/upload/multipart', {
    method: 'POST',
    body: formData,
  });
}

/** POST /upload/base64 — Upload file as base64 */
export async function uploadBase64(data: Base64UploadRequest): Promise<ApiResponse<UploadResponse>> {
  return request<UploadResponse>('/upload/base64', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

// ─── Face Detection ────────────────────────────────────────────────────────────

export interface FaceDetectionResult {
  faces: Array<{
    bbox: [number, number, number, number];
    confidence: number;
    landmarks: number[][];
  }>;
  num_faces: number;
  image_size: [number, number];
}

/** POST /face-detection/yunet — Face Detection with multipart */
export async function detectFacesMultipart(formData: FormData): Promise<ApiResponse<FaceDetectionResult>> {
  return request<FaceDetectionResult>('/face-detection/yunet', {
    method: 'POST',
    body: formData,
  });
}

/** POST /face-detection/yunet/base64 — Face Detection with base64 */
export async function detectFacesBase64(data: Base64UploadRequest): Promise<ApiResponse<FaceDetectionResult>> {
  return request<FaceDetectionResult>('/face-detection/yunet/base64', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

// ─── Face Recognition ──────────────────────────────────────────────────────────

export interface FaceRecognitionResult {
  embedding: number[];
  embedding_dim: number;
  face_detected: boolean;
  bbox?: [number, number, number, number];
}

/** POST /face-recognition/sface — Face Recognition with multipart */
export async function recognizeFaceMultipart(formData: FormData): Promise<ApiResponse<FaceRecognitionResult>> {
  return request<FaceRecognitionResult>('/face-recognition/sface', {
    method: 'POST',
    body: formData,
  });
}

/** POST /face-recognition/sface/base64 — Face Recognition with base64 */
export async function recognizeFaceBase64(data: Base64UploadRequest): Promise<ApiResponse<FaceRecognitionResult>> {
  return request<FaceRecognitionResult>('/face-recognition/sface/base64', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

// ─── Milvus Operations ─────────────────────────────────────────────────────────

export interface MilvusStatus {
  status: string;
  message: string;
  connected?: boolean;
}

export interface MilvusInitResult {
  message: string;
  collection_name: string;
  dimension: number;
}

/** GET /milvus/ping — Check Milvus connection */
export async function pingMilvus(): Promise<ApiResponse<MilvusStatus>> {
  return request<MilvusStatus>('/milvus/ping');
}

/** POST /milvus/init — Initialize Milvus collection */
export async function initMilvus(): Promise<ApiResponse<MilvusInitResult>> {
  return request<MilvusInitResult>('/milvus/init', { method: 'POST' });
}

// ─── Cases API ─────────────────────────────────────────────────────────────────

export interface CaseStoreResult {
  person_id: string;
  embedding_id: string;
  message: string;
}

export interface CaseSearchResult {
  matches: Array<{
    person_id: string;
    score: number;
    metadata?: Record<string, unknown>;
  }>;
  query_embedding_dim: number;
}

export interface DatabaseInfo {
  total_cases: number;
  collection_name: string;
  backend: string;
  dimension?: number;
}

/** POST /cases/store — Store Missing Person Case */
export async function storeCaseMultipart(formData: FormData): Promise<ApiResponse<CaseStoreResult>> {
  return request<CaseStoreResult>('/cases/store', {
    method: 'POST',
    body: formData,
  });
}

/** POST /cases/search — Search Sighting Against Cases */
export async function searchCasesMultipart(formData: FormData): Promise<ApiResponse<CaseSearchResult>> {
  return request<CaseSearchResult>('/cases/search', {
    method: 'POST',
    body: formData,
  });
}

/** GET /cases/info — Get Database Info */
export async function fetchCasesInfo(): Promise<ApiResponse<DatabaseInfo>> {
  return request<DatabaseInfo>('/cases/info');
}

// ─── Chatbot API ───────────────────────────────────────────────────────────────

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system';
  content: string;
}

export interface ChatRequest {
  message: string;
  conversation_history?: ChatMessage[];
}

export interface ChatResponse {
  response: string;
  success: boolean;
  error?: string;
}

export interface ChatbotStatus {
  configured: boolean;
  model: string;
  status: string;
}

/** POST /api/chatbot/chat — Send message to AI chatbot */
export async function sendChatMessage(data: ChatRequest): Promise<ApiResponse<ChatResponse>> {
  return request<ChatResponse>('/api/chatbot/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

/** GET /api/chatbot/status — Check chatbot configuration */
export async function getChatbotStatus(): Promise<ApiResponse<ChatbotStatus>> {
  return request<ChatbotStatus>('/api/chatbot/status');
}

// ─── Dashboard Analytics API ──────────────────────────────────────────────────

export interface AnalyticsData {
  age_distribution: Array<{ range: string; count: number }>;
  gender_distribution: Array<{ gender: string; count: number }>;
  timeline_trends: Array<{ month: string; missing: number; found: number }>;
  area_wise: Array<{ area: string; missing: number; found: number }>;
  similarity_distribution: Array<{ range: string; count: number }>;
  heatmap_locations: Array<{ lat: number; lng: number }>;
}

/** GET /api/dashboard/analytics — Fetch enhanced analytics data */
export async function fetchDashboardAnalytics(): Promise<ApiResponse<AnalyticsData>> {
  return request<AnalyticsData>('/api/dashboard/analytics');
}
