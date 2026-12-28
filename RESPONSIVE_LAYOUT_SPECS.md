# SmartSpend AI - Responsive Layout Specifications

This document details the responsive behavior for all major screens across breakpoints defined in the design system.

---

## Breakpoint Reference

| Token | Width | Device Target |
|-------|-------|---------------|
| `--bp-sm` | 640px | Mobile landscape / small tablet |
| `--bp-md` | 768px | Tablet portrait |
| `--bp-lg` | 1024px | Tablet landscape / small desktop |
| `--bp-xl` | 1280px | Desktop |
| `--bp-2xl` | 1536px | Large desktop |

---

## Global Layout Patterns

### Page Container
```css
.page-container {
  @apply mx-auto px-6 sm:px-8 lg:px-10 xl:px-12;
  max-width: 100%;
}
```

### Section Spacing
```css
.section {
  @apply py-8 sm:py-10 lg:py-12;
}
```

### Grid Systems
```css
/* Metrics grid: 1 → 2 → 4 columns */
.metrics-grid {
  @apply grid gap-4;
  grid-template-columns: 1fr;
}
@media (min-width: 768px) {
  .metrics-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (min-width: 1024px) {
  .metrics-grid { grid-template-columns: repeat(4, 1fr); }
}

/* Charts grid: 1 → 2 → 3 columns */
.charts-grid {
  @apply grid gap-6;
  grid-template-columns: 1fr;
}
@media (min-width: 768px) {
  .charts-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (min-width: 1280px) {
  .charts-grid { grid-template-columns: repeat(3, 1fr); }
}

/* Dashboard main: 1 → 2+1 → 3 columns */
.dashboard-main {
  @apply grid gap-6;
  grid-template-columns: 1fr;
}
@media (min-width: 1024px) {
  .dashboard-main { 
    grid-template-columns: 2fr 1fr; 
  }
}
@media (min-width: 1280px) {
  .dashboard-main { 
    grid-template-columns: 1.5fr 1fr 1fr; 
  }
}
```

---

## Screen-by-Screen Responsive Specs

### 1. Landing Page

| Breakpoint | Hero | Features | Social Proof | Footer |
|------------|------|----------|--------------|--------|
| Mobile (<640) | Stacked: text centered, visual below. Title: text-3xl. | 1 column, centered icons. | Single column, centered. | Stacked link columns. |
| Tablet (640-1023) | Side-by-side: text left, visual right. Title: text-4xl. | 2 columns (2+1). | 2 columns. | 2-column grid. |
| Desktop (≥1024) | Side-by-side, larger visual. Title: text-4xl/text-5xl. | 3 columns. | 3 columns + stats. | 4-column grid. |

**Hero Visual**: Laptop mockup (desktop), Phone mockup (mobile). SVG illustrations scale with container.

---

### 2. Authentication Flow (Sign In / Sign Up / Forgot Password)

| Breakpoint | Card Width | Padding | Fields |
|------------|------------|---------|--------|
| All | `max-w-md` (400px) centered | `p-6 sm:p-8` | Full width stacked |

**No responsive changes needed** - card is constrained to 400px max on all sizes.
**Mobile**: Card takes `calc(100vw - 32px)` with `mx-4` when viewport < 432px.

---

### 3. Onboarding Flow (5 Steps)

| Breakpoint | Stepper | Card Width | Form Layout |
|------------|---------|------------|-------------|
| Mobile | Horizontal scroll (dots + labels) | `100vw - 32px` | Stacked, full width |
| Tablet | Horizontal (dots + short labels) | `max-w-lg` (512px) | Stacked |
| Desktop | Horizontal (dots + full labels) | `max-w-lg` (512px) | Two-column where appropriate (name/currency, account type/color) |

**Stepper**: 
- Mobile: Show dots only, labels on tap or below (scrollable)
- Tablet+: Show dots + labels
- Active step: primary-500, Completed: success-500, Upcoming: slate-300

**Add Account Modal**: Full-screen on mobile (`max-h-[90vh]`), centered modal on desktop.

---

### 4. Dashboard

#### 4.1 Header
| Breakpoint | Logo | Navigation | User Menu |
|------------|------|------------|-----------|
| Mobile | Left | Hamburger menu (drawer) | Right (avatar only) |
| Tablet | Left | Condensed (icons + labels) | Right (avatar + name) |
| Desktop | Left | Full (labels) | Right (avatar + name + chevron) |

#### 4.2 Date Range Selector
| Breakpoint | Layout |
|------------|--------|
| Mobile | Collapsible: shows current period, tap opens bottom sheet |
| Tablet+ | Inline: dropdown + custom range link |

#### 4.3 Metric Cards (4 cards)
| Breakpoint | Grid | Card Height |
|------------|------|-------------|
| Mobile | 1 column | Auto (min 120px) |
| Tablet | 2 columns | Auto |
| Desktop | 4 columns | Equal height (140px) |

#### 4.4 Category Breakdown (Donut Chart)
| Breakpoint | Size | Legend |
|------------|------|--------|
| Mobile | 280px diameter | Below chart, 2-column wrap |
| Tablet | 320px diameter | Right of chart |
| Desktop | 360px diameter | Right of chart |

#### 4.5 Recent Transactions
| Breakpoint | Layout | Columns Visible |
|------------|--------|-----------------|
| Mobile | Card list (SwipeableRow) | Description, Amount, Category badge, Date |
| Tablet | Table (horizontal scroll) | Date, Description, Category, Account, Amount |
| Desktop | Full table | All columns |

#### 4.6 Income vs Expense Trend (Area Chart)
| Breakpoint | Height | X-axis Ticks |
|------------|--------|--------------|
| Mobile | 200px | 4-5 (adaptive) |
| Tablet | 250px | 6-8 |
| Desktop | 300px | 8-10 |

#### 4.7 Budget Progress Bars
| Breakpoint | Layout | Count Shown |
|------------|--------|-------------|
| Mobile | Stacked cards | 2 (Overall + top 1) |
| Tablet | 2-column grid | 3 (Overall + top 2) |
| Desktop | Horizontal bars in sidebar | 4 (Overall + top 3) |

---

### 5. Transactions

#### 5.1 List View - Toolbar
| Breakpoint | Search | Filters | Sort | Add Button |
|------------|--------|---------|------|------------|
| Mobile | Header (sticky) | Bottom sheet trigger | In filter sheet | FAB (bottom-right) |
| Tablet | Left | Dropdown (multi) | Dropdown | Right (primary) |
| Desktop | Left | Dropdown (multi) | Dropdown | Right (primary) |

#### 5.2 List View - Data Display
| Breakpoint | Layout | Row Height |
|------------|--------|------------|
| Mobile | Card stack | 80px min |
| Tablet | Condensed table | 56px |
| Desktop | Full table | 56px |

#### 5.3 Transaction Modal
| Breakpoint | Width | Height | Layout |
|------------|-------|--------|--------|
| Mobile | `100vw - 24px` | `90vh` max | Bottom sheet, stacked fields |
| Tablet | 560px (lg) | Auto | Centered, stacked |
| Desktop | 560px (lg) | Auto | Centered, two-column for related fields |

**Two-column fields (desktop)**: Amount/Date, Category/Account, Merchant/Payment

---

### 6. Budgets

#### 6.1 Budget List
| Breakpoint | Overall Card | Category Budgets Grid |
|------------|--------------|----------------------|
| Mobile | Full width, large ring (120px) | 1 column |
| Tablet | Full width | 2 columns |
| Desktop | Full width | 3 columns |

#### 6.2 Budget Detail
| Breakpoint | Progress | Pacing | Transactions | Breakdown |
|------------|----------|--------|--------------|-----------|
| Mobile | Stacked cards | Stacked | Card list | Accordion |
| Tablet | 2-column (progress + pacing) | Side-by-side | Table | 2-column |
| Desktop | 2-column | Side-by-side | Table | 3-column |

---

### 7. Goals

#### 7.1 Goal List
| Breakpoint | Grid | Card Layout |
|------------|------|-------------|
| Mobile | 1 column | Full card with ring |
| Tablet | 2 columns | Compact ring (80px) |
| Desktop | 3 columns | Standard |

#### 7.2 Goal Detail
| Breakpoint | Progress Ring | Timeline | Contributions | Simulator |
|------------|---------------|----------|---------------|-----------|
| Mobile | Large (160px), centered | Vertical | Card list | Accordion |
| Tablet | Medium (120px), left | Right of ring | Table | Below |
| Desktop | Medium (120px), left | Right | Table | Right column |

---

### 8. Reports

#### 8.1 Monthly Summary
| Breakpoint | Metrics | Category Table | Merchant Table | Charts |
|------------|---------|----------------|----------------|--------|
| Mobile | 1-col stack | Card list | Card list | Stacked (donut → trend) |
| Tablet | 2-col grid | Condensed table | Condensed table | 2-col (donut + trend) |
| Desktop | 3-col grid | Full table | Full table | 2-col |

#### 8.2 Custom Report Builder
| Breakpoint | Controls | Preview |
|------------|----------|---------|
| Mobile | Accordion sections (stacked) | Below controls, full width |
| Tablet | 2-col (controls left, preview right) | Sticky right |
| Desktop | Sidebar (280px) + preview | Main area |

---

### 9. Settings

| Breakpoint | Navigation | Content |
|------------|------------|---------|
| Mobile | Top tabs (scrollable) | Full width panels |
| Tablet | Left sidebar (200px, collapsible) | Right panel |
| Desktop | Left sidebar (240px) | Right panel |

**Tabs Order**: Profile → Notifications → Security → Data → Appearance

---

### 10. AI Assistant

#### 10.1 Chat Sidebar (Desktop)
| State | Width | Position |
|-------|-------|----------|
| Closed | 56px (FAB) | Bottom-right fixed |
| Open | 400px | Right slide-over, full height |

#### 10.2 Chat Modal (Mobile/Tablet)
| Breakpoint | Style | Height |
|------------|-------|--------|
| Mobile | Bottom sheet | 80vh max |
| Tablet | Centered modal | 70vh max |

---

### 11. OCR Receipt Scanner

#### 11.1 Upload/Capture
| Breakpoint | Layout |
|------------|--------|
| Mobile | Full-screen camera (native) |
| Tablet | Centered card (500px) with drag-drop + camera button |
| Desktop | Centered card (600px) with drag-drop + camera button |

#### 11.2 Review Draft
| Breakpoint | Image | Form |
|------------|-------|------|
| Mobile | Top (scrollable, zoomable) | Bottom (fixed, stacked) |
| Tablet | Left (40%) | Right (60%) |
| Desktop | Left (40%) | Right (60%) |

---

## Component-Level Responsive Rules

### Buttons
- Mobile: Full-width by default in forms, `min-h-[48px]` touch target
- Desktop: Auto-width, `min-h-[40px]`

### Inputs
- Mobile: `text-base` (16px) prevents zoom on iOS
- Desktop: `text-base`
- Width: Full in stacked forms, `w-64` to `w-96` in inline forms

### Tables
```css
/* Mobile card transformation */
@media (max-width: 767px) {
  .table-responsive thead { display: none; }
  .table-responsive tbody tr { 
    @apply block p-4 border-b border-slate-200; 
  }
  .table-responsive td { 
    @apply block pb-2; 
  }
  .table-responsive td::before { 
    content: attr(data-label); 
    @apply font-medium text-slate-500 text-sm; 
  }
}
```

### Modals
- Mobile: Bottom sheet (90% height, rounded-t-2xl), drag handle
- Tablet/Desktop: Centered, max-w-lg/lg/xl

### Dropdowns/Selects
- Mobile: Bottom sheet (searchable)
- Desktop: Popover (anchored to trigger)

### Tooltips
- Mobile: Disabled on touch (use tap-to-show pattern or inline help)
- Desktop: Hover + focus

### Charts
- Responsive container: `width: 100%, height: 100%`
- Recharts `ResponsiveContainer`
- Legend position: `layout="vertical"` on mobile, `layout="horizontal"` on desktop

---

## Touch Target Minimums

| Element | Minimum Size |
|---------|--------------|
| Buttons | 48x48dp |
| Links (inline) | 44x44pt (tap area extended via padding) |
| Table rows | 56dp height |
| List items | 56dp height |
| Tab bar items | 48x48dp |
| FAB | 56x56dp |
| Slider thumb | 24x24dp |
| Checkbox/Radio | 24x24dp |
| Switch | 52x32dp |

---

## Typography Scaling

| Token | Mobile | Tablet | Desktop |
|-------|--------|--------|---------|
| `--text-xs` | 11px | 12px | 12px |
| `--text-sm` | 13px | 14px | 14px |
| `--text-base` | 15px | 16px | 16px |
| `--text-lg` | 17px | 18px | 18px |
| `--text-xl` | 19px | 20px | 20px |
| `--text-2xl` | 22px | 24px | 24px |
| `--text-3xl` | 26px | 28px | 30px |
| `--text-4xl` | 30px | 34px | 36px |

*Implemented via `@media` queries adjusting root font-size or utility classes.*

---

## Spacing Adjustments

| Context | Mobile | Tablet | Desktop |
|---------|--------|--------|---------|
| Page padding | 16px (space-4) | 24px (space-6) | 32px (space-8) |
| Card padding | 16px (space-4) | 20px (space-5) | 24px (space-6) |
| Section gap | 24px (space-6) | 32px (space-8) | 40px (space-10) |
| Component gap | 12px (space-3) | 16px (space-4) | 16px (space-4) |

---

## Dark Mode Responsive Considerations

- All breakpoints inherit dark mode tokens automatically via `[data-theme="dark"]`
- Chart colors brighten in dark mode (defined in UI_UX_GUIDELINES.md)
- Shadows reduce in dark mode (or use border instead)
- Focus rings remain primary-500 in both modes

---

## Print Stylesheet

```css
@media print {
  .no-print { display: none !important; }
  .page-container { max-width: none; padding: 0; }
  .dashboard-main { display: block; }
  .metric-card { break-inside: avoid; }
  .chart { page-break-inside: avoid; }
  table { width: 100%; }
  thead { display: table-header-group; }
}
```

---

## Testing Checklist

### Per Breakpoint
- [ ] 320px (iPhone SE)
- [ ] 375px (iPhone 12/13/14)
- [ ] 414px (iPhone Plus/Pro Max)
- [ ] 640px (Mobile landscape)
- [ ] 768px (iPad portrait)
- [ ] 1024px (iPad landscape / small laptop)
- [ ] 1280px (Desktop)
- [ ] 1440px (Large desktop)
- [ ] 1920px (Full HD)

### Per Screen
- [ ] No horizontal overflow
- [ ] Touch targets meet minimums
- [ ] Text readable (no overlap, truncation handled)
- [ ] Images/charts scale appropriately
- [ ] Navigation accessible
- [ ] Forms usable
- [ ] Modals/drawers work correctly
- [ ] Focus visible and logical

### Tools
- Chrome DevTools Device Toolbar
- Firefox Responsive Design Mode
- BrowserStack / Sauce Labs for real device testing
- axe-core for accessibility at each breakpoint

---

*Update this document as responsive issues are discovered during implementation.*