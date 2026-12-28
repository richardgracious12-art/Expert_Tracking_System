# SmartSpend AI - Screen Specifications

This document outlines the detailed specifications for all application screens, following the [UI/UX Guidelines](UI_UX_GUIDELINES.md).

## Table of Contents

1. [Landing Page](#1-landing-page)
2. [Authentication Flow](#2-authentication-flow)
3. [Onboarding Flow](#3-onboarding-flow)
4. [Dashboard](#4-dashboard)
5. [Transactions](#5-transactions)
6. [Budgets](#6-budgets)
7. [Goals](#7-goals)
8. [Reports](#8-reports)
9. [Settings](#9-settings)
10. [AI Assistant](#10-ai-assistant)
11. [Mobile Specifics](#11-mobile-specifics)
12. [Accessibility Audit](#12-accessibility-audit)

---

## 1. Landing Page

### Layout
- **Header**: Sticky, transparent-to-solid transition on scroll. Logo (left), Nav links (center), CTA "Sign Up" (right).
- **Hero Section**: 
  - Title (h1, 4xl, bold, slate-900): "Financial clarity in seconds."
  - Subtitle (text-lg, slate-600): "SmartSpend AI automates your tracking so you can focus on saving."
  - CTA (primary-500): "Get Started Free"
  - Visual: Mockup of dashboard on laptop/phone.
- **Features**: 3-column layout (mobile stacked), each with an icon (primary-500), title (text-xl), and description (text-base).
- **Social Proof**: "Used by 10,000+ happy savers" with 5-star icons.
- **Footer**: Link groups, legal, social.

### Interactions
- "Get Started" buttons lead to `/signup`.
- Feature icons have subtle hover scale (1.05x).

### Responsive
- Mobile: 1 column layout, hero title resized to text-3xl, feature icons centered.
- Desktop: 3-column feature layout, hero visual alongside content.

---

## 2. Authentication Flow

### Sign In / Sign Up Card
- **Dimensions**: Max-width 400px, centered.
- **Components**:
  - Logo.
  - Title: "Welcome back" / "Create account".
  - Social Auth: Google Button (Outline variant).
  - Divider: "or".
  - Fields: Email, Password.
  - CTA: Primary button.
  - Footer link: "Don't have an account? Sign up" / "Already have an account? Sign in".
- **States**:
  - Loading: Button shows spinner, disabled.
  - Error: Below field, red text-sm.
- **Accessibility**: All fields have associated `<label>` or `aria-label`. Focus ring on all interactive elements.

### Forgot Password Screen
- **Layout**: Same centered card pattern (max-width 400px).
- **Components**:
  - Title: "Reset your password".
  - Description: "Enter your email and we'll send you a reset link."
  - Email field.
  - Primary button: "Send reset link".
  - Link: "Back to sign in".
- **Success State**: Toast "Reset email sent" + return to sign in after 3s.
- **Error States**: Invalid email, email not found (generic message for security).

---

## 3. Onboarding Flow (First Login)

### Flow Overview
1. **Welcome** → 2. **Accounts** → 3. **Categories** → 4. **Budget** → 5. **Complete** → Dashboard

### Step 1: Welcome
- **Layout**: Centered card, progress indicator (1/5).
- **Fields**:
  - Full Name (required, text-sm hint: "How should we address you?").
  - Preferred Currency (select, defaults to browser locale or USD).
  - Month Start Day (select 1-28, default 1).
- **Actions**: "Continue" (primary), "Skip for now" (ghost, preserves defaults).

### Step 2: Accounts
- **Layout**: Progress indicator (2/5).
- **Components**:
  - Title: "Add your first account".
  - Card list of added accounts (empty state initially).
  - "Add Account" button (primary).
- **Add Account Modal**:
  - Name (required).
  - Type: Cash / Bank / Credit Card / Investment / Other (icons + labels).
  - Currency (if multi-currency enabled, else inherited).
  - Initial Balance (optional, number input with currency).
  - Color picker (8 preset colors for visual identification).
  - "Save" button.
- **Validation**: At least one account required to proceed.
- **Actions**: "Continue" (enabled when ≥1 account).

### Step 3: Categories
- **Layout**: Progress indicator (3/5).
- **Components**:
  - Title: "Review your categories".
  - Two tabs: "Expense Categories", "Income Categories".
  - Each category: Icon, Name, Color badge, Toggle (show/hide from quick-add).
  - "Add Custom Category" button (secondary).
  - Default categories pre-selected (all visible).
- **Add Custom Category Modal**:
  - Name, Icon picker (Lucide icons), Color picker, Type (expense/income).
- **Actions**: "Continue" (always enabled).

### Step 4: Budget
- **Layout**: Progress indicator (4/5).
- **Components**:
  - Title: "Set a monthly budget (optional)".
  - Toggle: "Enable monthly budget".
  - If enabled:
    - Amount input (currency).
    - Period: Monthly (default) / Custom.
    - Categories included: "All expenses" / "Select categories".
  - Preview card: Shows projected budget bar with warning colors.
- **Actions**: "Continue" (enabled regardless), "Skip" (ghost).

### Step 5: Complete
- **Layout**: Progress indicator (5/5), celebration illustration.
- **Components**:
  - Title: "You're all set!".
  - Summary cards: Accounts added, Categories active, Budget status.
  - Primary button: "Go to Dashboard".
- **Interactions**: Confetti animation (respects reduced motion).

### Onboarding Accessibility
- Each step has `aria-current="step"` on progress indicator.
- All form fields labeled.
- Focus management: Focus moves to first input on step change.
- Keyboard navigable: Tab through steps, Enter to continue.

---

## 4. Dashboard

### Layout (Desktop ≥1024px)
```
┌─────────────────────────────────────────────────────────────────────┐
│ Header: Logo | Nav (Dashboard, Transactions, Budgets, Goals, ...)  │
│          | User Avatar Menu                                        │
├─────────────────────────────────────────────────────────────────────┤
│ Date Range Selector  |  [This Month ▼]  [Custom...]               │
├──────────┬──────────┬──────────┬──────────┐──────────────────────┤
│ Income   │ Expenses │ Net Flow │ Budget   │                      │
│ $5,000   │ $2,340   │ +$2,660  │ 68% used │                      │
├──────────┴──────────┴──────────┴──────────┼──────────────────────┤
│ Category Breakdown (Donut)                │ Recent Transactions  │
│                                           │ (Table, 5 rows)      │
├───────────────────────────────────────────┼──────────────────────┤
│ Income vs Expense Trend (Area)            │ Budget Progress      │
│                                           │ (Horizontal Bars, 4) │
└───────────────────────────────────────────┴──────────────────────┘
```

### Layout (Tablet 768-1023px)
- Metrics: 2x2 grid.
- Charts: Stacked (Donut → Trend → Budget bars).
- Recent transactions: Table with horizontal scroll.

### Layout (Mobile <768px)
- Metrics: Stacked cards (full width).
- Date range: Collapsible selector.
- Donut chart: Full width, legend below.
- Trend chart: Full width.
- Budget bars: Stacked cards.
- Recent transactions: Card list (not table), swipe actions.

### Metric Cards
- **Income**: Green text, up arrow icon.
- **Expenses**: Red text, down arrow icon.
- **Net Flow**: Green if positive, red if negative.
- **Budget**: Progress bar (green → yellow → red), "X% used".

### Category Breakdown (Donut)
- Slices use category colors from design tokens.
- Center: Total expenses.
- Click slice → filters recent transactions + opens category detail.
- Hover: Tooltip with amount, percentage, category name.
- Empty state: "No expenses this period" + CTA to add.

### Income vs Expense Trend (Area Chart)
- X-axis: Days (or weeks for longer ranges).
- Two areas: Income (green-500, 20% opacity), Expense (red-500, 20% opacity).
- Lines: Solid, 2px.
- Tooltip: Date, Income, Expense, Net.
- Legend: Top-right.
- Responsive: Height 300px desktop, 200px mobile.

### Budget Progress (Horizontal Bars)
- Up to 4 budgets shown (Overall + top 3 category budgets).
- Each bar: Label (left), Bar (full width), Spent/Total (right).
- Color coding: Green (<50%), Yellow (50-74%), Orange (75-89%), Red (≥90%).
- Click → Budget detail page.

### Recent Transactions Table (Desktop/Tablet)
| Date | Description | Category | Account | Amount |
|------|-------------|----------|---------|--------|
| Jan 15 | Starbucks | ☕ Food | Credit Card | -$12.50 |

- Amount: Monospace, tabular-nums, red for expense, green for income/transfer/refund.
- Category: Badge with icon + color dot.
- Row hover: Subtle background, cursor pointer.
- Click → Edit modal.

### Recent Transactions List (Mobile)
- Card per transaction:
  - Top row: Description | Amount (right, monospace).
  - Bottom row: Category badge | Account | Date.
- Swipe left: Delete (danger). Swipe right: Edit (primary).

### Key Interactions
- Date range change: Debounced (300ms), refetches all widgets.
- Pull-to-refresh (mobile): Refreshes all data.
- "View All" links on each widget → respective pages.

### Empty Dashboard State (New User)
- Illustration + "Start tracking your finances".
- Primary CTA: "Add Transaction".
- Secondary: "Import from Bank".

---

## 5. Transactions

### List View (Desktop)
- **Toolbar** (sticky top):
  - Search input (placeholder: "Search description, merchant...").
  - Filters dropdown: Type (All/Income/Expense/Transfer/Refund), Category (multi-select), Account (multi-select), Date Range.
  - Sort dropdown: Date (newest/oldest), Amount (high/low), Description (A-Z).
  - "Add Transaction" button (primary, right).
- **Table**:
  - Columns: Date, Description, Category, Account, Type, Amount, Actions.
  - Type badge: Income (green), Expense (red), Transfer (blue), Refund (purple).
  - Amount: Monospace, tabular-nums, signed (+/-).
  - Actions: Edit (ghost), Delete (ghost, danger on hover).
  - Pagination: "Load more" button (cursor-based) or page numbers.
- **Keyboard**: Arrow keys navigate rows, Enter opens edit, Delete key deletes (with confirmation).

### List View (Mobile)
- **Toolbar**: Collapsible filter sheet (bottom sheet), search in header.
- **List**: Cards (same as dashboard mobile).
- **FAB**: Bottom-right, "Add Transaction" (primary).

### Add/Edit Modal (Desktop/Tablet)
```
┌─────────────────────────────────────────────┐
│ Add Expense                          ×      │
├─────────────────────────────────────────────┤
│ Type:  ○ Income  ● Expense  ○ Transfer  ○ Refund  │
├─────────────────────────────────────────────┤
│ Amount *    [ $ __________ ]               │
│ Date *      [ __________ ]  (calendar)     │
│ Category *  [ Food & Dining ▼ ]            │
│ Account *   [ Credit Card ▼ ]              │
│ Merchant    [ __________ ]                 │
│ Payment     [ Card ▼ ]                     │
│ Notes       [ __________ ]                 │
│ Receipt     [ Upload ]  (if uploaded: preview + remove) │
├─────────────────────────────────────────────┤
│ [Cancel]                     [Save]         │
└─────────────────────────────────────────────┘
```

- **Type Selector**: Segmented control (4 options). Changing type adjusts fields:
  - **Income**: Category → Income categories, no payment method.
  - **Expense**: Category → Expense categories, payment method shown.
  - **Transfer**: Replaces Category/Account with "From Account" + "To Account" (must differ), single amount.
  - **Refund**: Replaces Category with "Original Expense" (searchable dropdown of user's expenses), amount defaults to original.
- **Amount**: Monospace input, 2 decimal places, auto-formats on blur.
- **Category**: Searchable select with icons + color dots.
- **Receipt Upload**: Drag-drop zone or click to browse. Accepts images (jpg, png, webp) and PDF. Max 10MB. Shows thumbnail after upload.
- **Validation**: Inline errors below fields. Save disabled until valid.
- **Accessibility**: Focus trapped in modal. Escape closes. Focus returns to trigger.

### Add/Edit Modal (Mobile)
- Full-screen bottom sheet (90% height, max 600px).
- Fields stacked vertically.
- Amount: Large numeric keypad (inputmode="decimal").
- Category: Horizontal scroll chips (recent first, then all).
- Save: Fixed bottom bar.

### Transfer Form Specifics
- From/To account validation: Cannot be same account.
- Creates two linked transactions (expense from source, income to destination) with same `transfer_group_id`.
- Description shared, notes optional per side.

### Refund Form Specifics
- Original expense search: Shows last 90 days, filterable by category/merchant.
- Selecting original: Pre-fills amount, merchant, category, account.
- Amount editable (partial refunds).
- Creates transaction with `type=refund`, `refunded_transaction_id` set.

### Delete Confirmation
- Modal: "Delete this transaction? This cannot be undone."
- Shows: Description, Amount, Date.
- Buttons: "Cancel" (ghost), "Delete" (danger).

---

## 6. Budgets

### Budget List (Desktop)
- **Header**: "Budgets" | "Create Budget" (primary).
- **Overall Budget Card** (full width, prominent):
  - Large progress ring (size: 120px).
  - Center: Spent / Total.
  - Below: "X days remaining", "Daily pace: $XX", "Projected: $XX".
  - Colors: Green/Yellow/Orange/Red based on %.
- **Category Budgets** (grid: 2-col desktop, 1-col mobile):
  - Card per budget:
    - Category icon + name.
    - Compact progress bar (height 8px).
    - Spent / Total.
    - % used badge (color-coded).
    - "Edit" (ghost), "Delete" (ghost, danger).
- **Empty State**: Illustration + "No budgets yet. Create one to track spending."

### Create/Edit Budget Modal
```
┌────────────────────────────────────┐
│ Create Budget                ×     │
├────────────────────────────────────┤
│ Name *        [ __________ ]       │
│ Amount *      [ $ __________ ]     │
│ Period        [ Monthly ▼ ]        │
│ Start Date    [ __________ ]       │
│ Categories    [ All expenses ▼ ]   │
│   (multi-select with search)       │
│ Accounts      [ All accounts ▼ ]   │
│   (multi-select)                   │
├────────────────────────────────────┤
│ [Cancel]            [Create]       │
└────────────────────────────────────┘
```

### Budget Detail Page
- **Header**: Budget name, period, edit/delete actions.
- **Progress Section**: Large ring/bar, spent/remaining/total.
- **Pacing**: Daily pace, projected end-of-period, status (on track/behind/at risk).
- **Transactions Table**: Filtered to budget categories/accounts/period.
- **Breakdown**: By category (if multi-category budget), by account.

---

## 7. Goals

### Goal List (Desktop)
- **Header**: "Goals" | "Add Goal" (primary).
- **Grid** (3-col desktop, 2-col tablet, 1-col mobile):
  - Card per goal:
    - Title.
    - Progress ring (size 80px) or bar.
    - Target date.
    - "Monthly needed: $XX".
    - Status badge: On Track (green), Behind (amber), At Risk (red).
    - Actions: Contribute (primary), Edit (ghost), Archive (ghost).

### Create/Edit Goal Modal
```
┌────────────────────────────────────┐
│ Create Goal                  ×     │
├────────────────────────────────────┤
│ Name *        [ __________ ]       │
│ Target Amount [ $ __________ ]     │
│ Current Amt   [ $ __________ ]     │
│ Target Date   [ __________ ]       │
│ Category      [ __________ ]       │
│   (optional, links to budget)      │
│ Account       [ __________ ]       │
│   (where contributions come from)  │
│ Icon          [ 🎯 ▼ ]             │
│ Color         [ ● ● ● ● ]          │
├────────────────────────────────────┤
│ [Cancel]            [Create]       │
└────────────────────────────────────┘
```

### Goal Detail Page
- **Progress Visualization**: Large ring + timeline.
- **Contribution History**: List of deposits with dates.
- **What-If Simulator** (Phase 12): Sliders for "Increase monthly by $X" → shows new target date.
- **Actions**: Contribute, Edit, Archive.

---

## 8. Reports

### Monthly Summary (Default Report)
- **Header**: "Monthly Summary" | Period selector | Export (CSV, PDF).
- **Top Row**: 3 Metric Cards - Income, Expenses, Net Flow.
- **Category Breakdown Table**:
  - Columns: Category, Amount, % of Expenses, MoM Change.
  - Rows sorted by amount desc.
  - MoM: Green up arrow (increase), Red down arrow (decrease).
- **Top Merchants Table**: Merchant, Transactions, Total, Avg.
- **Charts**: Category donut, Trend area (same as dashboard but full-width).

### Custom Report Builder
- **Sidebar/Accordion**:
  - Date Range: Presets + Custom.
  - Group By: Category / Account / Merchant / Month / Type.
  - Metrics: Sum / Count / Average / Min / Max.
  - Chart Type: Table / Bar / Line / Pie / Area.
  - Filters: Type, Category, Account, Tags.
- **Preview**: Live-updating chart/table.
- **Actions**: "Save as Template" (name + description), "Export".

### Saved Reports
- List of templates with name, last run, last modified.
- Actions: Run, Edit, Delete, Duplicate.

---

## 9. Settings

### Tabs Layout (Desktop)
- Sidebar navigation (left, 240px): Profile, Notifications, Security, Data, Appearance.
- Content area (right): Tab panel.

### Tabs Layout (Mobile)
- Top tabs with horizontal scroll.
- Or accordion sections.

### Profile Tab
- Avatar upload (drag-drop, crop to square).
- Name, Email (read-only, verified badge).
- Currency, Locale, Month Start Day.
- Timezone (auto-detect, editable).
- "Save Changes" button.

### Notifications Tab
- **Budget Alerts**: Toggle + threshold slider (50%, 75%, 90%, 100%).
- **Recurring Payments**: Toggle (detected/new).
- **Goals**: Toggle (milestones, at risk).
- **Email**: Toggle + frequency (immediate, daily digest, weekly).
- **Push**: Toggle (mobile only).
- **Marketing**: Toggle.

### Security Tab
- **Password**: Current, New, Confirm. Strength meter.
- **Two-Factor Auth**: Enable/Disable (TOTP QR code + backup codes).
- **Active Sessions**: List with device, location, last active. "Revoke" buttons.
- **API Keys** (Phase 12+): List, Create, Revoke.

### Data Tab
- **Export Data**: Select data types (transactions, accounts, budgets, goals), format (CSV, JSON), date range. "Generate Export" → download link emailed.
- **Delete Account**: Danger zone. Requires password + "DELETE" typed confirmation. Explains irreversible data loss.

### Appearance Tab
- **Theme**: Light / Dark / System (default).
- **Density**: Comfortable (default) / Compact (reduces spacing by 25%).
- **Currency Format**: Symbol position, decimal separator, thousands separator.
- **Date Format**: MM/DD/YYYY, DD/MM/YYYY, YYYY-MM-DD.
- **Number Format**: 1,234.56 / 1.234,56 / 1 234,56.

---

## 10. AI Assistant

### Chat Interface (Sidebar - Desktop)
- **Trigger**: Floating button (bottom-right) or header icon.
- **Panel**: Slides in from right (400px width).
- **Header**: "SmartSpend AI" | Close.
- **Messages**: 
  - User: Right-aligned, primary-500 bg.
  - AI: Left-aligned, slate-100 bg (dark: slate-800).
  - Sources: Expandable "Sources" below AI response with links to transactions/reports.
- **Input**: Textarea (grows), Send button.
- **Suggested Prompts** (chips below input):
  - "How much did I spend on food?"
  - "Show my budget status"
  - "Any unusual transactions?"
  - "Help me save $200/month"
- **Typing Indicator**: "AI is thinking..." with bouncing dots.

### Chat Interface (Mobile)
- Full-screen modal (bottom sheet, 80% height).
- Same components.

### Insight Cards (Dashboard)
- Placed in dashboard "Insights" section (below metrics).
- Card format:
  - Icon + Title.
  - Description.
  - "Ask AI" button (ghost, small) → opens chat with context.
  - Dismiss (×) → hides for 7 days.
- Types:
  - **Spending Change**: "You spent 20% more on dining this month ($45 more)."
  - **Budget Warning**: "Your grocery budget is 85% used with 10 days left."
  - **Anomaly**: "Unusual: $200 at Electronics Store (typical: $15-50)."
  - **Recurring**: "Found 3 possible recurring payments. Review?"
  - **Goal Progress**: "Vacation goal: $200 behind pace. Need $150/mo to catch up."

---

## 11. Mobile-Specific Screens

### Bottom Navigation
- 5 tabs max: Home, Quick Add, History, Budgets, More.
- Active: Primary-500 icon + label. Inactive: Slate-400.
- Quick Add (center): FAB style, larger, primary-500 bg.

### Quick Add Bottom Sheet
```
┌─────────────────────────────────┐
│ Add Expense              ✕      │
├─────────────────────────────────┤
│ ○ Expense  ● Income             │
├─────────────────────────────────┤
│ Amount:  $ [ 0 ] [ . ] [ 0 ] [ 0 ]  │
│        (Large numeric keypad)   │
├─────────────────────────────────┤
│ Category:  [🍔][🚌][📚][🛍️][+]  │
│            (horizontal scroll)  │
├─────────────────────────────────┤
│ Account:   [ Credit Card ▼ ]    │
├─────────────────────────────────┤
│ Notes:     [ _______________ ]  │
├─────────────────────────────────┤
│        [Save]                   │
└─────────────────────────────────┘
```
- Target: < 10 seconds tap-to-saved.
- Auto-focus amount field.
- Recent categories first in scroll.
- Haptic feedback on keypad press.

### Camera Capture (OCR)
- **Screen**: Full-screen camera preview.
- **Overlay**: Rectangle guide (80% width, centered) with corner brackets.
- **Controls**: Flash toggle (top), Gallery (bottom-left), Shutter (bottom-center, large), Retake/Confirm (after capture).
- **Auto-detect**: Rectangle detection highlights detected receipt.
- **After Capture**: Preview with crop handles. "Retake" / "Process" buttons.
- **Processing**: Full-screen loader with animated progress. "Extracting data..." → "Categorizing..." → "Review".

### Receipt Review (Mobile)
- Split view: Image (top, scrollable) + Form (bottom, fixed).
- Form fields pre-filled from OCR.
- "Save" → Toast "Receipt saved" → Closes to transactions list.

### Swipe Gestures
- **Transaction List**: Swipe right (green) → Edit. Swipe left (red) → Delete.
- **Budget/Goal Cards**: Swipe left → Archive/Delete.
- **Charts**: Pan to scroll time range (mobile).

---

## 12. Accessibility Audit Checklist (WCAG AA)

### Per Screen Checklist
- [ ] **Color Contrast**: All text ≥ 4.5:1 (3:1 for large text 18pt+). UI components ≥ 3:1.
- [ ] **Focus Indicators**: Visible 2px primary-500 ring on all interactive elements.
- [ ] **Keyboard Navigation**: Tab order logical. All actions reachable. No keyboard traps.
- [ ] **Screen Readers**: Semantic HTML. ARIA labels for icon-only buttons. Live regions for toasts/loading. Form labels associated.
- [ ] **Motion**: Respects `prefers-reduced-motion`. No auto-playing content.
- [ ] **Touch Targets**: Minimum 44x44pt (iOS) / 48x48dp (Android).
- [ ] **Text Resize**: Content reflows at 200% zoom. No horizontal scrolling.
- [ ] **Language**: `lang` attribute on html. Direction (RTL) support ready.

### Specific Component Audits
| Component | Contrast | Focus | Keyboard | Screen Reader | Motion | Touch |
|-----------|----------|-------|----------|---------------|--------|-------|
| Buttons | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Inputs | ✅ | ✅ | ✅ | ✅ | N/A | ✅ |
| Selects | ✅ | ✅ | ✅ | ✅ | N/A | ✅ |
| Modals | ✅ | ✅ | ✅ (trap) | ✅ (role=dialog) | ✅ | ✅ |
| Tables | ✅ | ✅ | ✅ | ✅ (scope) | N/A | ✅ |
| Charts | ✅ | ✅ | ✅ | ✅ (data table alt) | ✅ | ✅ |
| Toasts | ✅ | N/A | N/A | ✅ (live region) | ✅ | N/A |
| Tooltips | ✅ | ✅ | ✅ (hover+focus) | ✅ | ✅ | ✅ |
| Tabs | ✅ | ✅ | ✅ | ✅ (role=tablist) | N/A | ✅ |
| Accordion | ✅ | ✅ | ✅ | ✅ (aria-expanded) | ✅ | ✅ |
| Date Picker | ✅ | ✅ | ✅ | ✅ | N/A | ✅ |
| File Upload | ✅ | ✅ | ✅ | ✅ | N/A | ✅ |
| Slider | ✅ | ✅ | ✅ | ✅ | N/A | ✅ |
| Progress | ✅ | N/A | N/A | ✅ (role=progressbar) | ✅ | N/A |

### Testing Tools
- axe-core (automated)
- WAVE (manual)
- Screen readers: NVDA (Windows), VoiceOver (Mac/iOS), TalkBack (Android)
- Keyboard-only navigation testing
- Zoom 200% testing

---

## Appendix: Component Inventory

### Core UI Components (`apps/web/src/components/ui/`)
- Button, Input, Select, DatePicker, Card, Table, Badge, Avatar, Dropdown, Modal, Toast, Tooltip, Tabs, Accordion, Skeleton, EmptyState, ErrorState, LoadingSpinner, CategoryBadge, MetricCard

### Chart Components (`apps/web/src/components/charts/`)
- CategoryPieChart, TrendChart, BudgetProgressBar, ComparisonBarChart, GoalProgressRing, ChartTooltip, ChartLegend

### Mobile Components (`apps/mobile/src/components/`)
- BottomTabBar, QuickAddSheet, CameraCapture, ReceiptReview, SwipeableRow, PullToRefresh

### Screen Components (`apps/web/src/screens/`, `apps/mobile/src/screens/`)
- LandingPage, SignIn, SignUp, ForgotPassword, OnboardingWelcome, OnboardingAccounts, OnboardingCategories, OnboardingBudget, OnboardingComplete, Dashboard, TransactionsList, TransactionModal, BudgetsList, BudgetDetail, BudgetModal, GoalsList, GoalDetail, GoalModal, ReportsMonthly, ReportBuilder, SettingsProfile, SettingsNotifications, SettingsSecurity, SettingsData, SettingsAppearance, AIChatSidebar, AIInsightCard

---

*This document will be updated as designs are refined during Phase 1 implementation.*
