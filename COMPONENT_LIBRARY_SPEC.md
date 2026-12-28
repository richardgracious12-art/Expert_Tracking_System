# SmartSpend AI - Component Library Specification

This document specifies the complete component library for the SmartSpend AI application, covering web (React/TypeScript/Tailwind) and mobile (React Native/Expo) implementations.

---

## 1. Design Token Integration

All components consume tokens from `DESIGN_SYSTEM_TOKENS.json` via Tailwind config (web) and StyleSheet/Theme provider (mobile).

### Token Categories
- **Colors**: Primary, semantic, category, neutral scales
- **Typography**: Font families, sizes, weights, line heights
- **Spacing**: 4px base scale (space-1 through space-24)
- **Border Radius**: none through full
- **Shadows**: sm through xl
- **Breakpoints**: sm through 2xl
- **Animation**: Durations, easings
- **Z-Index**: Layering system

---

## 2. Core UI Components (Web)

### 2.1 Button
**File**: `apps/web/src/components/ui/Button.tsx`

```tsx
interface ButtonProps {
  variant: 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline';
  size: 'sm' | 'md' | 'lg';
  loading?: boolean;
  disabled?: boolean;
  fullWidth?: boolean;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  onClick?: () => void;
  children: ReactNode;
  type?: 'button' | 'submit' | 'reset';
  className?: string;
}
```

**Variants**:
- **Primary**: bg-primary-500, text-white, hover:bg-primary-600, focus:ring-primary-500
- **Secondary**: bg-slate-100, text-slate-900, hover:bg-slate-200, focus:ring-slate-500
- **Ghost**: transparent, text-slate-600, hover:bg-slate-100, focus:ring-slate-500
- **Danger**: bg-danger-500, text-white, hover:bg-danger-600, focus:ring-danger-500
- **Outline**: border-slate-300, text-slate-700, hover:bg-slate-50, focus:ring-primary-500

**Sizes**:
- sm: h-8 px-3 text-sm
- md: h-10 px-4 text-base
- lg: h-12 px-6 text-base

**States**: Default, Hover, Active (scale-98), Focus (ring-2 ring-offset-2), Disabled (opacity-50 cursor-not-allowed), Loading (spinner, disabled)

---

### 2.2 Input
**File**: `apps/web/src/components/ui/Input.tsx`

```tsx
interface InputProps {
  label?: string;
  placeholder?: string;
  type?: 'text' | 'number' | 'email' | 'password' | 'search' | 'tel' | 'url';
  value: string;
  onChange: (value: string) => void;
  error?: string;
  hint?: string;
  disabled?: boolean;
  required?: boolean;
  leftElement?: ReactNode;
  rightElement?: ReactNode;
  inputMode?: 'none' | 'text' | 'decimal' | 'numeric' | 'tel' | 'search' | 'email' | 'url';
  className?: string;
}
```

**States**: Default, Hover, Focus (ring-2 ring-primary-500/20 border-primary-500), Error (border-danger-500 ring-danger-500/20), Disabled (bg-slate-50 cursor-not-allowed)

**Accessibility**: Associated `<label htmlFor>`, `aria-describedby` for error/hint, `aria-invalid` when error.

---

### 2.3 Select
**File**: `apps/web/src/components/ui/Select.tsx`

```tsx
interface SelectOption {
  value: string;
  label: string;
  icon?: ReactNode;
  color?: string; // For category color dots
  disabled?: boolean;
}

interface SelectProps {
  label?: string;
  placeholder?: string;
  options: SelectOption[];
  value: string;
  onChange: (value: string) => void;
  error?: string;
  hint?: string;
  disabled?: boolean;
  required?: boolean;
  searchable?: boolean;
  multi?: boolean;
  className?: string;
}
```

**Behavior**: 
- Native `<select>` for simple cases
- Custom dropdown (Headless UI / Radix) for searchable, multi-select, or icon/color options
- Keyboard: Arrow keys navigate, Enter selects, Escape closes, Type-to-search

---

### 2.4 DatePicker
**File**: `apps/web/src/components/ui/DatePicker.tsx`

```tsx
interface DatePickerProps {
  label?: string;
  value: Date | null;
  onChange: (date: Date | null) => void;
  error?: string;
  hint?: string;
  disabled?: boolean;
  required?: boolean;
  minDate?: Date;
  maxDate?: Date;
  showTime?: boolean;
  className?: string;
}
```

**Behavior**:
- Input with calendar popover (react-day-picker)
- Keyboard navigation in calendar
- Respects `maxDate={new Date()}` for no-future-dates
- Format: locale-aware (MM/DD/YYYY or DD/MM/YYYY)

---

### 2.5 Card
**File**: `apps/web/src/components/ui/Card.tsx`

```tsx
interface CardProps {
  children: ReactNode;
  className?: string;
  padding?: 'none' | 'sm' | 'md' | 'lg';
  hover?: boolean;
  border?: boolean;
}

interface CardHeaderProps {
  title: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}
```

**Variants**:
- Default: bg-white, border-slate-200, shadow-sm
- Hover: shadow-md transition-shadow
- Metric Card: Specialized for dashboard metrics

---

### 2.6 Table
**File**: `apps/web/src/components/ui/Table.tsx`

```tsx
interface TableProps<T> {
  columns: ColumnDef<T>[];
  data: T[];
  keyExtractor: (row: T) => string;
  onRowClick?: (row: T) => void;
  loading?: boolean;
  emptyMessage?: string;
  pagination?: {
    page: number;
    pageSize: number;
    total: number;
    onPageChange: (page: number) => void;
  };
  className?: string;
}

interface ColumnDef<T> {
  key: string;
  header: string;
  render: (row: T) => ReactNode;
  className?: string;
  headerClassName?: string;
  width?: string;
  sortable?: boolean;
}
```

**Features**:
- Sticky header
- Hover row highlight
- Clickable rows (cursor-pointer)
- Loading skeleton
- Empty state
- Responsive: Mobile card layout via `useMediaQuery`

---

### 2.7 Badge
**File**: `apps/web/src/components/ui/Badge.tsx`

```tsx
interface BadgeProps {
  variant: 'default' | 'success' | 'danger' | 'warning' | 'info' | 'category';
  size: 'sm' | 'md';
  children: ReactNode;
  dotColor?: string; // For category variant
  className?: string;
}
```

**Category Badge**: Shows colored dot + label, uses category color tokens.

---

### 2.8 Modal
**File**: `apps/web/src/components/ui/Modal.tsx`

```tsx
interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  description?: string;
  children: ReactNode;
  size?: 'sm' | 'md' | 'lg' | 'xl' | 'full';
  showCloseButton?: boolean;
  closeOnOverlayClick?: boolean;
  closeOnEscape?: boolean;
}
```

**Behavior**:
- Portal to body
- Focus trap (FocusScope)
- Restore focus on close
- Body scroll lock
- Animation: scale + fade (200ms)
- Sizes: sm(320px), md(400px), lg(560px), xl(720px), full(90vw)

---

### 2.9 Toast
**File**: `apps/web/src/components/ui/Toast.tsx`

```tsx
interface ToastProps {
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message?: string;
  action?: { label: string; onClick: () => void };
  duration?: number; // ms, 0 = persistent
}
```

**Provider**: `ToastProvider` with `useToast()` hook
**Position**: Top-right (desktop), Bottom-center (mobile)
**Animation**: Slide up + fade (300ms)
**Accessibility**: `role="alert"`, `aria-live="polite"`

---

### 2.10 Tooltip
**File**: `apps/web/src/components/ui/Tooltip.tsx`

```tsx
interface TooltipProps {
  content: ReactNode;
  children: ReactElement;
  position?: 'top' | 'bottom' | 'left' | 'right';
  delay?: number;
  className?: string;
}
```

**Behavior**: Hover + focus trigger. Arrow pointing to trigger. Delay 200ms show, 100ms hide.

---

### 2.11 Tabs
**File**: `apps/web/src/components/ui/Tabs.tsx`

```tsx
interface TabsProps {
  tabs: { id: string; label: string; icon?: ReactNode; disabled?: boolean }[];
  activeTab: string;
  onChange: (id: string) => void;
  variant?: 'line' | 'enclosed' | 'soft';
  className?: string;
}
```

**Variants**:
- Line: Bottom border indicator
- Enclosed: Rounded bg for active
- Soft: Subtle bg for active

**Keyboard**: Arrow keys navigate, Home/End, Enter/Space activates.

---

### 2.12 Accordion
**File**: `apps/web/src/components/ui/Accordion.tsx`

```tsx
interface AccordionItem {
  id: string;
  title: string;
  content: ReactNode;
  disabled?: boolean;
}

interface AccordionProps {
  items: AccordionItem[];
  type?: 'single' | 'multiple';
  className?: string;
}
```

**Accessibility**: `aria-expanded`, `aria-controls`, keyboard (Enter/Space toggles).

---

### 2.13 Skeleton
**File**: `apps/web/src/components/ui/Skeleton.tsx`

```tsx
interface SkeletonProps {
  variant: 'text' | 'circular' | 'rectangular' | 'card' | 'table-row';
  width?: string | number;
  height?: string | number;
  className?: string;
}
```

**Animation**: Pulse (duration-normal, easing-standard)

---

### 2.14 EmptyState
**File**: `apps/web/src/components/ui/EmptyState.tsx`

```tsx
interface EmptyStateProps {
  icon: ReactNode;
  title: string;
  description?: string;
  action?: { label: string; onClick: () => void };
  className?: string;
}
```

---

### 2.15 ErrorState
**File**: `apps/web/src/components/ui/ErrorState.tsx`

```tsx
interface ErrorStateProps {
  title: string;
  message: string;
  action?: { label: string; onClick: () => void };
  icon?: ReactNode;
  className?: string;
}
```

---

### 2.16 LoadingSpinner
**File**: `apps/web/src/components/ui/LoadingSpinner.tsx`

```tsx
interface LoadingSpinnerProps {
  size: 'sm' | 'md' | 'lg';
  className?: string;
}
```

---

### 2.17 CategoryBadge
**File**: `apps/web/src/components/ui/CategoryBadge.tsx`

```tsx
interface CategoryBadgeProps {
  category: {
    id: string;
    name: string;
    icon: string; // Lucide icon name
    color: string; // Hex from design tokens
  };
  size?: 'sm' | 'md';
  showIcon?: boolean;
  className?: string;
}
```

---

### 2.18 MetricCard
**File**: `apps/web/src/components/ui/MetricCard.tsx`

```tsx
interface MetricCardProps {
  title: string;
  value: string | number;
  change?: number; // Percentage
  changeLabel?: string; // "vs last month"
  trend?: 'up' | 'down' | 'neutral';
  icon?: ReactNode;
  prefix?: string; // "$"
  suffix?: string;
  className?: string;
}
```

**Change Display**: Green up arrow (positive for income), Red down arrow (positive for expense). Configurable via `trend` prop.

---

### 2.19 Avatar
**File**: `apps/web/src/components/ui/Avatar.tsx`

```tsx
interface AvatarProps {
  src?: string;
  alt?: string;
  fallback?: string; // Initials
  size: 'xs' | 'sm' | 'md' | 'lg' | 'xl';
  shape?: 'circle' | 'square';
  status?: 'online' | 'offline' | 'busy';
  className?: string;
}
```

---

### 2.20 Dropdown
**File**: `apps/web/src/components/ui/Dropdown.tsx`

```tsx
interface DropdownProps {
  trigger: ReactNode;
  items: DropdownItem[];
  align?: 'start' | 'end';
  className?: string;
}

interface DropdownItem {
  label: string;
  onClick: () => void;
  icon?: ReactNode;
  disabled?: boolean;
  danger?: boolean;
  divider?: boolean;
}
```

**Behavior**: Click trigger opens, click outside closes, Escape closes. Keyboard navigation.

---

## 3. Chart Components (Web)

### 3.1 CategoryPieChart
**File**: `apps/web/src/components/charts/CategoryPieChart.tsx`

```tsx
interface CategoryPieChartProps {
  data: { category: string; amount: number; color: string }[];
  total: number;
  onSliceClick?: (category: string) => void;
  height?: number;
  showLegend?: boolean;
  className?: string;
}
```

**Library**: Recharts `<PieChart>`
**Features**: 
- Donut style (innerRadius 60%)
- Center total label
- Category colors from tokens
- Hover tooltip with amount, %
- Click handler for filtering
- Responsive legend (right on desktop, bottom on mobile)
- Animation: Staggered draw (500ms)

---

### 3.2 TrendChart
**File**: `apps/web/src/components/charts/TrendChart.tsx`

```tsx
interface TrendChartProps {
  data: { date: string; income: number; expense: number }[];
  onPointClick?: (date: string, type: 'income' | 'expense') => void;
  height?: number;
  showLegend?: boolean;
  className?: string;
}
```

**Library**: Recharts `<AreaChart>`
**Features**:
- Two areas: income (green-500/20), expense (red-500/20)
- Lines: 2px solid
- X-axis: Date (adaptive tick count)
- Y-axis: Currency (auto-formatted)
- Tooltip: Synchronized, shows both values + net
- Responsive height

---

### 3.3 BudgetProgressBar
**File**: `apps/web/src/components/charts/BudgetProgressBar.tsx`

```tsx
interface BudgetProgressBarProps {
  label: string;
  spent: number;
  total: number;
  period?: string; // "5 days left"
  dailyPace?: number;
  projected?: number;
  showDetails?: boolean;
  className?: string;
}
```

**Features**:
- Horizontal bar (height 8px, rounded-full)
- Color zones: green (<50%), yellow (50-74%), orange (75-89%), red (≥90%)
- Label left, spent/total right
- Optional details: period, daily pace, projected

---

### 3.4 ComparisonBarChart
**File**: `apps/web/src/components/charts/ComparisonBarChart.tsx`

```tsx
interface ComparisonBarChartProps {
  data: { label: string; current: number; previous: number }[];
  metric: 'income' | 'expense' | 'net';
  onBarClick?: (label: string) => void;
  height?: number;
  className?: string;
}
```

**Library**: Recharts `<BarChart>`
**Features**: Grouped bars (current vs previous), value labels on bars, responsive.

---

### 3.5 GoalProgressRing
**File**: `apps/web/src/components/charts/GoalProgressRing.tsx`

```tsx
interface GoalProgressRingProps {
  current: number;
  target: number;
  size?: number; // diameter in px
  strokeWidth?: number;
  showPercentage?: boolean;
  className?: string;
}
```

**Features**: SVG circle with stroke-dasharray animation. Color: green (on track), amber (behind), red (at risk).

---

### 3.6 ChartTooltip
**File**: `apps/web/src/components/charts/ChartTooltip.tsx`

**Shared tooltip component** for all charts with consistent styling:
- bg-slate-900 text-white (dark: bg-slate-100 text-slate-900)
- Rounded-lg, shadow-lg, p-3
- Currency formatting with tabular-nums
- Arrow pointing to data point

---

### 3.7 ChartLegend
**File**: `apps/web/src/components/charts/ChartLegend.tsx`

```tsx
interface ChartLegendProps {
  items: { label: string; color: string; value?: number; onClick?: () => void }[];
  layout?: 'horizontal' | 'vertical';
  className?: string;
}
```

---

## 4. Mobile Components (React Native/Expo)

### 4.1 Theme Provider
**File**: `apps/mobile/src/theme/ThemeProvider.tsx`

Exports design tokens as React Context + `useTheme()` hook. Integrates with `react-native-paper` or custom theme.

---

### 4.2 Button (Mobile)
**File**: `apps/mobile/src/components/ui/Button.tsx`

```tsx
interface ButtonProps extends PressableProps {
  variant: 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline';
  size: 'sm' | 'md' | 'lg';
  loading?: boolean;
  disabled?: boolean;
  fullWidth?: boolean;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  children: ReactNode;
}
```

**Native**: Uses `Pressable` with `react-native-reanimated` for press scale animation (0.96x).
**Touch Target**: Minimum 48x48dp.

---

### 4.3 Input (Mobile)
**File**: `apps/mobile/src/components/ui/Input.tsx`

```tsx
interface InputProps {
  label?: string;
  placeholder?: string;
  value: string;
  onChangeText: (text: string) => void;
  error?: string;
  hint?: string;
  disabled?: boolean;
  required?: boolean;
  keyboardType?: 'default' | 'numeric' | 'decimal-pad' | 'email-address' | 'phone-pad';
  inputMode?: 'none' | 'text' | 'decimal' | 'numeric' | 'tel' | 'search' | 'email' | 'url';
  leftElement?: ReactNode;
  rightElement?: ReactNode;
}
```

**Native**: `TextInput` with floating label animation.

---

### 4.4 Select (Mobile)
**File**: `apps/mobile/src/components/ui/Select.tsx`

**Implementation**: Bottom sheet modal (react-native-bottom-sheet) with searchable list.
**Keyboard**: Arrow navigation, type-to-filter.

---

### 4.5 DatePicker (Mobile)
**File**: `apps/mobile/src/components/ui/DatePicker.tsx`

**Implementation**: `@react-native-community/datetimepicker` (native iOS/Android pickers).

---

### 4.6 Card (Mobile)
**File**: `apps/mobile/src/components/ui/Card.tsx`

```tsx
interface CardProps {
  children: ReactNode;
  style?: ViewStyle;
  onPress?: () => void;
  padding?: number;
}
```

---

### 4.7 BottomTabBar
**File**: `apps/mobile/src/components/navigation/BottomTabBar.tsx`

```tsx
interface TabItem {
  name: string;
  label: string;
  icon: ReactNode;
  activeIcon?: ReactNode;
  badge?: number;
}

interface BottomTabBarProps {
  tabs: TabItem[];
  activeTab: string;
  onChange: (name: string) => void;
  centerTab?: { name: string; icon: ReactNode; size?: 'lg' | 'xl' };
}
```

**Features**:
- 5 tabs max
- Center FAB-style tab for Quick Add
- Active: primary-500, Inactive: slate-400
- Badge support (notification counts)
- Safe area insets handled
- Animation: Spring transition

---

### 4.8 QuickAddSheet
**File**: `apps/mobile/src/components/transactions/QuickAddSheet.tsx`

```tsx
interface QuickAddSheetProps {
  isOpen: boolean;
  onClose: () => void;
  onSave: (data: TransactionInput) => Promise<void>;
  defaultType?: 'expense' | 'income';
  accounts: Account[];
  categories: Category[];
}
```

**Features**:
- Bottom sheet (90% height, max 600px)
- Segmented control: Expense/Income
- Large numeric keypad (custom or `react-native-numeric-input`)
- Horizontal category chips (recent first)
- Account dropdown
- Notes input
- Target: < 10 seconds tap-to-saved
- Haptic feedback on keypad (`expo-haptics`)

---

### 4.9 CameraCapture
**File**: `apps/mobile/src/components/ocr/CameraCapture.tsx`

```tsx
interface CameraCaptureProps {
  onCapture: (uri: string) => void;
  onCancel: () => void;
  flashMode?: 'on' | 'off' | 'auto';
}
```

**Features**:
- `expo-camera` full-screen preview
- Rectangle guide overlay (80% width, corner brackets)
- Flash toggle
- Gallery button
- Auto-detect rectangle (ML Kit / VisionCamera)
- Post-capture: Crop preview with handles
- Retake / Confirm buttons

---

### 4.10 ReceiptReview
**File**: `apps/mobile/src/components/ocr/ReceiptReview.tsx`

```tsx
interface ReceiptReviewProps {
  imageUri: string;
  ocrData: OCRResult;
  onSave: (data: TransactionInput) => void;
  onCancel: () => void;
  accounts: Account[];
  categories: Category[];
}
```

**Layout**: Split view - Image (top, scrollable, zoomable) + Form (bottom, fixed)
**Form**: Pre-filled from OCR, editable

---

### 4.11 SwipeableRow
**File**: `apps/mobile/src/components/ui/SwipeableRow.tsx`

```tsx
interface SwipeableRowProps {
  children: ReactNode;
  leftActions?: SwipeAction[];
  rightActions?: SwipeAction[];
  threshold?: number; // dp to trigger
}

interface SwipeAction {
  label: string;
  icon: ReactNode;
  color: string;
  onPress: () => void;
  haptic?: 'light' | 'medium' | 'heavy';
}
```

**Implementation**: `react-native-gesture-handler` + `react-native-reanimated`
**Defaults**: Left (green) = Edit, Right (red) = Delete

---

### 4.12 PullToRefresh
**File**: `apps/mobile/src/components/ui/PullToRefresh.tsx`

```tsx
interface PullToRefreshProps {
  onRefresh: () => Promise<void>;
  children: ReactNode;
  refreshing?: boolean;
  progressViewOffset?: number;
}
```

**Implementation**: `RefreshControl` (ScrollView/FlatList) or custom animated indicator.

---

## 5. Screen Components

### Web Screens (`apps/web/src/screens/`)
| Screen | File | Key Components |
|--------|------|----------------|
| LandingPage | `LandingPage.tsx` | Hero, FeatureGrid, Footer |
| SignIn | `SignIn.tsx` | AuthCard, Input, Button |
| SignUp | `SignUp.tsx` | AuthCard, Input, Button, Select (currency) |
| ForgotPassword | `ForgotPassword.tsx` | AuthCard, Input, Button |
| OnboardingWelcome | `OnboardingWelcome.tsx` | Stepper, Input, Select, Button |
| OnboardingAccounts | `OnboardingAccounts.tsx` | Stepper, AccountCard, AddAccountModal |
| OnboardingCategories | `OnboardingCategories.tsx` | Stepper, CategoryList, AddCategoryModal |
| OnboardingBudget | `OnboardingBudget.tsx` | Stepper, Input, Toggle, Select |
| OnboardingComplete | `OnboardingComplete.tsx` | Celebration, SummaryCards, Button |
| Dashboard | `Dashboard.tsx` | MetricCard, CategoryPieChart, TrendChart, BudgetProgressBar, TransactionTable, DateRangePicker |
| TransactionsList | `TransactionsList.tsx` | Toolbar, TransactionTable, TransactionModal, FAB (mobile) |
| TransactionModal | `TransactionModal.tsx` | Modal, Input, Select, DatePicker, FileUpload, SegmentedControl |
| BudgetsList | `BudgetsList.tsx` | MetricCard (overall), BudgetCard, BudgetModal |
| BudgetDetail | `BudgetDetail.tsx` | ProgressRing, TransactionTable, BudgetBreakdown |
| BudgetModal | `BudgetModal.tsx` | Modal, Input, Select (multi), DatePicker |
| GoalsList | `GoalsList.tsx` | GoalCard, GoalModal |
| GoalDetail | `GoalDetail.tsx` | GoalProgressRing, ContributionList, WhatIfSimulator |
| GoalModal | `GoalModal.tsx` | Modal, Input, DatePicker, IconPicker, ColorPicker |
| ReportsMonthly | `ReportsMonthly.tsx` | MetricCard, CategoryTable, MerchantTable, TrendChart, ExportButtons |
| ReportBuilder | `ReportBuilder.tsx` | Accordion, Select (multi), DatePicker, ChartPreview, SaveTemplateModal |
| SettingsProfile | `SettingsProfile.tsx` | AvatarUpload, Input, Select, Button |
| SettingsNotifications | `SettingsNotifications.tsx` | Toggle, Slider, Select |
| SettingsSecurity | `SettingsSecurity.tsx` | Input (password), TOTPSetup, SessionList |
| SettingsData | `SettingsData.tsx` | ExportModal, DangerZone |
| SettingsAppearance | `SettingsAppearance.tsx` | Select (theme), Toggle (density), FormatPickers |
| AIChatSidebar | `AIChatSidebar.tsx` | ChatMessages, ChatInput, SuggestedPrompts, TypingIndicator |
| AIInsightCard | `AIInsightCard.tsx` | Card, Badge, Button (ghost) |

### Mobile Screens (`apps/mobile/src/screens/`)
| Screen | File | Key Components |
|--------|------|----------------|
| LandingPage | `LandingPage.tsx` | ScrollView, Button |
| AuthStack | `AuthStack.tsx` | SignIn, SignUp, ForgotPassword (native stack) |
| OnboardingFlow | `OnboardingFlow.tsx` | Stepper, AccountCard, CategoryList, BudgetSetup |
| Dashboard | `Dashboard.tsx` | MetricCard, CategoryPieChart, TrendChart, BudgetProgressBar, TransactionList (card), PullToRefresh |
| TransactionsList | `TransactionsList.tsx` | Toolbar (collapsible), TransactionCard (SwipeableRow), FAB → QuickAddSheet |
| QuickAddSheet | `QuickAddSheet.tsx` | (see component) |
| BudgetsList | `BudgetsList.tsx` | BudgetCard (SwipeableRow), FAB → BudgetModal |
| GoalsList | `GoalsList.tsx` | GoalCard (SwipeableRow), FAB → GoalModal |
| Reports | `Reports.tsx` | MonthlySummary, ReportBuilder (accordion) |
| Settings | `Settings.tsx` | TabView (Profile, Notifications, Security, Data, Appearance) |
| CameraCapture | `CameraCapture.tsx` | (see component) |
| ReceiptReview | `ReceiptReview.tsx` | (see component) |
| AIChat | `AIChat.tsx` | BottomSheet, ChatMessages, ChatInput |

---

## 6. Hooks & Utilities

### 6.1 Custom Hooks (Web)
- `useToast()` - Toast management
- `useModal()` - Modal state management
- `useMediaQuery()` - Breakpoint detection
- `useDebounce()` - Debounced values
- `useLocalStorage()` - Persisted state
- `useAuth()` - Auth context
- `useTransactions()` - Transaction data + mutations
- `useBudgets()` - Budget data + mutations
- `useGoals()` - Goal data + mutations
- `useCategories()` - Category data
- `useAccounts()` - Account data
- `useAIAssistant()` - Chat state + messaging
- `useOCR()` - Receipt scanning state

### 6.2 Custom Hooks (Mobile)
- `useTheme()` - Design tokens
- `useHaptics()` - Haptic feedback
- `useSafeArea()` - Safe area insets
- `useBottomSheet()` - Bottom sheet state
- `useCamera()` - Camera permissions + capture
- `useOCR()` - Receipt scanning
- `useAuth()` - Auth context
- `useTransactions()` - Offline-first with sync queue

---

## 7. TypeScript Types

**Shared Types** (`packages/shared-types/src/index.ts`):
```tsx
type TransactionType = 'income' | 'expense' | 'transfer' | 'refund';
type TransactionStatus = 'pending' | 'cleared' | 'reconciled';
type AccountType = 'cash' | 'bank' | 'credit_card' | 'investment' | 'other';
type BudgetPeriod = 'weekly' | 'monthly' | 'quarterly' | 'yearly' | 'custom';
type GoalStatus = 'active' | 'completed' | 'archived';
type Theme = 'light' | 'dark' | 'system';
type Currency = 'USD' | 'EUR' | 'GBP' | ...; // ISO 4217
```

---

## 8. Storybook Stories

Each component has stories covering:
- All variants
- All sizes
- All states (default, hover, focus, disabled, loading, error)
- With long content
- With RTL
- Dark mode
- Accessibility (axe)

**File naming**: `ComponentName.stories.tsx`

---

## 9. Testing Requirements

### Unit Tests (Vitest + React Testing Library)
- Render with all prop combinations
- User interactions (click, type, keyboard)
- State changes
- Accessibility (axe-core)

### Visual Regression (Chromatic)
- All component states
- All breakpoints
- Dark/light modes

### Integration Tests
- Modal open/close + focus trap
- Form validation + submission
- Chart interactions (hover, click)
- Mobile gestures (swipe, pull-to-refresh)

---

## 10. Implementation Priority

### Phase 1A (Core UI - Week 1-2)
1. Button, Input, Select, Card, Badge
2. Modal, Toast, Tooltip
3. Table, Skeleton, EmptyState, ErrorState
4. ThemeProvider + Tailwind config

### Phase 1B (Forms & Navigation - Week 3)
5. DatePicker, Dropdown, Tabs, Accordion
6. Avatar, LoadingSpinner
7. CategoryBadge, MetricCard
8. Form validation helpers (Zod schemas)

### Phase 1C (Charts - Week 4)
9. CategoryPieChart, TrendChart
10. BudgetProgressBar, GoalProgressRing
11. ComparisonBarChart, ChartTooltip, ChartLegend

### Phase 1D (Mobile - Week 5-6)
12. BottomTabBar, QuickAddSheet
13. CameraCapture, ReceiptReview
14. SwipeableRow, PullToRefresh
15. Mobile adaptations of core components

### Phase 1E (Screens - Week 7-8)
16. All screen components per specification
17. Integration with React Query / TanStack Query
18. Auth flow integration
19. Onboarding flow integration

---

## 11. Developer Handoff Checklist

For each component:
- [ ] TypeScript types exported
- [ ] JSDoc comments for props
- [ ] Storybook stories for all variants/states
- [ ] Unit tests (>80% coverage)
- [ ] Visual regression baseline
- [ ] Accessibility audit (axe)
- [ ] Dark mode verified
- [ ] Responsive at all breakpoints
- [ ] RTL support verified
- [ ] Documentation (README.md in component folder)
- [ ] Changelog entry

---

*This specification is the contract between design and engineering. Update as components are implemented.*