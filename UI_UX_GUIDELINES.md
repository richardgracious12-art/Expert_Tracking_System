# SmartSpend AI - UI/UX Guidelines

## 1. Design Philosophy

SmartSpend AI should feel like a **premium financial SaaS product** - not a generic dashboard template. Design inspiration from: Linear, Stripe, Ramp, Mercury, Notion, and modern financial dashboards.

### Core Principles
- **Clean layouts** with strong visual hierarchy
- **Consistent spacing** using a systematic scale
- **Professional typography** with clear reading order
- **Purposeful data visualizations** - every chart serves a decision
- **Subtle animations** that guide, not distract
- **Excellent responsiveness** across all breakpoints
- **Accessible by default** (WCAG AA minimum)
- **Clear states** - loading, empty, error, success all designed

### What to Avoid
- Excessive gradients
- Unnecessary animations
- Random decorative elements
- Cluttered dashboards
- Generic bootstrap/admin template look

---

## 2. Design System

### 2.1 Color Palette

#### Primary Brand Colors
```css
/* Primary - Deep financial blue */
--color-primary-50:  #eff6ff;
--color-primary-100: #dbeafe;
--color-primary-200: #bfdbfe;
--color-primary-300: #93c5fd;
--color-primary-400: #60a5fa;
--color-primary-500: #3b82f6;  /* Main brand */
--color-primary-600: #2563eb;
--color-primary-700: #1d4ed8;
--color-primary-800: #1e40af;
--color-primary-900: #1e3a8a;
--color-primary-950: #172554;

/* Secondary - Neutral slate */
--color-slate-50:  #f8fafc;
--color-slate-100: #f1f5f9;
--color-slate-200: #e2e8f0;
--color-slate-300: #cbd5e1;
--color-slate-400: #94a3b8;
--color-slate-500: #64748b;
--color-slate-600: #475569;
--color-slate-700: #334155;
--color-slate-800: #1e293b;
--color-slate-900: #0f172a;
--color-slate-950: #020617;
```

#### Semantic Colors
```css
/* Success - Green for income, positive */
--color-success-50:  #f0fdf4;
--color-success-500: #22c55e;
--color-success-600: #16a34a;
--color-success-700: #15803d;

/* Danger - Red for expenses, alerts */
--color-danger-50:  #fef2f2;
--color-danger-500: #ef4444;
--color-danger-600: #dc2626;
--color-danger-700: #b91c1c;

/* Warning - Amber for budget warnings */
--color-warning-50:  #fffbeb;
--color-warning-500: #f59e0b;
--color-warning-600: #d97706;
--color-warning-700: #b45309;

/* Info - Blue for neutral info */
--color-info-50:  #eff6ff;
--color-info-500: #3b82f6;
--color-info-600: #2563eb;
```

#### Category Colors (Fixed Palette for Consistency)
```css
--color-cat-food:        #ef4444;  /* Red */
--color-cat-transport:   #3b82f6;  /* Blue */
--color-cat-education:   #8b5cf6;  /* Purple */
--color-cat-shopping:    #ec4899;  /* Pink */
--color-cat-entertainment: #f59e0b; /* Amber */
--color-cat-healthcare:  #10b981;  /* Emerald */
--color-cat-accommodation: #6366f1; /* Indigo */
--color-cat-utilities:   #14b8a6;  /* Teal */
--color-cat-travel:      #f97316;  /* Orange */
--color-cat-other:       #9ca3af;  /* Gray */
--color-cat-income:      #22c55e;  /* Green */
```

### 2.2 Typography

#### Font Families
```css
/* Primary: Inter - clean, readable, professional */
--font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;

/* Monospace: JetBrains Mono - for numbers, code */
--font-mono: 'JetBrains Mono', 'Fira Code', monospace;
```

#### Type Scale
| Token | Size | Weight | Line Height | Use Case |
|-------|------|--------|-------------|----------|
| `--text-xs` | 12px | 400 | 1.5 | Labels, captions, timestamps |
| `--text-sm` | 14px | 400 | 1.5 | Body small, secondary text |
| `--text-base` | 16px | 400 | 1.6 | Body text, inputs |
| `--text-lg` | 18px | 400 | 1.6 | Emphasized body |
| `--text-xl` | 20px | 500 | 1.5 | Card titles, section headers |
| `--text-2xl` | 24px | 600 | 1.4 | Page titles |
| `--text-3xl` | 30px | 700 | 1.3 | Dashboard hero numbers |
| `--text-4xl` | 36px | 700 | 1.2 | Large displays |

#### Number Display
- **Currency amounts**: `--font-mono`, tabular-nums (`font-variant-numeric: tabular-nums`)
- **Percentages**: `--font-mono`, tabular-nums
- **Dates**: `--font-mono` for compact, `--font-sans` for readable

### 2.3 Spacing System

Base unit: **4px** (0.25rem)

```css
--space-0: 0;
--space-1: 0.25rem;  /* 4px */
--space-2: 0.5rem;   /* 8px */
--space-3: 0.75rem;  /* 12px */
--space-4: 1rem;     /* 16px */
--space-5: 1.25rem;  /* 20px */
--space-6: 1.5rem;   /* 24px */
--space-8: 2rem;     /* 32px */
--space-10: 2.5rem;  /* 40px */
--space-12: 3rem;    /* 48px */
--space-16: 4rem;    /* 64px */
--space-20: 5rem;    /* 80px */
--space-24: 6rem;    /* 96px */
```

#### Layout Spacing
- **Page padding**: `--space-6` (mobile), `--space-8` (tablet), `--space-10` (desktop)
- **Card padding**: `--space-4` (mobile), `--space-6` (desktop)
- **Component gap**: `--space-4` default
- **Section gap**: `--space-8` default

### 2.4 Border Radius
```css
--radius-none: 0;
--radius-sm: 0.25rem;   /* 4px - inputs, badges */
--radius-md: 0.375rem;  /* 6px - buttons, cards */
--radius-lg: 0.5rem;    /* 8px - modals, dropdowns */
--radius-xl: 0.75rem;   /* 12px - large cards */
--radius-2xl: 1rem;     /* 16px - hero sections */
--radius-full: 9999px;  /* pills, avatars */
```

### 2.5 Shadows
```css
--shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
--shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
--shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);
--shadow-xl: 0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1);
```

### 2.6 Breakpoints
```css
--bp-sm: 640px;   /* Mobile landscape / small tablet */
--bp-md: 768px;   /* Tablet portrait */
--bp-lg: 1024px;  /* Tablet landscape / small desktop */
--bp-xl: 1280px;  /* Desktop */
--bp-2xl: 1536px; /* Large desktop */
```

---

## 3. Component Standards

### 3.1 Buttons

#### Variants
```tsx
// Primary - Main actions
<Button variant="primary">Create Transaction</Button>

// Secondary - Supporting actions
<Button variant="secondary">Cancel</Button>

// Ghost - Subtle actions
<Button variant="ghost">Edit</Button>

// Danger - Destructive actions
<Button variant="danger">Delete</Button>

// Outline - Alternative to secondary
<Button variant="outline">View Details</Button>
```

#### States
- **Default**: Normal appearance
- **Hover**: Slight darken/lighten
- **Active**: Pressed (scale 0.98)
- **Focus**: Visible ring (accessibility)
- **Disabled**: 50% opacity, not-interactive cursor
- **Loading**: Spinner, disabled

#### Sizes
| Size | Height | Padding | Font |
|------|--------|---------|------|
| sm | 32px | 8px 16px | text-sm |
| md | 40px | 10px 20px | text-base |
| lg | 48px | 12px 24px | text-base |

### 3.2 Form Inputs

#### Text Input
```tsx
<Input
  label="Amount"
  placeholder="0.00"
  type="number"
  step="0.01"
  min="0"
  error={errors.amount}
/>
```

#### Select
```tsx
<Select
  label="Category"
  placeholder="Select category"
  options={categories}
  value={categoryId}
  onChange={setCategoryId}
/>
```

#### Date Picker
```tsx
<DatePicker
  label="Date"
  value={date}
  onChange={setDate}
  maxDate={new Date()} // No future dates
/>
```

#### States
- **Default**: Border slate-300, bg white
- **Hover**: Border slate-400
- **Focus**: Border primary-500, ring primary-500/20
- **Error**: Border danger-500, ring danger-500/20
- **Disabled**: bg slate-50, cursor not-allowed

### 3.3 Cards

#### Standard Card
```tsx
<Card className="p-6">
  <CardHeader>
    <CardTitle>Monthly Budget</CardTitle>
    <CardDescription>Track your spending</CardDescription>
  </CardHeader>
  <CardContent>
    {/* Content */}
  </CardContent>
</Card>
```

#### Metric Card (Dashboard)
```tsx
<MetricCard
  title="Total Expenses"
  value="$2,340.50"
  change={-5.2}
  changeLabel="vs last month"
  trend="down"
  icon={<TrendingDown />}
/>
```

### 3.4 Tables

#### Transaction Table
```tsx
<Table>
  <TableHeader>
    <TableRow>
      <TableHead>Date</TableHead>
      <TableHead>Description</TableHead>
      <TableHead className="text-right">Amount</TableHead>
      <TableHead>Category</TableHead>
      <TableHead>Account</TableHead>
    </TableRow>
  </TableHeader>
  <TableBody>
    {transactions.map(txn => (
      <TableRow key={txn.id} onClick={() => navigate(`/transactions/${txn.id}`)}>
        <TableCell>{formatDate(txn.date)}</TableCell>
        <TableCell>{txn.description}</TableCell>
        <TableCell className="text-right font-mono tabular-nums">
          {txn.type === 'expense' ? '-' : '+'}${formatMoney(txn.amount_minor)}
        </TableCell>
        <TableCell>
          <CategoryBadge category={txn.category} />
        </TableCell>
        <TableCell>{txn.account.name}</TableCell>
      </TableRow>
    ))}
  </TableBody>
</Table>
```

### 3.5 Charts (Recharts)

#### Color Assignment
- Use category colors consistently across all charts
- Legends always shown for categorical data
- Tooltips show: label, value, percentage (if applicable)

#### Chart Types by Use Case
| Data | Chart Type | Component |
|------|------------|-----------|
| Category breakdown | Pie/Donut | `<CategoryPieChart />` |
| Time series | Area/Line | `<TrendChart />` |
| Budget progress | Horizontal bar | `<BudgetProgressBar />` |
| Period comparison | Grouped bar | `<ComparisonBarChart />` |
| Goal progress | Circular progress | `<GoalProgressRing />` |

#### Responsive Charts
- Mobile: Stack legends below, reduce height
- Tablet: Side-by-side where space allows
- Desktop: Full layout with all details

### 3.6 Empty States

```tsx
<EmptyState
  icon={<Inbox />}
  title="No transactions yet"
  description="Start by adding your first income or expense"
  action={<Button onClick={openAddModal}>Add Transaction</Button>}
/>
```

### 3.7 Loading States

```tsx
// Skeleton for cards
<CardSkeleton />

// Skeleton for tables
<TableSkeleton rows={5} />

// Spinner for buttons/actions
<Button loading>Saving...</Button>

// Page-level loading
<PageLoading />
```

### 3.8 Error States

```tsx
<ErrorState
  title="Something went wrong"
  message="We couldn't load your transactions. Please try again."
  action={<Button onClick={retry}>Retry</Button>}
/>

// Inline form errors
<Input error="Amount must be greater than 0" />
```

---

## 4. Screen Designs

### 4.1 Authentication Flow

#### Landing Page
- Hero: Value prop + primary CTA (Sign Up)
- Features: 3-4 key benefits with icons
- Social proof: Testimonials or stats
- Footer: Links, legal

#### Sign In / Sign Up
- Centered card, max-width 400px
- Email/password fields
- Google OAuth button (secondary)
- Forgot password link
- Switch between sign in/up

#### Onboarding (First Login)
1. **Welcome** - Name, preferred currency
2. **Accounts** - Add first account (cash, bank, card)
3. **Categories** - Review defaults, add custom
4. **Budget** - Set monthly budget (optional)
5. **Complete** - Redirect to dashboard

### 4.2 Dashboard

#### Layout (Desktop)
```
┌─────────────────────────────────────────────────────────────┐
│ Header: Logo | Navigation | User Menu                       │
├─────────────────────────────────────────────────────────────┤
│ Date Range Selector  |  Period: This Month  ▼              │
├──────────┬──────────┬──────────┬──────────┬────────────────┤
│ Income   │ Expenses │ Net Flow │ Budget   │                │
│ $5,000   │ $2,340   │ +$2,660  │ 68% used │                │
├──────────┴──────────┴──────────┴──────────┼────────────────┤
│ Category Breakdown (Pie)                  │ Recent         │
│                                           │ Transactions   │
│                                           │ (list, 5)      │
├───────────────────────────────────────────┼────────────────┤
│ Income vs Expense Trend (Area)            │ Budget Progress│
│                                           │ (bars)         │
└───────────────────────────────────────────┴────────────────┘
```

#### Layout (Mobile)
- Stacked cards vertically
- Horizontal scroll for category chips
- Collapsible sections
- Bottom navigation bar

#### Key Interactions
- Date range change → all widgets update
- Click transaction → detail modal
- Click category in pie → filter transactions
- Pull-to-refresh (mobile)

### 4.3 Transactions

#### List View
- Toolbar: Search, Filter (type, category, account, date), Sort
- Table with: Date, Description, Category, Account, Amount, Actions
- Pagination: Cursor-based infinite scroll or page numbers
- Row click → Edit modal
- Swipe actions (mobile): Edit, Delete

#### Add/Edit Modal
```
┌─────────────────────────────┐
│ Add Expense          ×      │
├─────────────────────────────┤
│ Type:  ○ Income  ● Expense  │
│       ○ Transfer ○ Refund   │
├─────────────────────────────┤
│ Amount:     [ $ ______ ] *  │
│ Date:       [ __________ ] * │
│ Category:   [ Food ▼ ] *    │
│ Account:    [ Cash ▼ ] *    │
│ Merchant:   [ __________ ]  │
│ Payment:    [ Card ▼ ]      │
│ Notes:      [ __________ ]  │
│ Receipt:    [ Upload ]      │
├─────────────────────────────┤
│ [Cancel]         [Save]     │
└─────────────────────────────┘
```

#### Transfer Form
- From Account, To Account (different)
- Single amount (creates paired transactions)
- Date, description, notes

#### Refund Form
- Original expense selection (searchable)
- Amount (default = original, editable)
- Auto-links to original

### 4.4 Budgets

#### Budget List
- Overall budget card (large progress)
- Category budgets (compact progress bars)
- Warning indicators: yellow (50%), orange (75%), red (90%+)
- "Create Budget" button

#### Budget Detail
- Period selector
- Spent / Remaining / Total
- Daily pace indicator
- Projected end-of-period
- Transaction list filtered to budget

### 4.5 Goals

#### Goal List
- Card per goal: Title, progress ring, target date, monthly needed
- Color coding: On track (green), behind (amber), at risk (red)
- "Add Goal" button

#### Goal Detail
- Progress visualization
- Contribution history
- What-if simulator (Phase 12)
- Edit/Archive actions

### 4.6 Reports

#### Monthly Summary
- Income/Expense/Net cards
- Category breakdown table with MoM change
- Top merchants table
- Export buttons (CSV, PDF)

#### Custom Report Builder
- Date range
- Group by: Category, Account, Merchant, Month
- Metrics: Sum, Count, Average
- Chart type selector
- Save report template

### 4.7 Imports

#### Import Flow
```
1. Select File → 2. Preview & Map → 3. Review Duplicates → 4. Confirm
```

#### Preview Screen
- Parsed rows table (first 20)
- Column mapping dropdowns
- Duplicate detection highlights
- Row-level edit before import

### 4.8 Recurring Payments

#### List
- Active/Paused tabs
- Each: Merchant, Amount, Frequency, Next date, Confidence
- Actions: Confirm, Edit, Dismiss, Pause

#### Detection Banner (Dashboard)
- "Found 3 possible recurring payments"
- Link to review page

### 4.9 OCR Receipt Scanner

#### Upload/Capture
- Drag-drop zone or camera button
- File validation feedback
- Processing indicator

#### Review Draft
```
┌─────────────────────────────┐
│ Review Receipt        ×     │
├─────────────────────────────┤
│ [Receipt Image Preview]     │
├─────────────────────────────┤
│ Merchant: [ Starbucks    ]  │
│ Date:     [ 2024-01-15   ]  │
│ Total:    [ $ 12.50      ]  │
│ Tax:      [ $ 1.05       ]  │
│ Category: [ Food & Dining ] │
│ Account:  [ Credit Card  ]  │
├─────────────────────────────┤
│ [Cancel]         [Save]     │
└─────────────────────────────┘
```

### 4.10 AI Assistant

#### Chat Interface
- Sidebar or modal
- Message history
- Suggested prompts chips
- Typing indicator
- Source citations in responses

#### Insight Cards (Dashboard)
- "You spent 20% more on dining this month"
- "Your grocery budget is 85% used"
- "Unusual: $200 at Electronics Store"
- Each with "Ask AI" button

### 4.11 Settings

#### Tabs
- Profile (name, avatar, currency, locale, month start)
- Notifications (budget, recurring, goals, email, push)
- Security (password, 2FA, sessions)
- Data (export, delete account)
- Appearance (theme, density)

---

## 5. Mobile-Specific Guidelines

### 5.1 Navigation
- **Bottom Tab Bar** (5 max): Home, Quick Add, History, Budgets, More
- **Quick Add** always accessible (floating action button alternative)
- **Swipe gestures**: Swipe right on transaction → edit, swipe left → delete

### 5.2 Touch Targets
- Minimum 44x44pt (iOS) / 48x48dp (Android)
- Button height: 48dp minimum
- List item height: 56dp minimum

### 5.3 Quick Add Flow
```
Tap FAB → Bottom Sheet
  Type: Expense/Income (segmented)
  Amount: Large numeric keypad
  Category: Horizontal scroll chips (recent first)
  Account: Dropdown
  Save → Toast confirmation → Sheet closes
```
Target: **< 10 seconds** from tap to saved

### 5.4 Camera Integration
- Native camera via Expo Camera
- Flash toggle
- Gallery fallback
- Auto-crop detection (rectangle)
- Retake/Confirm buttons

### 5.5 Offline Support (Phase 12+)
- Queue transactions locally
- Sync indicator in header
- Conflict resolution on reconnect

---

## 6. Accessibility (WCAG AA)

### 6.1 Color Contrast
- Text: 4.5:1 minimum (3:1 for large text 18pt+)
- UI components: 3:1 minimum
- Focus indicators: 3:1 minimum

### 6.2 Keyboard Navigation
- All interactive elements focusable
- Logical tab order
- Visible focus rings (primary-500, 2px offset)
- Skip to main content link

### 6.3 Screen Readers
- Semantic HTML (button, nav, main, aside)
- ARIA labels for icon-only buttons
- Live regions for dynamic updates (toasts, loading)
- Form labels associated with inputs

### 6.4 Motion
- Respect `prefers-reduced-motion`
- Disable non-essential animations
- Provide pause/stop for auto-playing content

---

## 7. Dark Mode

### 7.1 Strategy
- CSS custom properties for all colors
- `data-theme="dark"` on html element
- System preference detection (`prefers-color-scheme`)
- Manual toggle in settings

### 7.2 Dark Mode Palette Adjustments
```css
[data-theme="dark"] {
  --bg-primary: #0f172a;      /* slate-950 */
  --bg-secondary: #1e293b;    /* slate-900 */
  --bg-tertiary: #334155;     /* slate-800 */
  --text-primary: #f8fafc;    /* slate-50 */
  --text-secondary: #cbd5e1;  /* slate-300 */
  --text-muted: #94a3b8;      /* slate-400 */
  --border-color: #334155;    /* slate-800 */
  
  /* Charts: brighter variants for visibility */
  --color-primary-500: #60a5fa;
  --color-success-500: #4ade80;
  --color-danger-500: #f87171;
  --color-warning-500: #fbbf24;
}
```

---

## 8. Animation Guidelines

### 8.1 Timing
```css
--duration-fast: 150ms;
--duration-normal: 250ms;
--duration-slow: 350ms;

--easing-standard: cubic-bezier(0.4, 0, 0.2, 1);
--easing-emphasized: cubic-bezier(0.4, 0, 0, 1);
--easing-decelerated: cubic-bezier(0, 0, 0.2, 1);
```

### 8.2 Patterns
| Interaction | Animation |
|-------------|-----------|
| Modal open/close | Scale + fade (200ms) |
| Toast appear | Slide up + fade (300ms) |
| Page transition | Fade (150ms) |
| Button press | Scale 0.98 (100ms) |
| Card hover | Shadow increase (200ms) |
| Chart load | Staggered bar/line draw (500ms) |
| Tab switch | Cross-fade (200ms) |

### 8.3 Reduced Motion
```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## 9. Responsive Behavior

### 9.1 Dashboard Grid
```css
/* Mobile: 1 column */
.dashboard-grid { grid-template-columns: 1fr; }

/* Tablet: 2 columns */
@media (min-width: 768px) {
  .dashboard-grid { grid-template-columns: repeat(2, 1fr); }
}

/* Desktop: 4 columns for metrics, 2+1 for charts */
@media (min-width: 1024px) {
  .metrics-grid { grid-template-columns: repeat(4, 1fr); }
  .charts-grid { grid-template-columns: 2fr 1fr; }
}

/* Large: 3 columns for charts */
@media (min-width: 1280px) {
  .charts-grid { grid-template-columns: repeat(3, 1fr); }
}
```

### 9.2 Transaction Table
- Mobile: Card-based layout (stacked fields)
- Tablet: Condensed table (hide less critical columns)
- Desktop: Full table with all columns

### 9.3 Forms
- Mobile: Full-width stacked fields
- Desktop: Two-column where appropriate (max 600px form width)

---

## 10. Implementation Notes

### 10.1 Tailwind Configuration
```js
// tailwind.config.js
module.exports = {
  theme: {
    extend: {
      colors: {
        primary: { /* ... */ },
        slate: { /* ... */ },
        success: { /* ... */ },
        danger: { /* ... */ },
        warning: { /* ... */ },
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      spacing: { /* 4px scale */ },
      borderRadius: { /* radius scale */ },
      boxShadow: { /* shadow scale */ },
      transitionDuration: { /* duration scale */ },
      transitionTimingFunction: { /* easing scale */ },
    },
  },
}
```

### 10.2 Component Library Structure
```
apps/web/src/components/ui/
├── Button.tsx
├── Input.tsx
├── Select.tsx
├── DatePicker.tsx
├── Card.tsx
├── Table.tsx
├── Badge.tsx
├── Avatar.tsx
├── Dropdown.tsx
├── Modal.tsx
├── Toast.tsx
├── Tooltip.tsx
├── Tabs.tsx
├── Accordion.tsx
├── Skeleton.tsx
├── EmptyState.tsx
├── ErrorState.tsx
├── LoadingSpinner.tsx
├── CategoryBadge.tsx
├── MetricCard.tsx
└── index.ts
```

### 10.3 Chart Components
```
apps/web/src/components/charts/
├── CategoryPieChart.tsx
├── TrendChart.tsx
├── BudgetProgressBar.tsx
├── ComparisonBarChart.tsx
├── GoalProgressRing.tsx
├── ChartTooltip.tsx
├── ChartLegend.tsx
└── index.ts
```

---

## 11. Design Review Checklist

Before marking any screen design complete:

- [ ] Follows design system (colors, typography, spacing)
- [ ] All states designed (default, hover, focus, active, disabled, loading, error, empty)
- [ ] Responsive at all breakpoints (mobile, tablet, desktop)
- [ ] Accessible (contrast, focus, labels, keyboard)
- [ ] Dark mode compatible
- [ ] Animations purposeful and respect reduced motion
- [ ] Content hierarchy clear
- [ ] Edge cases considered (long text, empty data, errors)
- [ ] Consistent with similar screens
- [ ] Developer handoff ready (specs, assets, interactions documented)

---

*This document is the single source of truth for UI/UX decisions. Update as design evolves through Phase 1.*