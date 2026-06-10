# TienAnh Dashboard — Software Requirements Specification (SRS)

**Version:** 1.0
**Date:** 2026-04-26
**Author:** Agent (via Brainstorming)
**Status:** Draft

---

## 1. Project Overview

### 1.1 Project Name

**TienAnh Dashboard** — Personal Finance Tracking Dashboard

### 1.2 Project Type

Single-user web application for personal income/expense tracking.

### 1.3 Core Functionality

A centralized, web-based dashboard that replaces the current per-day CSV file workflow. Users enter income ("Thu") and expense ("Chi") transactions through a single form; all data is stored in one unified database. The dashboard displays daily/weekly/monthly summaries and allows filtering and searching across all historical data.

### 1.4 Target Users

- Single user (owner) managing personal business transactions.
- Daily transaction volume: up to ~50 transactions/day.
- Long-term usage (multi-year dataset expected).
- Requires mobile access for data entry while on the go.

### 1.5 Non-Goals

- No multi-user support.
- No payment method tracking.
- No category/tag management beyond the 8 core columns.
- No separate notes field — notes are embedded within the "Link hàng" column.

---

## 2. Technical Stack

### 2.1 Frontend & Backend

- **Framework:** Streamlit (Python)
- **Database:** SQLite
- **Hosting:** Self-hosted on VPS (24/7 availability)

### 2.2 Data Model

Single table `transactions`:


| Column       | Type                | Description                                      |
| ------------ | ------------------- | ------------------------------------------------ |
| `id`         | INTEGER PRIMARY KEY | Auto-increment row ID                            |
| `date`       | DATE                | Transaction date (defaults to today)             |
| `type`       | TEXT                | `"THU"` (income) or `"CHI"` (expense)            |
| `link`       | TEXT                | Product link or embedded notes                   |
| `partner`    | TEXT                | Source name (supplier for CHI, customer for THU) |
| `item`       | TEXT                | Product/service name                             |
| `quantity`   | REAL                | Quantity                                         |
| `unit_price` | REAL                | Price per unit                                   |
| `total`      | REAL                | Computed: quantity × unit_price                  |


### 2.3 Key Design Decisions

- **Single table:** No separate tables for income/expense. The `type` column differentiates them.
- **Auto-computed total:** `total` is always `quantity × unit_price` — never stored as user input.
- **Date defaults to today:** The date picker defaults to the current date; backdating is allowed for corrections.
- **Link = notes:** The `link` column holds both the product URL and any notes. No separate notes column.

---

## 3. UI/UX Specification

### 3.1 Layout

The application uses a **single-page layout** with the following regions (top to bottom):

```
┌──────────────────────────────────────────────────────┐
│  HEADER: App title "TienAnh Dashboard"               │
├──────────────────────────────────────────────────────┤
│  SUMMARY CARDS: [Tổng Thu] [Tổng Chi] [Lợi nhuận]   │
├──────────────────────────────────────────────────────┤
│  FILTER BAR: [Hôm nay] [7 ngày] [Tháng] [Tùy chọn] │
│              [Date picker] [🔍 Search input]        │
├─────────────────────┬────────────────────────────────┤
│  INPUT FORM (340px) │  DATA TABLE (flex)             │
│                     │                                 │
│  [THU / CHI toggle] │  Sortable columns:             │
│  - Link hàng        │  Date | Type | Partner |       │
│  - Tên đối tác      │  Item | Qty | Price | Total   │
│  - Tên hàng         │                                │
│  - Số lượng         │  Pagination (20 rows/page)    │
│  - Đơn giá          │                                │
│  - Thành tiền (auto)│  Row actions: Edit / Delete    │
│  [💾 LƯU GIAO DỊCH] │                                │
└─────────────────────┴────────────────────────────────┘
```

**Responsive behavior:**

- On screens < 768px: the two-column layout stacks vertically. The input form appears above the data table.
- Form fields: full-width inputs with appropriate touch targets for mobile.

### 3.2 Visual Design


| Element             | Value                                          |
| ------------------- | ---------------------------------------------- |
| Font family         | System default (sans-serif)                    |
| Primary text        | #1f2937 (dark gray)                            |
| Background          | #ffffff                                        |
| Card background     | #f9fafb                                        |
| THU (income) color  | #065f46 (green) on #d1fae5 background          |
| CHI (expense) color | #991b1b (red) on #fee2e2 background            |
| Profit color        | #1e40af (blue) on #dbeafe background           |
| Accent / CTA button | #1f2937 (near-black)                           |
| Border              | #e5e7eb                                        |
| Date format         | DD/MM/YYYY (Vietnamese standard)               |
| Number format       | Locale-formatted with commas (e.g., 1,500,000) |


### 3.3 Components

#### Summary Cards (3 cards)

- **Tổng Thu:** Sum of all `total` where `type = "THU"` for the selected period.
- **Tổng Chi:** Sum of all `total` where `type = "CHI"` for the selected period.
- **Lợi nhuận:** `Tổng Thu − Tổng Chi`. Displayed in blue. If negative, display in red.

#### Filter Bar

- Preset buttons: "Hôm nay", "7 ngày", "Tháng"
- Custom date range: two date pickers (start, end)
- Text search: filters across `partner`, `item`, and `link` columns

#### Input Form

- **Type toggle:** Two buttons — "⬇ CHI" and "⬆ THU". Active state uses colored background + border. Default: CHI.
- **Fields:**
  - Link hàng / Ghi chú (text, optional)
  - Tên nguồn / Khách hàng (text, required)
  - Tên hàng (text, required)
  - Số lượng (number, required, min: 0)
  - Đơn giá (number, required, min: 0)
- **Auto-calculated:** Thành tiền = Số lượng × Đơn giá (display only, not editable)
- **Save button:** "💾 LƯU GIAO DỊCH". On click: validates required fields, saves to DB, clears form, refreshes table.

#### Data Table

- Columns: Ngày | Loại | Tên đối tác | Hàng | SL | Đơn giá | Thành tiền
- Type column: colored badge ("THU" green, "CHI" red)
- Clickable column headers for sorting (asc/desc)
- Pagination: 20 rows per page
- Row actions: Edit (pencil icon), Delete (trash icon) — appear on hover
- Empty state: "Chưa có giao dịch nào trong khoảng thời gian này."

#### Edit Modal

- Pre-populated form identical to the input form
- "Cập nhật" (Update) and "Hủy" (Cancel) buttons
- Type can be changed during edit

---

## 4. Functional Requirements

### 4.1 Core Features


| ID  | Feature                                | Priority |
| --- | -------------------------------------- | -------- |
| F1  | Add new transaction (Thu or Chi)       | Must     |
| F2  | Auto-calculate total on input          | Must     |
| F3  | View all transactions in table         | Must     |
| F4  | Filter by date range (preset + custom) | Must     |
| F5  | Search across partner, item, link      | Must     |
| F6  | Summary cards (Thu, Chi, Profit)       | Must     |
| F7  | Edit existing transaction              | Must     |
| F8  | Delete transaction                     | Must     |
| F9  | Pagination (20 rows/page)              | Must     |
| F10 | Column sorting                         | Should   |
| F11 | Responsive mobile layout               | Should   |


### 4.2 User Interactions & Flows

**Add Transaction Flow:**

1. User selects "THU" or "CHI" via toggle
2. User fills in partner, item, quantity, unit_price (and optionally link)
3. System auto-displays Thành tiền in real-time
4. User clicks "LƯU GIAO DỊCH"
5. System validates required fields
6. On success: save to DB, show success toast, clear form, refresh table and summary cards
7. On validation error: highlight missing fields in red

**Filter Flow:**

1. User clicks preset ("Hôm nay" / "7 ngày" / "Tháng") OR selects custom date range
2. Table filters immediately to matching rows
3. Summary cards recalculate for the filtered period
4. Search input further filters the already-filtered result

**Edit Flow:**

1. User hovers over a table row → Edit icon appears
2. User clicks Edit → modal opens with pre-filled form
3. User modifies fields → clicks "Cập nhật"
4. System updates DB → closes modal → refreshes table and summary cards

**Delete Flow:**

1. User hovers over a table row → Delete icon appears
2. User clicks Delete → confirmation prompt ("Xóa giao dịch này?")
3. User confirms → row deleted → table and summary cards refresh

### 4.3 Data Handling

- **Persistence:** SQLite database file stored on VPS filesystem.
- **Auto-date:** If date field is left empty on form submission, default to current date.
- **Auto-total:** Never accept user input for `total` column; always compute from quantity × unit_price.
- **Number storage:** Store as REAL. Display with locale-formatted thousands separators.
- **Export:** Not in V1 scope.

### 4.4 Edge Cases


| Scenario                            | Handling                                             |
| ----------------------------------- | ---------------------------------------------------- |
| quantity = 0 or unit_price = 0      | Allow saving; total = 0                              |
| All fields empty except type        | Block save; show validation error                    |
| Very long text in link/partner/item | Truncate display with ellipsis; full text in tooltip |
| No transactions in selected period  | Show empty state message                             |
| Negative profit                     | Display in red with minus sign                       |
| Quantity is decimal (e.g., 2.5)     | Allow; format to 2 decimal places                    |
| Edit changes type from CHI to THU   | Update database, recalculate summary                 |


---

## 5. System Architecture

```
┌─────────────┐     HTTPS      ┌─────────────────┐
│   Browser   │ ←─────────────→ │  VPS Server     │
│  (Mobile /  │                │                 │
│   Desktop)  │                │  ┌───────────┐  │
└─────────────┘                │  │  Streamlit │  │
                               │  │  App       │  │
                               │  └─────┬─────┘  │
                               │        │         │
                               │  ┌─────▼─────┐  │
                               │  │  SQLite   │  │
                               │  │  DB file  │  │
                               │  └───────────┘  │
                               └─────────────────┘
```

- Streamlit handles both frontend (HTML/CSS rendering) and backend (Python business logic) in a single process.
- SQLite file stored on VPS disk (e.g., `/opt/tienanh/data/tienanh.db`).
- No separate API layer — Streamlit's native data flow.
- Deployment via Docker container on VPS for easy management.

---

## 6. Deployment Plan


| Component     | Tool                                 |
| ------------- | ------------------------------------ |
| App           | Streamlit (Python)                   |
| Container     | Docker + Docker Compose              |
| Database      | SQLite file on mounted volume        |
| Reverse proxy | Nginx (SSL termination)              |
| VPS           | Ubuntu/Debian server (user-provided) |


**Directory structure on VPS:**

```
/opt/tienanh/
├── docker-compose.yml
├── Dockerfile
├── app/
│   └── app.py          # Main Streamlit application
│   └── database.py     # SQLite connection & queries
│   └── utils.py        # Formatting, helpers
└── data/
    └── tienanh.db      # SQLite database file
```

---

## 7. Out of Scope (V1)

- User authentication (single user, local network / private VPS access)
- Data export (CSV, Excel)
- Charts / graphs
- Recurring transactions
- Budget alerts
- Multi-currency support
- Cloud backup (manual SQLite backup only)

---

## 8. Acceptance Criteria


| ID   | Criterion                                                              | Verification    |
| ---- | ---------------------------------------------------------------------- | --------------- |
| AC1  | User can add a CHI transaction and see it appear in the table          | Manual test     |
| AC2  | User can add a THU transaction and see it appear in the table          | Manual test     |
| AC3  | "Thành tiền" auto-calculates as quantity × unit_price                  | Manual test     |
| AC4  | Summary cards reflect correct sums for the selected period             | Manual test     |
| AC5  | Date filter ("Hôm nay", "7 ngày", "Tháng") filters the table correctly | Manual test     |
| AC6  | Custom date range filter works correctly                               | Manual test     |
| AC7  | Search filters rows by partner, item, or link text                     | Manual test     |
| AC8  | Edit updates the row and refreshes summary cards                       | Manual test     |
| AC9  | Delete removes the row after confirmation                              | Manual test     |
| AC10 | Pagination works (20 rows per page)                                    | Manual test     |
| AC11 | Layout stacks correctly on mobile (< 768px)                            | Manual test     |
| AC12 | App runs on VPS via Docker without errors                              | Deployment test |


