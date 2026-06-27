# DESIGN SYSTEM PROMPT: Hope in Pixels - Missing Person Identification System

## PROJECT OVERVIEW
Create a professional, modern desktop web application UI (1440px optimized) for "Hope in Pixels" - an AI-powered missing person identification system used by law enforcement and NGOs. The design should emphasize clarity, quick decision-making, and trustworthiness.

---

## COLOR PALETTE

### Primary Colors:
- Primary Blue: `#2563EB` (buttons, active states, branding)
- Success Green: `#22C55E` (confirmations, positive metrics)
- Warning Yellow: `#F59E0B` (alerts, pending states)
- Danger Red: `#EF4444` (rejections, critical alerts)

### Neutral Colors:
- White: `#FFFFFF` (backgrounds, cards)
- Gray 50: `#F9FAFB` (page background)
- Gray 100: `#F3F4F6` (hover states)
- Gray 200: `#E5E7EB` (borders)
- Gray 300: `#D1D5DB` (input borders)
- Gray 400: `#9CA3AF` (icons, placeholders)
- Gray 500: `#6B7280` (secondary text)
- Gray 600: `#4B5563` (body text)
- Gray 700: `#374151` (labels)
- Gray 900: `#111827` (headings)

### Accent Colors:
- Blue 50: `#EFF6FF` (active backgrounds)
- Blue 100: `#DBEAFE` (icon backgrounds)
- Green 100: `#DCFCE7` (success backgrounds)
- Yellow 100: `#FEF3C7` (warning backgrounds)
- Red 100: `#FEE2E2` (error backgrounds)

---

## TYPOGRAPHY

### Font Family: 
- Inter, system-ui, -apple-system, sans-serif

### Text Sizes:
- Headings (h1): 24px (1.5rem) - semibold
- Headings (h2): 20px (1.25rem) - semibold
- Headings (h3): 18px (1.125rem) - semibold
- Body: 14px (0.875rem) - normal
- Small: 12px (0.75rem) - normal
- Tiny: 10px (0.625rem) - normal

### Font Weights:
- Normal: 400
- Medium: 500
- Semibold: 600
- Bold: 700

---

## SPACING SYSTEM (8px Grid)

- 4px (0.25rem) - xs
- 8px (0.5rem) - sm
- 12px (0.75rem) - base
- 16px (1rem) - md
- 24px (1.5rem) - lg
- 32px (2rem) - xl
- 48px (3rem) - 2xl

---

## COMPONENT STYLES

### Cards:
- Background: White
- Border: 1px solid Gray 200
- Border Radius: 12px (0.75rem)
- Padding: 24px (1.5rem)
- Shadow: subtle (0 1px 3px rgba(0,0,0,0.1))
- Hover Shadow: medium (0 4px 6px rgba(0,0,0,0.1))

### Buttons:
- **Primary:** Blue 600 background, white text, 8px radius
- **Secondary:** White background, Gray 300 border, Gray 700 text
- **Danger:** Red 600 background, white text
- Padding: 12px 24px (py-3 px-6)
- Font: 14px medium
- Hover: Darken by 100

### Input Fields:
- Border: 1px solid Gray 300
- Border Radius: 8px
- Padding: 10px 16px
- Focus: 2px Blue 500 ring
- Font: 14px

### Badges:
- Padding: 4px 12px
- Border Radius: 9999px (full)
- Font: 12px medium
- Border: 1px solid matching color

### Icons:
- Default Size: 20px (w-5 h-5)
- Small: 16px (w-4 h-4)
- Large: 24px (w-6 h-6)

---

## LAYOUT STRUCTURE

### Sidebar (Left - 256px width):
- Background: White
- Border Right: Gray 200
- Logo section at top (padding 24px)
- Navigation items with icons
- Active state: Blue 50 background, Blue 600 text
- Hover state: Gray 50 background
- Logout button at bottom

### Top Header:
- Background: White
- Border Bottom: Gray 200
- Height: ~64px
- Page title (left)
- Search bar (center/right)
- Notifications icon
- User profile menu (right)

### Main Content:
- Background: Gray 50
- Padding: 32px
- Scrollable overflow

### Fixed Floating Elements:
- Position: bottom-right corner
- Distance from edges: 32px (2rem)

---

## UI PATTERNS

### Dashboard Stats Cards (KPIs):
- Grid layout: 5 columns with 24px gap
- Icon in colored background circle (top-right)
- Title: 14px Gray 600
- Value: 36px Semibold Gray 900
- Optional subtitle: 12px Gray 500

### Data Visualization:
- Chart container: White card
- Grid lines: Gray 100 (#F0F0F0)
- Line stroke width: 2px
- Data points: 8px circles
- Legend: top-right, 14px

### Forms:
- 2-column grid layout (desktop)
- Label above input
- Required fields marked with *
- Upload areas: dashed border, hover effect
- Submit buttons: full-width or aligned right

### Match Cards:
- Horizontal layout
- Two image sections (left & right)
- Center connector with confidence badge
- Action buttons on right
- Border on hover

### Notifications:
- List layout
- Unread: Blue 50 background, Blue 200 border
- Read: White background, Gray 200 border
- Icons on left
- Timestamp: 12px Gray 500

---

## INTERACTIVE STATES

### Hover:
- Cards: Increase shadow
- Buttons: Darken background by 100
- Links: Underline or color change
- Nav items: Light background (Gray 50)

### Active:
- Nav items: Blue 50 background, Blue 600 text
- Buttons: Darken background by 200
- Inputs: Blue 500 ring (2px)

### Disabled:
- Opacity: 50%
- Cursor: not-allowed
- Background: Gray 300

### Loading:
- Spinner: Blue 600
- Skeleton: Gray 200 with pulse animation

---

## SPECIAL COMPONENTS

### Chatbot:
- Collapsed: 56px circle, Blue 600, bottom-right
- Expanded: 320px × 500px rounded window
- Header: Gradient Blue 600 to Blue 700
- Messages: Alternating left (bot) and right (user)
- Bot bubbles: White background
- User bubbles: Blue 600 background
- Typing indicator: 3-dot bounce animation

### Login Page:
- Centered card (max-width 448px)
- Gradient background: Blue 50 to Green 50
- Logo at top
- Form fields with icons
- Full-width primary button

---

## DESIGN PRINCIPLES

1. **Clarity Over Decoration:** Minimal ornaments, focus on content
2. **Consistent Spacing:** Always use 8px grid system
3. **Readable Typography:** Sufficient contrast (WCAG AA minimum)
4. **Accessible Colors:** Color is not the only indicator
5. **Professional Aesthetic:** SaaS dashboard style, not consumer app
6. **Trust & Authority:** Design for law enforcement/NGO context
7. **Quick Scanning:** Visual hierarchy guides attention
8. **No Clutter:** Whitespace is intentional

---

## RESPONSIVE BEHAVIOR

### Desktop First (1440px optimized):
- Sidebar always visible
- Multi-column layouts
- Large data visualizations
- Comfortable spacing

### Desktop Minimum (1280px):
- Maintain layout structure
- Slightly reduce spacing
- Keep all features visible

---

## BRAND VOICE

- **Professional** but approachable
- **Hopeful** and compassionate
- **Efficient** and action-oriented
- **Trustworthy** and authoritative

---

## APPLICATION DETAILS

**Application Name:** Hope in Pixels  
**Tagline:** Missing Person Identification System  
**Target Users:** Law enforcement, NGOs, emergency responders  
**Primary Goal:** Fast, accurate identification and reunification

---

## SCREEN COMPONENTS

### 1. Login Page
- Centered authentication form
- Email and password fields with icons
- "Remember me" checkbox
- "Forgot password" link
- Primary login button with loading state
- "Contact Administrator" link for new accounts

### 2. Dashboard
- 5 KPI stat cards (Total Missing, Total Found, Total Matches, Confirmed Matches, Match Success Rate)
- Line chart: "Missing vs Found Trend" with dual-line visualization
- Time range selector (7 days / 30 days / 6 months)

### 3. Report Missing Person
- 2-column form layout
- Fields: Full Name, Age, Gender, Last Seen Location, Last Seen Date, Description
- Photo upload with drag & drop area
- Image preview with remove option
- Submit and Cancel buttons

### 4. Report Found Person
- Similar form layout to Report Missing
- Fields: Location Found, Date Found, Description, Finder Name, Finder Contact
- Photo upload area
- "Run Matching Algorithm" secondary button
- Auto-navigation to Matches after submission

### 5. Matches Screen
- Filter tabs: All, Pending, Confirmed, Rejected
- Match cards showing:
  - Missing person image and details (left)
  - Found person image and details (right)
  - Confidence score badge (color-coded: green 80%+, yellow 60-80%, red <60%)
  - Status badge
  - Confirm/Reject action buttons

### 6. Notifications
- List of notification cards
- Types: Match found, Match confirmed, New report
- Unread indicator
- "Mark as read" and "Mark all as read" actions
- Timestamp display

### 7. AI Chatbot (Floating)
- Always accessible from bottom-right corner
- Collapsed: Circular button with tooltip
- Expanded: Chat window with conversation history
- Smart responses about system status, statistics, and guidance
- Message timestamps
- Typing indicator animation

---

## TECHNICAL IMPLEMENTATION

### Framework & Libraries:
- React 18.3.1 with TypeScript
- React Router for navigation
- Tailwind CSS v4 for styling
- Recharts for data visualization
- Lucide React for icons
- Sonner for toast notifications

### State Management:
- Context API for global state (Auth, Data)
- Local state for component-specific UI

### Key Features:
- Protected routes with authentication
- Real-time data updates
- Image upload with base64 preview
- Automatic match generation
- Responsive chat interface

---

This design system ensures consistency, professionalism, and usability across the entire "Hope in Pixels" application.
