/*
 * The app's UI primitives, styled from the VEEP Platform mockup (plans/261126-1420-ui-mockup-wave).
 * Features import from here; `components/ui` (shadcn/Radix) is the behaviour layer underneath.
 */
export { Alert } from './alert';
export { Badge, Delta, type BadgeTone, type BadgeVariant } from './badge';
export { BrandLogo, BrandMark } from './brand-mark';
export { Button, type ButtonProps } from './button';
export { buttonVariants } from './button-variants';
export { Card, CardBody, CardHeader } from './card';
export { Chip, ChipGroup } from './chip';
export { EMPTY_CELL, FILTER_TRIGGER, FILTER_TRIGGER_ACTIVE, FOCUS_RING, TEXT_LINK } from './control';
export { EmptyState } from './empty-state';
export { FactStrip, type Fact } from './fact-strip';
export { FilterTrigger } from './filter-trigger';
export { Field, Input, Select, Textarea, type InputProps, type SelectOption } from './field';
export { IconButton, type IconButtonProps } from './icon-button';
export { KpiCard, KpiGrid, type KpiTone } from './kpi-card';
export { Modal } from './modal';
export { PageHeader } from './page-header';
export { CardSkeleton, PageSkeleton } from './page-skeleton';
export { skeletonKindOf, type PageSkeletonKind } from './page-skeleton-kind';
export { Pager } from './pager';
export { Pagination } from './pagination';
export { DEFAULT_PAGE_SIZE, PAGE_SIZES, readPageSize } from './page-sizes';
export { pageNumbers } from './pagination-pages';
export { Segmented } from './segmented';
export { Skeleton, SkeletonLines } from './skeleton';
export { Tabs, type TabItem } from './tabs';
export { Toaster } from './toast';
export { VerticalTabs, type VerticalTabItem, type VerticalTabTone } from './vertical-tabs';
export { Toolbar } from './toolbar';
export { ConfirmDialog } from '@/components/confirm-dialog';
export * from './table';
export * from './chart';
