# 🎨 VIGHNAHARTA HMS: Premium Design Prompt

## Professional, Eye-catching, Real-world Healthcare UI

> **STATUS NOTE (updated):** The implemented palette is **Deep Navy `#071A24` + Medical Teal
> `#0F8F87` + Aqua `#28C7C0` + Soft BG `#F4F8FA` + Dark Text `#10232E`** — see Section 2 (authoritative)
> and the live tokens in `frontend/src/styles/global.css`. Where Sections 5–6 still mention the older
> blue draft values (`#0366D6` etc.), treat the Section 2 palette as the source of truth.

# 1. DESIGN PHILOSOPHY
This is a **premium healthcare platform**. The design must feel:
- **Trustworthy & Clinical**: clean, organized, data-driven (not playful).
- **Modern & Polished**: premium spacing, sophisticated colors, smooth animations.
- **Human-Centered**: clear visual hierarchy, intuitive navigation, delightful micro-interactions.
- **Professional**: looks like a hospital product real doctors/nurses/patients would use.
- **Eye-catching but not loud**: bold accents on CTAs and key metrics, but plenty of breathing room.

The overall feel: **Healthcare meets SaaS**. Like Figma or Notion, but specialized for medicine.

# 2. MASTER COLOR PALETTE

> **IMPLEMENTED SPEC (authoritative):** the palette below has been reconciled with the shipped
> design system in `frontend/src/styles/global.css` (Deep Navy + Medical Teal + Aqua direction).

### Core Brand
- **Deep Navy** `#071A24` (brand anchor: sidebar, login hero, toasts, headings)
- **Medical Teal** `#0F8F87` (primary CTAs, links, active states)
- **Aqua** `#28C7C0` (accent: glows, focus rings, gradients, highlights)
- **Soft BG** `#F4F8FA` (page canvas, subtle surfaces)
- **Dark Text** `#10232E` (primary body text, high contrast)
- **Teal Deep (hover)** `#0B6F69` · **Teal Light** `#12A79E`

### Role Accents (used for sidebar active, header strip, KPI cards, chart series)
- **Patient** 🟢 `#10B981` (emerald, warm, caring)
- **Doctor** 🔵 `#0F8F87` (medical teal, confident)
- **Nurse** 🟠 `#F59E0B` (energetic, attentive)
- **Pharmacist** 🟦 `#06B6D4` (precise, technical)
- **Admin** 🔴 `#EF4444` (commanding, control)

### Semantic Colors
- **Success** `#15803D` (actions, confirmations)
- **Warning** `#D97706` (alerts, near-expiry, low stock)
- **Danger** `#DC2626` (critical, errors, overdue)
- **Info** `#2563EB` (informational, neutral highlights)

### Neutral Palette
- **Surface** `#FFFFFF` (cards, containers)
- **Background** `#F4F8FA` (page background, subtle)
- **Borders** `#DFE8ED` (lines, dividers, subtle) · **Border Strong** `#CBD9E1`
- **Muted** `#5F7787` (secondary text, icons)
- **Text** `#10232E` (primary body text, high contrast)
- **Text Soft** `#33505F` (secondary text, metadata)

### Gradients (used sparingly for login, empty states, hero sections)
- **Gradient 1 (Brand):** `#0F8F87` → `#28C7C0` → `#12A79E` (teal to aqua)
- **Gradient 2 (Navy hero):** `#071A24` → `#0A2233` → `#0F2E42` (deep navy depth)
- **Gradient 3 (Success):** `#10B981` → `#06B6D4` (green to cyan)

### Shadow System
```
Shadow-sm:  0 1px 2px 0 rgba(0, 0, 0, 0.05)
Shadow:     0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06)
Shadow-md:  0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)
Shadow-lg:  0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)
Shadow-xl:  0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)
Shadow-2xl: 0 25px 50px -12px rgba(0, 0, 0, 0.25)
```

# 3. TYPOGRAPHY SYSTEM

**Font Family:** Inter (local, @fontsource/inter)

### Scale & Usage
```
Display (Hero):      60px / 72px, 600 weight (used on login, admin KPI numbers)
Heading 1:           40px / 48px, 600 weight (page title)
Heading 2:           32px / 40px, 600 weight (section title, card title large)
Heading 3:           24px / 32px, 600 weight (dashboard cards, modal titles)
Title:               20px / 28px, 600 weight (smaller section titles, labels)
Body Large:          16px / 24px, 400 weight (body text, descriptions)
Body:                14px / 22px, 400 weight (default body, table cells)
Body Small:          13px / 20px, 400 weight (form labels, hints)
Caption:             12px / 18px, 500 weight (secondary info, metadata)
Caption Small:       11px / 16px, 400 weight (fine print, timestamps)
Mono:                12px / 18px, 400 weight (IDs, codes, filenames, monospace)
```

### Font Weights
- **400**: body text, regular content
- **500**: labels, smaller headings, medium emphasis
- **600**: headings, CTA text, strong labels
- **700**: rare, only for hero display numbers

### Line Height
- Headings: 1.2 (tight, confident)
- Body: 1.5 (readable, medical documents)
- Captions: 1.33 (compact)

# 4. SPACING & GRID SYSTEM

### Spacing Scale (multiples of 4px)
```
xs:  4px
sm:  8px
md:  12px
lg:  16px
xl:  24px
2xl: 32px
3xl: 48px
4xl: 64px
```

### Grid & Layout
- **Base grid:** 12 columns, gutter 24px on desktop, 16px on tablet, 8px on mobile.
- **Max content width:** 1440px (centered).
- **Sidebar width:** 260px (expanded), 64px (collapsed), drawer on mobile <640px.
- **Card padding:** lg (16px) for regular cards, xl (24px) for large/hero cards.
- **Card radius:** 12px (consistent, modern but warm).
- **Input height:** 44px (touch-friendly).
- **Button height:** 44px (tall, accessible).

# 5. COMPONENT LIBRARY SPECIFICATIONS## 5.1 Buttons
- **Background:** gradient `#0366D6` → `#17A399` (top to bottom)- **Text:** white, 16px/600, letter-spacing -0.3px- **Padding:** lg (16px) horizontal, 12px vertical- **Border radius:** 8px- **Min width:** 120px- **Height:** 44px- **Icon:** 20px left-margin if paired- **Hover:** 5% darker overlay, slight lift shadow-md- **Active:** shadow-lg, slight scale-down (0.98x)- **Disabled:** 40% opacity, no hover/active states- **State:** Loading spinner replaces text, breathing animation
### Secondary Button- **Background:** `#F0F6FF` (light blue)- **Text:** `#0366D6`, 16px/600- **Border:** 1px solid `#0366D6`- **Hover:** background becomes `#E0ECFF`- **Other:** same dimensions and radius as primary### Ghost Button (Tertiary, cancel, dismiss)- **Background:** transparent- **Text:** `#0366D6`, 16px/600- **Border:** none- **Hover:** background `#F0F6FF`- **Active:** text darkens, becomes `#0255B0`### Danger Button (Delete, severe action)- **Background:** `#EF4444`- **Text:** white, 16px/600- **Hover/Active:** darker red `#DC2626`- **Confirm modal required** before action### Button Sizes```Large: 44px height, 16px text, lg paddingMedium: 40px height, 14px text, md paddingSmall: 36px height, 13px text, sm padding```
## 5.2 Cards### Standard Data Card- **Background:** white- **Border:** 1px solid `#E2E8F0`- **Border-radius:** 12px- **Padding:** xl (24px)- **Shadow:** shadow-sm- **Hover:** shadow-md, border becomes `#17A399` (subtle highlight)- **Transition:** all 0.2s ease-in-out### KPI Card (Metric display)- **Size:** 1/4 width on desktop (3 cols on 12-grid)- **Layout:**  ```  ┌─────────────────┐  │ 📊 Icon (32px) │  │ Label (14px, muted) │  │ Number (48px, 700 weight, role-colored) │  │ ↑ Change +12% (caption, green if positive) │  └─────────────────┘  ```- **Example:** green for success, red for decline (use delta +- indicator + color combo, not color alone)- **Sparkline (optional):** 4px line chart in bottom-right, role accent color### Empty State Card- **Illustration:** 120x120px icon (lucide-react), muted color `#94A3B8`- **Headline:** "No appointments yet", title weight- **Subtext:** "Book one to see a doctor.", muted text- **CTA:** ghost button below, e.g., "Book appointment"- **Padding:** 3xl (48px)- **Min-height:** 300px
## 5.3 Forms & Inputs### Text Input- **Height:** 44px- **Padding:** md (12px) horizontal, sm (8px) vertical- **Border:** 1px solid `#E2E8F0`- **Border-radius:** 8px- **Font:** body (14px)- **Focus:**  - Border color → `#0366D6`  - Box-shadow → `0 0 0 3px rgba(3, 102, 214, 0.1)`  - Transition 0.2s- **Error state:**  - Border → `#EF4444`  - Error message below (caption, red)- **Disabled:**  - Background `#F8FAFC`, opacity 60%, cursor not-allowed- **Placeholder:** `#94A3B8`, no italics### Label- **Position:** above input, caption weight (12px, 500)- **Color:** `#0F172A` (dark)- **Margin-bottom:** sm (8px)- **Required indicator:** red asterisk `*` right-aligned to label### Textarea- **Same styling as text input- **Min-height:** 120px- **Max-height:** 400px- **Resize:** vertical only- **Font:** body, line-height 1.5### Select / Dropdown- **Same input styling- **Arrow icon:** chevron-down, muted, 20px, right-padded- **Option height:** 40px- **Hover option:** background `#F0F6FF`- **Selected:** background `#E0ECFF`, text `#0366D6` (bold if multi-select)### Checkbox & Radio- **Size:** 20x20px- **Border-radius:** checkbox 6px, radio 50%- **Checked:** background role-color (e.g., patient green), icon white- **Focus:** ring 3px offset 2px in role-color- **Label:** 14px, left-margin 8px### Toggle Switch- **Size:** 48x24px- **Unchecked:** background `#E2E8F0`, circle white left- **Checked:** background role-color, circle white right- **Transition:** all 0.2s### Date Picker- **Inline calendar widget (Headless UI or custom)- **Background:** white- **Border:** 1px solid `#E2E8F0`- **Days grid:**  - Non-month days: `#D1D5DB` text  - Today: role-color background, white text  - Selected: light role-color background  - Hover: light role-color background  - Disabled (past/no availability): `#D1D5DB` text, crossed, no hover- **Radius:** 8px### Time Slot Grid (Appointment booking)- **Layout:** grid of small buttons, 4-5 per row on desktop- **Slot button:**  - Size: 80x48px  - Border: 1px solid `#E2E8F0`  - Text: 12px, centered  - Available: white bg, `#0F172A` text, hover `#F0F6FF`  - Booked: `#E2E8F0` bg, `#94A3B8` text, cursor not-allowed  - Selected: role-color bg, white text  - Disabled (past): `#D1D5DB` text, strikethrough, no hover## 5.4 Badges & Status Pills### Status Badge (Appointment status, vital status)- **Padding:** 6px 12px (horizontal-emphasis)- **Border-radius:** 20px (pill shape)- **Font:** caption, 500 weight- **Statuses:**  - `PENDING` (orange) `#FEF3C7` bg, `#92400E` text  - `CONFIRMED` (blue) `#DBEAFE` bg, `#0C4A6E` text  - `COMPLETED` (green) `#DCFCE7` bg, `#15803D` text  - `CANCELLED` (red) `#FEE2E2` bg, `#7F1D1D` text  - `NO SHOW` (dark red) `#FECACA` bg, `#7F1D1D` text  - `DISPENSED` (teal) `#CCFBF1` bg, `#0D4F48` text- **Icon + text:** 16px icon + text, left-aligned### Alert Badge (Critical, warning, info)- **Critical:** red bg `#EF4444`, white text, 🔴 icon- **Warning:** orange bg `#F59E0B`, dark text, ⚠️ icon- **Info:** blue bg `#0366D6`, white text, ℹ️ icon- **Success:** green bg `#10B981`, white text, ✓ icon
## 5.5 Tables### Header Row- **Background:** `#F8FAFC` (subtle, not white)- **Text:** caption (12px, 500), `#475569` (muted)- **Border-bottom:** 2px solid `#E2E8F0`- **Padding:** md (12px)- **Sortable column:** arrow icon appears on hover, becomes colored when sorted### Data Row- **Height:** 48px minimum- **Border-bottom:** 1px solid `#E2E8F0`- **Text:** body (14px), `#0F172A` (dark)- **Alternating:** every other row background `#F8FAFC` (very subtle stripe)- **Hover:** background `#F0F6FF`, shadow-sm appears (lifts slightly)- **Padding:** md (12px)### Row Actions (Edit, View, Delete)- **Icon buttons:** 36x36px, rounded 6px- **Icon color:** `#475569` (muted)- **Hover:** background `#E2E8F0`, icon color `#0366D6`- **Menu (more actions):** dropdown, gray bg on hover### Pagination- **Layout:** "Showing X of Y" | [<< < 1 2 3 4 > >>]- **Prev/Next buttons:** 36px, icon + no text, ghost style, disabled if at boundary- **Page numbers:** 36x36px, ghost, active = role-colored bg- **Jump to page input:** 64px width, small### Empty Table- **Message:** "No data" centered, muted text, illustration above- **Min-height:** 300px## 5.6 Modals & Drawers### Modal Dialog- **Backdrop:** black 30% opacity, blur 4px- **Card:** white, 12px radius, max-width 600px on desktop- **Header:**  - Title: heading 3 (24px, 600)  - Close button: 36x36px, X icon, ghost hover  - Border-bottom: 1px solid `#E2E8F0`- **Body:** xl (24px) padding, body text (14px), line-height 1.5- **Footer:**  - Sticky to bottom  - Border-top: 1px solid `#E2E8F0`  - Gap 12px between buttons, right-aligned  - Primary action on right (e.g., Save), cancel/dismiss on left- **Animation:** slide-in from bottom, 0.3s ease-out### Drawer (Side panel)- **Position:** right side on desktop, full-height on mobile- **Width:** 480px desktop, full mobile- **Header/Footer:** same as modal- **Body:** scrollable, xl (24px) padding- **Animation:** slide-in from right, 0.3s ease-out- **Backdrop:** same as modal, click dismisses (if not critical form)### Confirm Dialog (Destructive action)- **Icon:** large warning icon (48px), danger color- **Title:** "Confirm action"- **Message:** plain language, e.g., "This appointment cannot be recovered."- **Buttons:** Cancel (ghost) + Confirm (danger red)- **Animation:** fade-in + scale-up, 0.2s ease-out## 5.7 Navigation & Sidebar### Sidebar (Desktop)- **Width expanded:** 260px- **Width collapsed:** 64px- **Background:** `#0F172A` (dark blue-gray)- **Text:** white or light gray- **Logo area:** 64px height, centered logo + hospital name (hidden when collapsed)### Navigation Items- **Height:** 44px- **Padding:** md (12px) left, icon + text- **Font:** body (14px, 500)- **Icon:** 24px, left-margin md- **Active state:**  - Left border: 4px role-color (patient green, doctor blue, etc.)  - Background: 10% white opacity  - Icon & text: white- **Hover (inactive):**  - Background: 5% white opacity  - Text: light gray- **Transition:** all 0.2s### Top Bar (After login)- **Height:** 64px- **Background:** white- **Border-bottom:** 1px solid `#E2E8F0`- **Layout:** flex between  - Left: page title + breadcrumb (14px, muted)  - Center: global search (optional, e.g., patient name/ID)  - Right: notification bell + user avatar menu- **Shadow:** shadow-sm### Breadcrumb- **Font:** caption (12px), `#475569`- **Separator:** "/" in muted- **Current page:** bold, `#0F172A`- **Link:** hover underline in primary color### Notification Bell- **Icon:** 24px, `#475569`- **Badge:** 20x20px circle, role-color, white number, positioned top-right- **Dropdown (on click):**  - Width: 400px on desktop  - Max-height: 500px, scrollable  - Notification items: 12px icon + 14px text + time (caption)  - Hover: background `#F0F6FF`  - "Mark all as read" link at bottom  - "Clear all" danger link### User Avatar Menu- **Avatar:** 44x44px circle, initials (white on role-color), img if available- **Dropdown:** click → menu with Role label, Profile, Settings, Logout  - Each item: 40px height, 14px text, icon + text  - Hover: background `#F0F6FF`  - Logout: danger color
## 5.8 Charts (Recharts)### Chart Container- **Card styling:** white bg, 12px radius, shadow-sm, xl padding- **Title:** heading 3 (24px, 600) above chart- **Subtitle (optional):** caption (12px) below title, muted- **Chart area:** 100% width, aspect-ratio 16/9 (line/bar), 1/1 (pie/donut)### Chart Colors- **Primary series:** role-color for that dashboard (patient green, doctor blue)- **Secondary series:** teal `#17A399`- **Tertiary:** light blue `#0366D6`- **Alternative palette (if multi-series):** [role-color, teal, light-blue, orange, red] repeating- **Background:** transparent### Axes- **Labels:** caption (12px), `#475569`- **Stroke:** `#E2E8F0` (1px)- **Grid:** horizontal only, dashed, `#E2E8F0` (subtle)### Tooltips- **Background:** `#1B2A41` (dark)- **Text:** white, 12px- **Border-radius:** 6px- **Padding:** md (12px)- **Pointer:** small triangle, dark color### Legend- **Font:** caption (12px)- **Layout:** horizontal, below chart or inline top-right- **Icon:** 12x12px square (matching series color)- **Hover:** opacity change### Special: Vital Trends- **Show normal range as shaded band:** 10% role-color opacity background- **Actual data:** 3px line in role-color- **Out-of-range points:** larger circle (8px), danger color- **Annotations:** min/max/avg values as text overlays### Pie & Donut Charts- **Inner radius (donut):** 60px, outer 120px- **Labels on segments:** white, 12px, or legend below- **Center text (donut):** large number (28px) + label (caption)## 5.9 Dropdowns & Popovers### Dropdown Menu- **Min-width:** 200px- **Background:** white- **Border:** 1px solid `#E2E8F0`- **Border-radius:** 8px- **Shadow:** shadow-lg- **Items:** 40px height, 14px text, icon + text (if has icon)- **Item hover:** background `#F0F6FF`, primary text- **Item active:** background `#E0ECFF`, text `#0366D6` bold- **Dividers:** 1px `#E2E8F0`- **Position:** below anchor by default, flip above if near bottom### Popover (Hover info)- **Background:** `#1B2A41` (dark)- **Text:** white, 12px- **Border-radius:** 6px- **Padding:** sm (8px)- **Arrow:** small triangle- **Max-width:** 300px- **Delay:** 200ms enter, 100ms leave## 5.10 Loaders & Skeletons### Loading Spinner- **Size options:** 24px (inline), 48px (page), 64px (full-screen)- **Color:** role-color for current page- **Animation:** spinning 1s linear infinite- **Overlay (full-page):** white bg 80% opacity, centered spinner, "Loading..." text below (caption)### Skeleton (Loading placeholder)- **Background:** `#F0F6FF` (light)- **Animation:** pulse (fade 0.5s ease-in-out infinite)- **Shapes:**  - Text line: `height: 16px, border-radius: 4px`  - Card: full card outline pulsing  - Avatar: 44x44px circle  - Button: same dimensions as real button### Progress Bar- **Height:** 4px- **Background:** `#E2E8F0`- **Foreground:** role-color- **Border-radius:** 2px- **No animation** (snappy updates)## 5.11 Toasts (Notifications)### Toast Container- **Position:** fixed bottom-right, 24px margin- **Z-index:** 9999- **Max-width:** 400px### Toast Card- **Background:** white- **Border-left:** 4px solid (color by type)- **Border-radius:** 8px- **Shadow:** shadow-lg- **Padding:** lg (16px)- **Layout:** icon (24px) + message (14px) + close button (24px icon)- **Auto-dismiss:** 4s for info/success, 6s for warning, no auto-dismiss for danger/error- **Animation:** slide-in from right, 0.3s ease-out; slide-out 0.2s ease-in on dismiss### Toast Types- **Success:** green border `#10B981`, checkmark icon- **Error/Danger:** red border `#EF4444`, X icon- **Warning:** orange border `#F59E0B`, warning icon- **Info:** blue border `#0366D6`, info icon
# 6. DETAILED DASHBOARD LAYOUTS## 6.1 LOGIN SCREEN (All roles)### Visual Design- **Background:** Gradient from `#0366D6` (top-left) → `#17A399` (bottom-right), animated subtle moving gradients (animation every 8s, rotate colors slightly)- **Card (foreground):** white, 12px radius, shadow-2xl, max-width 480px, centered### Layout (within card)```┌──────────────────────────────┐│  [Hospital Logo 80x80]       │ (top margin 3xl)│  Vighnaharta Hospital        │ (heading 3, 24px, 600)│  (subtitle muted)            ││                              ││  🔒 Demo users info:         │ (caption, info badge)│  admin1, dr.mehta, ...       ││                              ││  📧 Username/email/mobile    │ (body small, 12px, 500 weight)│  [input field]               ││                              ││  🔐 Password                 ││  [input field (type=password, show/hide icon)] ││                              ││  [ Sign In Button (primary) ] │ (full width, 44px)│                              ││  Create patient account | Forgot password? │ (links, sm, teal)└──────────────────────────────┘```### Interactions- **On focus:** input border → primary color `#0366D6`, ring 3px- **On invalid:** border → red, error message below (caption, red)- **On loading:** button shows spinner + "Signing in..."- **On success:** background transitions to role-color, redirect with fade## 6.2 PATIENT DASHBOARD (Green accent `#10B981`)### Top Section (Hero)- **Banner:** subtle gradient `#10B981` 10% opacity, xl padding- **Content:**  ```  Good morning, Ravi Teja! 👋  Patient ID: VMH-P-2026-000042    [Book Appointment] [AI Assistant]  ```- **Typography:** heading 2 for greeting, caption for ID### KPI Row 1 (4 cards, full width)```┌─────────────────┬─────────────────┬─────────────────┬─────────────────┐│ 📅 Next Appt    │ 💊 Prescriptions│ 📄 New Reports  │ 💚 Vital Status ││ Dec 15, 10 AM   │ 3 Active        │ 1 New           │ All Normal       ││ Dr. Mehta       │ ↑ from 2        │ Lab report      │ Last: 2h ago     ││ (Countdown timer)│ (muted)         │ (timestamp)     │ (green badge)    │└─────────────────┴─────────────────┴─────────────────┴─────────────────┘```- **Each card:** 1/4 width, KPI card style (role-green metric)- **Countdown:** small timer above the date (e.g., "in 2 days, 14 hours")- **Metric sparkline:** optional 4px line in bottom-right corner (green)### Main Content (2-column layout)#### Left Column (8/12 width)**Upcoming Appointments**- **Card title:** "Upcoming", heading 3, with "New booking" button right-aligned- **If empty:** empty state card (icon + "No upcoming appointments")- **If data:** card list (not table) with:  ```  Date icon | Dec 15, 10:00 AM  👨‍⚕️ Dr. Mehta  Cardiology | Status: [CONFIRMED badge]  [Reschedule] [Cancel]  ```  - Each item: 12px radius, border `#E2E8F0`, hover shadow-md  - Padding: lg (16px)  - Margin-bottom: md (12px)**Vitals Trend Chart (below)**- **Chart card** with heading "Your Vitals Trend"- **Tabs:** "Last 30 days" | "90 days" | "All"- **Selectors:** checkboxes for BP, HR, SpO2, Temp, Sugar (toggle series on/off)- **Multi-line chart:** each vital as a colored line, normal-range band shaded (10% role-green)- **Hover tooltip:** shows all vitals at that point- **Legend:** below chart
#### Right Column (4/12 width)**Recent Prescriptions (Card)**- **Title:** "Recent Prescriptions", heading 3- **List:**  ```  RX-20261215-001  Dr. Mehta | Dec 15  5 medicines  [View] [Download PDF]  ```  - Items: 10px radius, border `#E2E8F0`, no hover lift (secondary)  - Each item: 40px height, 12px text  - Icons: 16px right-aligned**Recent Reports (Card below)**- **Same layout** as prescriptions- **Type column:** Lab | Medical | Imaging- **Download icon:** role-green on hover**Health Timeline**- **Timeline component:** vertical line with circles on the left- **Items:** diagnosis (blue), report (green), visit (orange)  ```  🟢 Lab Report     Dec 12     Hemoglobin: 14.5  🟦 Chest X-Ray     Dec 10     Normal  🟠 Dr Visit     Dec 8     Cardiology  ```- **Each circle:** role-color (or type-color)- **Hover:** expand full details## 6.3 DOCTOR DASHBOARD (Blue accent `#0366D6`)### Top Section- **Banner:** subtly gradient blue 10%, xl padding  ```  Dr. Rajesh Mehta, MD  Cardiology | Availability: [Available toggle]    Today: 4 appointments | Completed: 2 | Waiting: 1 | This week: 12  ```

## 6.4 NURSE DASHBOARD (Orange accent `#F59E0B`)

### Top Section
```
Shift: Morning (7 AM - 3 PM) | Ward: ICU | Total Patients: 6

Assigned: 6 | Vitals Due: 3 | Abnormal: 1 | Notes Added: 12
```

### Main Layout (2-column)

#### Left Column (8/12)

**Assigned Patients (Card Grid)**
- **Each patient card:**
  ```
  👤 Ravi Teja | VMH-P-000042
  Bed 12, Room 305
  Condition: [Stable] (green badge)
  Last vitals: 30 min ago
  ⚠️ Alert (if applicable)
  [Record Vitals] [Notes] [View]
  ```
- **Card size:** 1/2 width on desktop, 1/1 on tablet
- **Border left:** orange if needs attention, green if stable
- **Hover:** shadow-md, slightly lift
- **Color-coded:** green (stable), orange (watch), red (critical)

**Patient Care Information**
- **Tabs:** Vitals | Notes | Care Instructions | Condition
- **Vitals tab:**
  - Table format: BP, HR, SpO2, Temp, Sugar, RR, Weight, Pain level
  - Date/time picker for historical view
  - "Record now" button
- **Notes tab:**
  - Chronological list of nursing notes
  - Each note: time + author + content
  - "Add note" form at top
- **Care Instructions tab:**
  - Read-only, from doctor
  - Each instruction: checkmark + instruction text + doctor name
  - "Mark done" tick appears on hover

#### Right Column (4/12)

**Vitals Due Checklist (Card)**
```
Vitals Due:
☐ Ravi Teja (Bed 12)
☐ Priya Singh (Bed 15)
☐ Amit Patel (Bed 18)
[Record Vitals] (button)
```
- **Checkbox:** check marks as vitals are entered
- **Reordering:** drag to prioritize
- **Count badge:** "3" in orange

**Doctor Instructions Feed (Card)**
```
🏥 Dr. Mehta → You
Dec 15, 10:30 AM
"Monitor vitals every 2 hours, report if SpO2 < 95%"
[✓ Mark Done]

🏥 Dr. Singh → You
Dec 15, 09:00 AM
"Patient ready for discharge after 2 PM"
[✓ Mark Done]
```
- **Time-based sort**
- **Author badge:** doctor's initials + name
- **Unread:** bold, slight blue highlight left border

**Notifications (Card)**
- Feed-style same as doctor dashboard

## 6.5 PHARMACIST DASHBOARD (Teal accent `#06B6D4`)

### Top Section
```
Pharmacy Status
Pending Prescriptions: 7 | Dispensed Today: 23 | Low Stock: 4 | Near-Expiry: 2
```

### KPI Row (6 cards)
- Pending Rx
- Dispensed today
- Low-stock items
- Near-expiry (within 90d)
- Expired items
- Inventory value

### Main Layout (2-column)

#### Left Column (8/12)

**Prescription Queue (Table)**
```
┌────────────────────────────────────────────────────────────────────┐
│ Rx ID        | Patient          | Doctor       | Medicines | Time  │
├────────────────────────────────────────────────────────────────────┤
│ RX-20261215-001 │ Ravi Teja (VMH-P-000042) │ Dr. Mehta │ 5 items │ 14:32 │
│                                                     [Verify & Dispense] │
├────────────────────────────────────────────────────────────────────┤
│ RX-20261215-002 │ Priya Singh (VMH-P-000089) │ Dr. Singh │ 3 items │ 14:15 │
│                                                     [Verify & Dispense] │
└────────────────────────────────────────────────────────────────────┘
(Status tags: PENDING, PARTIALLY DISPENSED, DISPENSED)
```
- **Action button:** "Verify & Dispense" opens modal

**Dispensing Modal (Workflow)**
```
┌──────────────────────────────────────┐
│ VERIFY & DISPENSE                    │ (heading 3)
│ Rx ID: RX-20261215-001               │
│ Patient: Ravi Teja                   │
│ Doctor: Dr. Mehta, Cardiology        │
├──────────────────────────────────────┤
│                                      │
│ Medicine Items:                      │
│ 1. Aspirin 500mg                     │
│    Prescribed: 30 units              │
│    Available: ✓ 150 units            │
│    Batch: B2025-001 (Expires: 2028)  │
│    Dispense: [30] units [FEFO auto]  │
│    [Edit]                            │
│                                      │
│ 2. Atorvastatin 20mg                 │
│    Prescribed: 30 units              │
│    Available: ⚠️ 25 units (low)      │
│    Batch: B2025-002 (Expires: 2027)  │
│    Dispense: [25] units (partial)    │
│    Reason: Insufficient stock        │
│    [Mark as partially dispensed]     │
│    [Edit]                            │
│                                      │
│ ⚠️ Warnings:                         │
│ • Partial dispensing for Atorvastatin│
│ • Patient allergic to Penicillin     │
│                                      │
│ [Cancel] [Confirm Dispensing]        │ (primary button, teal)
└──────────────────────────────────────┘
```

**Medicine Consumption Chart (Bar chart below)**
- **Title:** "Top 10 Medicines (Last 30 Days)"
- **Horizontal bars:** medicine name → units dispensed (teal bars)
- **Hover:** show quantity + value

#### Right Column (4/12)

**Alerts (Card)**
```
Low Stock:
🟠 Aspirin 500mg (20 units left)
🟠 Paracetamol (35 units left)

Near-Expiry (within 90 days):
🟡 Ibuprofen Batch B2025-001 (Expires: Feb 2025)
🟡 Vitamin D3 Batch B2025-003 (Expires: Mar 2025)

Expired:
🔴 Cough Syrup (Expired: Dec 5, 2024) [QUARANTINE]
```
- **Each alert:** icon + item + details + action link ("View", "Adjust stock", "Remove")
- **Color-coded:** orange (low), yellow (near-expiry), red (expired)

**Stock by Category (Pie/Donut)**
- **Slices:** antibiotics, painkillers, vitamins, etc.
- **Center (if donut):** total medicines count

**Recent Transactions (Card)**
```
Timestamp       | Type       | Medicine     | Qty | Batch
2024-12-15 14:32 | DISPENSED | Aspirin 500mg | 30 | B2025-001
2024-12-15 14:15 | RECEIVED | Paracetamol  | 500 | B2025-002
2024-12-15 13:45 | ADJUSTED | Ibuprofen | -5 | (Expiry)
```
- **Scroll:** most recent at top
- **Icons:** arrow-down (received), arrow-right (dispensed), alert (adjusted)

## 6.6 ADMIN DASHBOARD (Red accent `#EF4444`)

### KPI Section (Two rows, 6 + 6 cards)

**Row 1:**
- Total patients (with trend ↑ X%)
- New patients (30d)
- Active patients
- Doctors
- Nurses
- Pharmacists

**Row 2:**
- Today's appointments
- Pending appointments
- Completed appointments
- Cancelled appointments
- Low-stock medicines
- Expired medicines

**Each card:** KPI style with role-accent metric + sparkline

### Main Analytics Section (Filters Sticky on top)

**Global Filter Bar:**
```
┌──────────────────────────────────────────────────────────────────┐
│ Date Range: [Dec 1 - Dec 15, 2024] [Calendar]                   │
│ Department: [All ▼] | Doctor: [All ▼] | Status: [All ▼]        │
│                             [Apply Filters]  [Reset]             │
└──────────────────────────────────────────────────────────────────┘
```

### Chart Grid (2-column responsive)

**Charts to display:**
1. **Patient Registrations (Area/Line):** over time (daily/weekly/monthly toggle)
2. **Appointments by Period (Bar):** appointments per day/week/month (grouped: pending/completed/cancelled)
3. **Appointment Status Split (Donut):** percentages confirmed, completed, cancelled, no-show
4. **Department-wise Patients (Horizontal Bar):** each department → patient count
5. **Age/Gender Distribution (Grouped Bar or Population Pyramid):**
   - Age groups: 0-12, 13-18, 19-30, 31-45, 46-60, 60+
   - Gender: M / F
6. **Doctor Workload (Bar):** appointments per doctor (last 30 days)
7. **Pharmacy Stock Health (Stacked Bar):** medicines by status: OK (green), Low (orange), Near-expiry (yellow), Expired (red)
8. **Service Utilization (Multi-bar):** consultations, lab reports, dispensing counts
9. **ML Predictions (custom):** confusion matrix heatmap, ROC curve, feature importance bar, risk-band distribution
10. **Hospital Activity Feed (Timeline):** recent events (login, user created, prescription issued, etc.)

**Each chart card:**
- Title, subtitle, role-colored accent
- Download CSV button top-right
- Filter tags applicable to chart (date, department, etc.)
- Tooltip on hover, legend below

### Widget Configuration (For Admin)
- **Button:** "Configure Dashboard"
- **Modal:** toggle visibility of each widget (checkbox list)
- **Drag-to-reorder:** (optional, saves per admin)
- **Reset to default:** link

# 7. RESPONSIVE DESIGN

### Breakpoints
- **Mobile:** <640px (1 column, bottom nav)
- **Tablet:** 640px - 1024px (2 columns, side drawer nav)
- **Desktop:** >1024px (full layout, left sidebar)

### Sidebar Behavior
- **Desktop:** always visible, collapsible to icons (64px)
- **Tablet:** drawer, swipe-in from left or hamburger menu
- **Mobile:** full-screen drawer, dismiss on route change

### Tables on Mobile
- Transform into stacked cards:
  ```
  ┌──────────────────────────┐
  │ Name: Ravi Teja          │
  │ Date: Dec 15, 2024       │
  │ Status: [CONFIRMED]      │
  │ Doctor: Dr. Mehta        │
  │ [Action buttons]         │
  └──────────────────────────┘
  ```

### Grid Adjustments
- **Desktop:** 12 columns, 2-3 columns per card (adjusting widths)
- **Tablet:** 12 columns, full-width or 2 per row
- **Mobile:** 4 columns (12/4 = 3), full-width stacking

# 8. ANIMATIONS & MICRO-INTERACTIONS

### Transitions (Global)
```css
transition: all 0.2s ease-in-out  /* buttons, hovers */
transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1)  /* modals, page changes */
```

### Specific Animations
- **Fade-in on load:** 200ms ease-out (content)
- **Slide-in (modal):** from bottom, 300ms ease-out
- **Slide-in (drawer):** from right, 300ms ease-out
- **Spin (loader):** 1s linear infinite
- **Pulse (skeleton):** opacity 0.5 -> 1 -> 0.5, 2s ease-in-out infinite
- **Scale (button click):** 0.98x briefly, snap back 200ms
- **Bounce (notification toast):** slide-in with spring (elastic easing)
- **Shimmer (loading skeleton):** left-to-right gradient sweep, 2s infinite

### Interactions
- **Hover (buttons):** shadow lifts, color shifts 5% darker
- **Focus (inputs):** ring appears, border color shifts to primary
- **Click (cards):** brief scale-down (0.99x), lift shadow
- **Success (form submit):** button shows checkmark briefly (1s), color flashes green
- **Error (form submit):** input shakes 200ms (3 shakes), border pulses red)

# 9. IMAGERY & ICONS

### Icons
- **Source:** lucide-react (24px default, scalable)
- **Color:** inherit text color, or role-accent for highlights
- **Usage:**
  - Navigation (20px)
  - Buttons (20px left of text)
  - Cards (32px for KPI, 24px for list items)
  - Status badges (16px)

### Illustrations (Empty states, onboarding)
- **Style:** line-art, minimal, professional
- **Color:** dual-tone (primary + muted), not full rainbow
- **Size:** 120x120px for empty cards
- **Examples:** appointment calendar, medicine bottle, doctor visit, etc.

### Photography (if any)
- **Doctor avatars:** headshots, professional background, consistent lighting
- **Hospital imagery:** modern, clean, welcoming (not stock cliché)
- **Branding:** logo + hospital name, consistent placement

# 10. ACCESSIBILITY

### Color
- **Never rely on color alone** for meaning. Always pair with icon/label/text.
  - ❌ "Red total" (patients don't know why)
  - ✅ "🔴 Cancelled: 5 appointments"

### Typography
- **Min 14px** for body text
- **Line-height 1.5** for readability
- **Contrast:** text ≥ 4.5:1 ratio (WCAG AA), headings ≥ 3:1

### Interaction
- **Keyboard navigation:** Tab through all buttons/links/inputs, Enter/Space to activate
- **Focus indicator:** 3px ring in primary color, offset 2px
- **Skip link:** hidden until focused, skips to main content

### Alternative text
- **Icon buttons:** aria-label (e.g., "Delete appointment")
- **Images:** alt text (e.g., "Dr. Mehta's headshot")
- **Charts:** aria-label summary (e.g., "Appointments increased 15% this month")

### Forms
- **Labels:** always present, for attribute linked to input id
- **Error messages:** tied to input via aria-describedby
- **Required fields:** * indicator + aria-required="true"

### Readability
- **Dyslexia-friendly font:** Inter works well (humanist, open letterforms)
- **Avoid all-caps** (harder to scan)
- **Ample line-height:** 1.5 or higher

# 11. DESIGN CHECKLIST FOR CLINE

When building each dashboard/feature, ensure:

- [ ] **Color**: all role-accent colors applied consistently (sidebar active, KPI metrics, key buttons)
- [ ] **Typography**: headings are bold and sized correctly, body is 14px, captions are 12px
- [ ] **Spacing**: cards use lg/xl padding, gutters are 24px, grid is 12-column
- [ ] **Buttons**: primary = gradient blue-to-teal, secondary = light blue, hover states visible
- [ ] **Cards**: white bg, 12px radius, 1px border, shadow-sm, hover shadow-md
- [ ] **KPI Cards**: metric in 48px bold, sparkline optional, delta in caption
- [ ] **Forms**: labels above, inputs 44px tall, focus ring visible, error messages present
- [ ] **Tables**: header muted bg, rows striped (every other), hover lift
- [ ] **Empty states**: illustration + headline + CTA button
- [ ] **Loading**: skeleton or spinner with breathing animation
- [ ] **Modals**: backdrop blur, card shadow-xl, close button on header
- [ ] **Accessibility**: focus rings, keyboard nav, alt text, ≥ 4.5:1 contrast
- [ ] **Responsive**: test at 375px (mobile), 768px (tablet), 1440px (desktop)
- [ ] **Animations:** buttons ease 0.2s, modals ease 0.3s, smooth not jaky

# 12. FINAL THEME EXPORT (Tailwind Config)

```javascript
// tailwind.config.js
export default {
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#DCF5F3',
          100: '#BCEAE6',
          400: '#28C7C0',
          500: '#12A79E',
          600: '#0F8F87',
          700: '#0B6F69',
          900: '#071A24',
        },
        navy: {
          700: '#16405C',
          800: '#0F2E42',
          900: '#0A2233',
          950: '#071A24',
        },
        teal: {
          400: '#28C7C0',
          500: '#12A79E',
          600: '#0F8F87',
          700: '#0B6F69',
        },
        success: '#15803D',
        warning: '#D97706',
        danger: '#DC2626',
        info: '#2563EB',
        neutral: {
          50: '#F4F8FA',
          100: '#F0F5F8',
          200: '#DFE8ED',
          300: '#CBD9E1',
          600: '#5F7787',
          900: '#10232E',
        },
        patient: '#10B981',
        doctor: '#0F8F87',
        nurse: '#F59E0B',
        pharmacist: '#06B6D4',
        admin: '#EF4444',
      },
      fontSize: {
        xs: ['11px', '16px'],
        sm: ['12px', '18px'],
        base: ['14px', '22px'],
        lg: ['16px', '24px'],
        xl: ['20px', '28px'],
        '2xl': ['24px', '32px'],
        '3xl': ['32px', '40px'],
        '4xl': ['40px', '48px'],
        '5xl': ['60px', '72px'],
      },
      spacing: {
        xs: '4px',
        sm: '8px',
        md: '12px',
        lg: '16px',
        xl: '24px',
        '2xl': '32px',
        '3xl': '48px',
        '4xl': '64px',
      },
      borderRadius: {
        sm: '6px',
        base: '8px',
        lg: '12px',
        full: '999px',
      },
      boxShadow: {
        sm: '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
        base: '0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06)',
        md: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
        lg: '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)',
        xl: '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)',
        '2xl': '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
      },
      animation: {
        spin: 'spin 1s linear infinite',
        pulse: 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        bounce: 'bounce 1s infinite',
        shimmer: 'shimmer 2s infinite',
      },
      keyframes: {
        shimmer: {
          '0%': { backgroundPosition: '-1000px 0' },
          '100%': { backgroundPosition: '1000px 0' },
        },
      },
    },
  },
};
```

# 13. HOW TO USE THIS PROMPT WITH CLINE

1. **Save this entire file** as `docs/DESIGN_PROMPT.md` in your project.
2. **Start a new Cline task** with:
   ```
   "You are a React/Tailwind designer for Vighnaharta HMS. Read docs/DESIGN_PROMPT.md fully, then tell me which dashboard you're designing (patient/doctor/nurse/pharmacist/admin) and I'll specify the page. Build it exactly to spec: colors, typography, spacing, components, accessibility, responsive. Use only Tailwind and lucide-react icons (no external images). Test on mobile 375px, tablet 768px, desktop 1440px."
   ```
3. **Paste the section number** (e.g., "6.2 PATIENT DASHBOARD") to focus Cline on that specific design.
4. **Iterate:** Cline builds, you review screenshots, feedback, repeat.

---

**Done!** This is a complete, production-ready design system for Vighnaharta HMS. Every color, spacing, animation, and component is specified so Cline (or any developer) can build it consistently across all 5 role dashboards.

If you want adjustments to the color palette, fonts, or layout, just say so—I'll update this prompt and you re-run the Cline tasks.
