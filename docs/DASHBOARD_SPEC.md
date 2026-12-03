# DASHBOARD SPEC: design system and the dashboard for each login

## 1. Design system (applies to all roles)

**Feel:** clean, calm, clinical but warm. Lots of white space, soft cards, clear hierarchy. Not cluttered. Looks like a real hospital product.

**Layout shell (all roles)**
- Left sidebar (240px, collapsible to icons; drawer on mobile): logo + hospital name on top, role-specific nav, user card + logout at the bottom.
- Top bar: page title + breadcrumb, global search (role-scoped), notification bell with unread badge and dropdown, chatbot button (patients; also visible to others if enabled by admin), user avatar menu.
- Content area: max width 1440px, 24px gutters, 12-column grid. Cards use 12px radius, 1px soft border, subtle shadow.
- Breakpoints: mobile <640 (sidebar becomes a bottom/drawer nav, tables become stacked cards), tablet 640 to 1024, desktop >1024.

**Colors (from the project flowchart)**
- Neutral base: background `#F5F8FC`, surface `#FFFFFF`, border `#E3EAF3`, text `#1B2A41`, muted `#6B7A90`.
- Brand primary (hospital blue) `#1565C0`, light `#E8F1FB`.
- Role accents (used for sidebar active state, header strip, key buttons, chart primary series):
  - Patient: green `#2E9E5B` / light `#E9F7EF`
  - Doctor: blue `#1E6FD9` / light `#E8F1FB`
  - Nurse: orange `#F28C1B` / light `#FFF3E3`
  - Pharmacist: teal `#119C94` / light `#E3F6F4`
  - Admin: red `#D64545` / light `#FDECEC`
- Status colors: success `#2E9E5B`, warning `#F2A100`, danger `#D64545`, info `#1E6FD9`. Never rely on color alone: always pair it with an icon or label.
- Define as CSS variables + Tailwind theme tokens. Support light mode now; build tokens so dark mode can be added later.

**Typography:** Inter (bundled locally via `@fontsource/inter`). Sizes: page title 24/32 semibold, card title 16/24 semibold, body 14/22, small 12/18, KPI number 28/36 bold.

**Core components to build once and reuse:** AppShell, Sidebar, Topbar, KpiCard (icon, label, value, delta vs previous period, sparkline optional), DataTable (sort, filter, pagination, column toggle, row actions, empty state, skeleton), FormField set (with inline validation), Modal/Drawer, Tabs, Badge/StatusPill, Toast, ConfirmDialog, DateRangePicker, FilterBar, ChartCard (title, subtitle, filters, download PNG/CSV, loading/empty/error), Timeline, Stepper, FileUpload, Avatar, Disclaimer banner.

**States everywhere:** skeleton loading, friendly empty states with a call to action, inline form errors, toast on success/failure, retry on network error, confirm before destructive actions.

**Accessibility:** WCAG AA contrast, keyboard navigation, visible focus rings, aria labels on icon buttons, charts with a data-table fallback.

**Chart rules (Recharts):** consistent palette, tooltips, legends, responsive containers, axes labeled with units, "Download CSV" on each chart card, and the same filter bar semantics across pages.

## 2. Login / Registration screen (all roles)
- Split layout: left = hospital branding panel (logo, name, tagline, soft blue gradient, small trust badges: Secure & Safe Data, Data Privacy, Role Based Access). Right = form card.
- Tabs: Login | Patient Registration.
- Login: identifier field (username / email / mobile), password with show/hide, "Forgot password?" link, submit with loading state. After login the user is routed automatically to their role dashboard (the "Role Selection" step in the flowchart is automatic from the account's role; admins can also open a "View as" preview only if explicitly enabled in settings).
- Patient registration: name, DOB, gender, mobile, email, address, blood group, emergency contact, password + confirm, consent checkbox. On success show the generated Patient ID.
- Forgot password flow: enter identifier -> OTP screen (6 boxes, resend timer 30s) -> new password screen with strength meter.
- Friendly errors ("That password doesn't match this account. Try again or reset it."), lockout message with remaining time.

## 3. PATIENT dashboard (green accent)

**Sidebar:** Dashboard, Appointments, Medical Records, Prescriptions, Reports, Vitals, Notifications, AI Assistant, Profile.

**Home (top to bottom):**
1. Welcome header: "Good morning, {name}" + Patient ID chip + quick action buttons (Book Appointment, Ask AI Assistant).
2. KPI row (4 cards): Next appointment (date/time/doctor, countdown), Active prescriptions, New reports, Last recorded vitals status.
3. Left column (8/12): "Upcoming appointments" card list with status pills (Pending, Confirmed, Completed, Cancelled, Rescheduled) and Reschedule / Cancel actions. Below it, "Vitals trend" mini line chart (BP, heart rate, SpO2, sugar, selectable) with a 30/90/180-day toggle.
4. Right column (4/12): Recent prescriptions (download icon), Recent reports (download icon), Health timeline (visits, diagnoses, reports in date order).
5. Floating AI Assistant button (bottom-right) opening a chat drawer.

**Pages:**
- Book Appointment: 4-step stepper. (1) Department, (2) Doctor (cards with photo, specialization, experience, next available), (3) Date + time-slot grid (available / booked / past disabled), (4) Reason + confirm. Confirmation screen with Appointment ID and an "Add to calendar (.ics)" download.
- Appointments: tabs Upcoming / Past / Cancelled, table + detail drawer, reschedule modal reusing the slot picker.
- Medical Records: diagnosis history timeline, filter by year/doctor, detail view (diagnosis, doctor's advice, follow-up date). Never shows internal clinical notes marked private.
- Prescriptions: list with status (Issued / Dispensed / Partially dispensed), detail view with medicine table (name, dosage, frequency, duration, quantity), "Download PDF".
- Reports: list of lab/medical reports with type, date, doctor; preview and download.
- Vitals: full history table + charts (line charts per vital with normal-range shaded band), date filter.
- AI Assistant: full-page chat plus the floating drawer. See the chatbot spec in phase 12.

## 4. DOCTOR dashboard (blue accent)

**Sidebar:** Dashboard, Appointments, Patients, Consultation, Prescriptions, Reports, Analytics, Notifications, Profile.

**Home:**
1. Header: doctor name, specialization, department, availability toggle (Available / On leave).
2. KPI row (5): Today's appointments, Completed today, Waiting (checked-in), Upcoming this week, Follow-ups due.
3. Main (8/12): "Today's schedule" timeline (time, patient name + ID, reason, status, "Start consultation" button). Below, "Appointments per day (last 14 days)" bar chart.
4. Side (4/12): Follow-up reminders, Newly assigned / recently seen patients, Notifications, and "Patient risk watchlist" (shown only if the ML result is authorized; label "Decision support only").

**Consultation workspace (the most important screen):** a 3-panel layout.
- Left: patient summary card (ID, age, gender, blood group, allergies highlighted in red, chronic conditions), tabs for History, Past diagnoses, Past prescriptions, Reports.
- Center: SOAP-style form: Symptoms, Clinical observations, Diagnosis (search + free text), Doctor notes, Follow-up date, Upload report. Autosave draft.
- Right: Latest vitals with mini trends, plus a Prescription builder: add multiple medicine rows (medicine autocomplete from inventory with stock indicator, dosage, frequency, duration, quantity, instructions), drug-allergy warning, "Save & issue prescription". Issuing creates a notification to the patient and the pharmacist.
- Sticky footer: Save draft | Complete consultation.

**Pages:** Patients (search by name/ID/mobile, only authorized patients), Patient detail (history + vitals trends + reports), Prescriptions (list, view, reprint), Analytics (authorized charts: own patient load, diagnosis mix, no-show risk summary).

## 5. NURSE dashboard (orange accent)

**Sidebar:** Dashboard, Assigned Patients, Vitals Entry, Nursing Notes, Care Instructions, Notifications, Profile.

**Home:**
1. Header with ward/shift info.
2. KPI row (4): Assigned patients, Vitals due now, Abnormal vitals flagged, Notes added today.
3. Main: "Assigned patients" card grid (name, ID, bed/room, condition badge: Stable / Watch / Critical, last vitals time, quick "Record vitals" button). Sort by "needs attention first".
4. Side: "Vitals due" checklist, "Doctor instructions" feed (read-only, shows the instruction, author and time, with a "Mark done" tick), Notifications.

**Vitals entry form:** Temperature, Blood pressure (systolic/diastolic), Heart rate, SpO2, Respiratory rate, Weight, Height (auto-BMI), Blood sugar, Pain level (0 to 10 slider with faces), date/time (default now). Live validation with plausible ranges and unit labels. Out-of-range values are highlighted with an "Abnormal" tag and require confirm. Save triggers a trend refresh.

**Patient care page:** header with patient summary, tabs Vitals (table + trend graphs with normal bands), Notes (add nursing note, chronological list), Condition update (status dropdown + remarks), Instructions (from doctor).

## 6. PHARMACIST dashboard (teal accent)

**Sidebar:** Dashboard, Prescriptions Queue, Dispensing, Inventory, Alerts, Transactions, Reports, Notifications, Profile.

**Home:**
1. KPI row (6): Pending prescriptions, Dispensed today, Low-stock items, Near-expiry (within 90 days), Expired items, Inventory value.
2. Main: "Prescription queue" table (Rx ID, patient, doctor, items, time, status, "Verify & dispense"). Chart: "Medicine consumption (top 10, last 30 days)" horizontal bar.
3. Side: Alerts panel (Low stock / Near expiry / Expired, each with a "View" link), Stock by category donut, Recent transactions.

**Dispensing screen:** prescription header, line items with required vs available quantity and batch selection (FEFO: earliest expiry first auto-suggested), warnings for insufficient/expired stock, partial dispensing allowed, confirm dialog, success state. On confirm: deduct inventory atomically in one DB transaction, write an inventory transaction row, update the prescription status, notify the patient, write the audit log.

**Inventory:** table with search, filter (category, supplier, status, expiry), sort, column toggle, row color/icon for low/expiring/expired. Add/Edit medicine drawer with all fields (name, generic name, manufacturer, supplier, batch no., quantity, purchase price, selling price, mfg date, expiry date, minimum stock level). Stock adjustment with reason. Import CSV (optional).

**Transactions and Reports:** ledger (type: received / dispensed / adjusted / expired write-off, qty, batch, user, time). Reports: inventory, low-stock, expiry, dispensing. Each has a PDF button.

## 7. ADMIN dashboard (red accent)

**Sidebar (grouped):**
- Overview: Dashboard
- People: Users, Patients, Doctors, Nurses, Pharmacists
- Hospital: Departments, Schedules and Availability, Appointments
- Pharmacy: Pharmacy Monitor
- Insights: Reports, Analytics, ML Predictions
- System: Audit Logs, Notifications, Settings

**Home (KPI + analytics):**
1. KPI row 1 (6 cards, each with delta vs previous period): Total patients, New patients (30d), Active patients, Doctors, Nurses, Pharmacists.
2. KPI row 2 (6 cards): Today's appointments, Pending, Completed, Cancelled, Low-stock medicines, Expired medicines.
3. Chart grid (filters: date range, department, doctor):
   - Patient registrations over time (area line)
   - Appointments by day/week/month (bar with toggle)
   - Appointment status split (donut)
   - Department-wise patients (horizontal bar)
   - Age-group and gender distribution (grouped bar or population pyramid)
   - Doctor workload (bar: appointments per doctor)
   - Pharmacy stock health (stacked bar: OK / low / near-expiry / expired)
   - Top consumed medicines
   - Service utilization (consultations, lab reports, dispensing counts)
   - No-show risk summary from the ML model (with the decision-support disclaimer)
4. Right rail or bottom: Recent activity feed (from audit logs), System alerts, Quick actions (Add user, Add department, Generate report).
5. Dashboard configuration: admin can show/hide and reorder widgets (stored per admin in the DB).

**Management pages:** Users (create doctor/nurse/pharmacist accounts, assign role, activate/deactivate, reset password, auto-generated ID shown on creation), Departments (CRUD, head doctor), Schedules (weekly availability grid per doctor, slot duration, leave days), Appointments (monitor all, filter, reassign, cancel), Pharmacy Monitor (read-only inventory and dispensing overview with alerts), Reports (pick type + range -> preview -> PDF download), Audit Logs (filter by user, action, date, entity; export CSV; read-only), Settings (branding, contact details, appointment rules, alert thresholds, notification toggles, chatbot toggle and model status, ML retrain button).



