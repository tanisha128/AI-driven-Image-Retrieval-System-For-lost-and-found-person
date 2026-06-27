# 🎨 FigmaMake Master Prompt — Hope in Pixels
## Missing Person Identification Platform · Full Frontend Design System

---

## 🧭 PROJECT OVERVIEW

Design a full-stack, production-ready frontend for **"Hope in Pixels"** — an AI-powered missing person identification system. The platform enables:
- **Citizens / reporters** to file missing person reports and upload sighting photos
- **Law enforcement / admins** to manage cases, review AI-matched results, and take action
- **Backend AI engine** uses face recognition (YuNet + SFace) + ChromaDB vector search to find matches with composite scoring

The aesthetic must be **dark, serious, and trustworthy** — inspired by civic emergency platforms (think: AMBER Alert command center meets modern SaaS). Use deep navy/slate backgrounds, amber/orange accent for urgency, and teal/cyan for match confidence. Typography should feel authoritative yet accessible.

---

## 🎨 DESIGN SYSTEM (TOKENS)

### Color Palette
```
Primary Background:   #0A0E1A  (deep navy — trust, authority)
Secondary Surface:    #111827  (dark card background)
Elevated Surface:     #1C2539  (modals, sidebars)
Border / Divider:     #2A3A5C  (subtle borders)

Accent — Urgency:     #F59E0B  (amber — alert, missing badge)
Accent — Action:      #3B82F6  (blue — CTAs, links)
Accent — Success:     #10B981  (teal/emerald — strong match)
Accent — Possible:    #F97316  (orange — possible match)
Accent — Danger:      #EF4444  (red — no match, close case)
Accent — Neutral:     #6B7280  (gray — inactive states)

Text Primary:         #F9FAFB
Text Secondary:       #9CA3AF
Text Muted:           #4B5563
```

### Typography
- **Headings:** `Inter` (700, 600)
- **Body:** `Inter` (400, 500)
- **Monospace / IDs / scores:** `JetBrains Mono` (for person IDs, confidence scores, UUIDs)
- Scale: 48 / 36 / 24 / 20 / 16 / 14 / 12px

### Spacing & Shape
- Border radius: 8px (cards), 12px (modals), 24px (pills/badges), 4px (inputs)
- Spacing grid: 4px base (8, 12, 16, 24, 32, 48, 64, 96)
- Card shadows: `0 4px 24px rgba(0,0,0,0.4)`

### Motion Principles
- All transitions: 200ms ease-out
- Skeleton loading on all async content
- Pulsing amber dot for active/live status
- Slide-up animation for modals
- Fade + scale for toast notifications

---

## 📱 DEVICE TARGET

**Desktop-first** (1440px wide primary breakpoint), with responsive support down to 768px (tablet). Navigation is a left sidebar on desktop, collapsible on tablet.

---

## 🗂️ SCREENS TO DESIGN (9 screens)

---

### SCREEN 1 — Landing / Home Page
**Route:** `/`
**User:** Public (anyone)

**Layout:**
- Full-width hero with animated gradient background (deep navy to dark blue-purple)
- Bold headline: **"Bring Them Home"** (H1, 64px, white)
- Subtext: *"AI-powered face recognition to identify missing persons from sighting photos"*
- Two large CTA buttons side by side:
  - 🔴 **"Report a Missing Person"** (amber filled, primary action)
  - 🔵 **"I Saw Someone"** (blue outlined, secondary action)
- Horizontal stat bar below: `12,847 Cases Filed` · `3,241 Matches Found` · `847 Resolved` — animated count-up on scroll
- Section: "How It Works" — 3-step horizontal cards with icons:
  1. Upload Photo → Face Detection
  2. AI Searches Database → Composite Scoring
  3. Alert & Notify Authorities
- Section: Recent Activity Feed (blurred/anonymized for privacy) — scrollable list of recent sightings with match confidence badges
- Footer: Logo, links, crisis line number in amber

---

### SCREEN 2 — Report Missing Person Form
**Route:** `/report`
**User:** Public citizen

**Layout (multi-step form, 3 steps with progress bar):**

**Step 1 — Personal Information:**
- Input: First Name, Last Name (side by side)
- Input: Age (number spinner, 0–120)
- Radio group: Gender (Male / Female / Other / Unknown) — pill toggle style
- Textarea: Physical Description (scars, marks, distinctive features)

**Step 2 — Last Known Location:**
- Input: Location Name (address/city)
- Map embed placeholder (interactive map with pin drop)
- Lat/Lon fields auto-populate from map (or manual entry)
- Input: Date & Time Last Seen

**Step 3 — Upload Photo:**
- Large drag-and-drop zone (dashed border, camera icon center)
- Preview area: shows uploaded image with face detection bounding box overlay (green box appears after backend validates)
- Status indicators:
  - ⏳ Validating image...
  - ✅ Face detected (confidence 98%)
  - 🔴 No face found — please upload a clearer photo
- Submit button: **"File Missing Person Report"** (amber, full width)
- On success: animated confirmation card with Case ID (UUID shown in monospace)

---

### SCREEN 3 — Report a Sighting (Search Pipeline B)
**Route:** `/sighting`
**User:** Citizen who spotted someone

**Layout:**
- Page header: "I Spotted Someone" with description text
- Upload zone (same drag-and-drop style as Screen 2)
- Optional metadata form (collapsible section "Add Context → Improves Accuracy"):
  - Apparent Age (slider: 0–100)
  - Apparent Gender (pill toggle)
  - Where did you see them? (location input + map pin)
- Large CTA: **"Search for Matches"** (blue filled)
- Results section (shown after search):
  - Loading state: 3 skeleton cards with pulsing animation
  - Each match card shows:
    - Circular face avatar placeholder (blurred for privacy)
    - Person ID in monospace (truncated with copy icon)
    - Composite score bar (color-coded: green ≥ 0.85, orange 0.65–0.84, red < 0.65)
    - Score breakdown badges: Face 88% · Age ✅ · Gender ✅ · Proximity 🟡
    - Match label pill: `STRONG MATCH` / `POSSIBLE MATCH` / `NO MATCH`
    - Button: "View Case Details" / "Alert Authorities"
  - Empty state: "No matches found — your tip has been logged" with a checkmark illustration
  - Total candidates info: "Searched 2,847 cases · Top 3 results shown"

---

### SCREEN 4 — Case Details Page
**Route:** `/cases/:person_id`
**User:** Admin / Law Enforcement

**Layout (two-column, sidebar + main):**

Left sidebar (280px):
- Case status badge (ACTIVE / RESOLVED / COLD) — pulsing amber for ACTIVE
- Person photo (large, rounded)
- Quick info: Name, Age, Gender, Location
- Action buttons:
  - ✏️ Edit Case
  - ✅ Mark Resolved
  - 🔒 Archive Case
  - 🔗 Share Case

Main content:
- **Timeline tab:** Chronological events (reported, sightings added, matches found)
- **Sightings tab:** Gallery of sighting photos with match scores
- **Matches tab:** Ranked list of all AI match results (face similarity %, composite score, breakdown)
- **Metadata tab:** Full JSON-like view of all stored embeddings/data (for devs)
- Map section: Pins for last seen location + all sighting locations, connected by lines

---

### SCREEN 5 — Admin Dashboard
**Route:** `/admin`
**User:** Authenticated Admin / Law Enforcement

**Layout (sidebar nav + main content area):**

Left sidebar navigation:
- Logo + "Hope in Pixels" branding (amber logo on dark)
- Nav items with icons: Overview · Cases · Sightings · Matches · System Health · Settings
- Bottom: User avatar, role badge, logout

Main area — Overview Dashboard:
- **4 KPI cards** (top row):
  - Total Active Cases (amber icon)
  - Sightings This Week (blue icon)
  - Strong Matches Today (green icon)
  - Resolved This Month (teal icon)
- **Match Confidence Distribution** — horizontal bar chart showing STRONG / POSSIBLE / NO breakdown (%)
- **Recent Matches** — table with columns: Case ID | Person Name | Match Score | Label | Sighting Time | Action
  - Each row color-coded by match label
  - "Review" button per row (blue outlined)
- **System Health panel** (right column):
  - ChromaDB: 🟢 Connected
  - PostgreSQL: 🟢 Connected
  - Face Detection Model: 🟢 Loaded
  - API Status: 🟢 Running
  - Total Vectors Indexed: 12,847

---

### SCREEN 6 — Cases List / Search
**Route:** `/admin/cases`
**User:** Admin

**Layout:**
- Search bar (top, full width with icon) — search by name, ID, location
- Filter bar: Status (Active/Resolved/All) · Gender · Age Range · Date Range
- Toggle: List view / Grid view
- **List view:** Table with sortable columns — Case ID | Full Name | Age | Gender | Last Seen Location | Reported Date | Status | Actions
- **Grid view:** Cards with photo placeholder, name, age, status badge, "View" button
- Pagination (or infinite scroll)
- Bulk actions: Select all → Archive / Export

---

### SCREEN 7 — Upload & Test API (Developer / Tester Panel)
**Route:** `/dev/test`
**User:** Internal developer / QA tester

**Layout (clean, technical, dark):**
- Section: "Pipeline A — Store Case"
  - Upload zone + all form fields (mirrors /report)
  - Live request preview (JSON payload shown)
  - Response viewer (syntax-highlighted JSON with copy button)
- Section: "Pipeline B — Search Sighting"
  - Upload zone + metadata inputs
  - Response viewer with match scores
- Section: "Pipeline C — Composite Search"
  - Input fields for all Pipeline C params
  - Response viewer
- Section: "System Endpoints"
  - Buttons: `GET /health` · `GET /milvus/ping` · `GET /cases/info`
  - Each shows last response inline
- All endpoints show: URL · Method · Status code · Response time

---

### SCREEN 8 — Match Review (Admin Action Page)
**Route:** `/admin/matches/:match_id`
**User:** Admin — reviewing a specific AI match

**Layout:**
- Side-by-side comparison:
  - Left: "Missing Person (Case)" — photo, name, age, gender, last seen
  - Right: "Sighting Photo" — photo, apparent age, location, time
  - Center: Match Score (large, circular progress gauge — color coded)
- Score Breakdown panel:
  - Face Similarity: progress bar + percentage
  - Age Score: badge (✅ 1.0 / 🟡 0.5 / ❌ 0.0)
  - Gender Score: badge
  - Proximity Score: badge + distance in km
  - **Composite Score:** bold, large, color-coded (green/orange/red)
  - Match Label: `STRONG MATCH` pill (large)
- Map showing both locations (missing last seen + sighting location) with a dotted connecting line
- Admin action buttons:
  - ✅ **Confirm Match** (green, primary)
  - ❌ **Dismiss False Positive** (red, outlined)
  - 📞 **Notify Authorities** (amber, with confirmation modal)
  - 🔁 **Run Re-analysis** (blue, ghost)

---

### SCREEN 9 — Mobile Sighting Report (Responsive)
**Route:** `/sighting` (mobile breakpoint 375px)
**User:** Citizen on phone

**Layout:**
- Full-screen camera capture (native camera button integration)
- Or file upload fallback
- Compact metadata form (single column, large tap targets)
- Results shown as swipe-able cards (carousel)
- Bottom sheet for match details
- Floating "Call 911" emergency button (fixed, bottom-right, red)

---

## 🔌 API INTEGRATION MAP

| Screen | Endpoint | Method | Notes |
|--------|----------|--------|-------|
| Report Missing | `/cases/store` | POST | Multipart: file + form fields |
| Report Sighting | `/cases/search` | POST | Multipart: file + metadata |
| Case Details | `/api/postgres/persons` | GET | By person UUID |
| Admin Dashboard | `/health`, `/cases/info` | GET | System status |
| Dev Test Panel | All endpoints | ALL | Raw API tester |
| Match Review | Response from `/cases/search` | — | Top match data |

**Base URL:** `http://localhost:5000` (dev) / `https://api.hopeinpixels.io` (prod)

**Match Score Thresholds:**
- `score >= 0.85` → `STRONG_MATCH` → Green (`#10B981`)
- `0.65 <= score < 0.85` → `POSSIBLE_MATCH` → Orange (`#F97316`)
- `score < 0.65` → `NO_MATCH` → Red (`#EF4444`)

**Score Formula:**
```
composite = 0.70 × face_similarity + 0.10 × age_score + 0.10 × gender_score + 0.10 × proximity_score
```

---

## 🧩 SHARED COMPONENTS

| Component | Description |
|-----------|-------------|
| `<ScoreBar>` | Colored horizontal bar with percentage + label |
| `<MatchBadge>` | Pill with STRONG/POSSIBLE/NO label + color |
| `<CaseCard>` | Summary card: photo, name, age, status badge |
| `<UploadZone>` | Drag-and-drop with validation states |
| `<FacePreview>` | Image with bounding box overlay |
| `<StatusDot>` | Pulsing dot (green=ok, amber=active, red=error) |
| `<ScoreGauge>` | Circular progress ring (match review screen) |
| `<SystemHealthRow>` | Service name + status icon row |
| `<PersonCompare>` | Side-by-side case vs sighting (Screen 8) |
| `<MapPin>` | Location marker with label |
| `<TimelineEvent>` | Single event in vertical timeline |
| `<ConfidenceBreakdown>` | 4-row breakdown panel (face/age/gender/proximity) |

---

## 🛡️ UX/PRIVACY PRINCIPLES

- All face photos must display with a subtle blur in public-facing views; full res only for authenticated admins
- Person UUIDs shown in monospace, truncated to 8 chars with copy-to-clipboard
- All sighting reports anonymized — no reporter identity shown in UI
- Emergency hotline number pinned in footer and mobile FAB button
- Accessibility: WCAG AA minimum, keyboard navigable, screen reader labels on all interactive elements

---

## 🏗️ RECOMMENDED SCREEN FLOW

```
Landing Page (/) 
    ├── Report Missing (/report) ──→ Success Confirmation
    └── Report Sighting (/sighting) ──→ Match Results ──→ Case Details (/cases/:id)

Admin Login (/admin/login)
    └── Admin Dashboard (/admin)
            ├── Cases List (/admin/cases) ──→ Case Details
            └── Match Review (/admin/matches/:id)

Dev Panel (/dev/test)
```

---

## ✅ DESIGN CHECKLIST

- [ ] Dark theme with navy + amber + teal palette
- [ ] Inter font for all text, JetBrains Mono for IDs/scores
- [ ] All 9 screens designed
- [ ] Match score colors consistent (green/orange/red thresholds)
- [ ] Upload zones with 3 states: default, active, validated
- [ ] Loading skeletons on all async elements
- [ ] Mobile-responsive layout for Screen 9
- [ ] Admin sidebar navigation
- [ ] Emergency CTA visible on all public screens
- [ ] Score breakdown panel on Screens 3, 4, 8
