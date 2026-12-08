/**
 * The six states a table shows inside its shell, so the toolbar and pager stay put (RTS D8):
 *   loading     first load, skeleton rows
 *   reloading   a refetch with rows on screen: keep them, show a thin bar
 *   ready       rows
 *   empty       nothing exists yet
 *   no-results  nothing matches the filters (a different message and a way out)
 *   error       the request failed, with a retry
 */
export type TableState = 'loading' | 'reloading' | 'ready' | 'empty' | 'no-results' | 'error';

/** One place that reads a TanStack query and the active filters into a table state. */
export function tableStateOf({
  isPending,
  isFetching,
  isError,
  hasData,
  rowCount,
  hasFilters,
}: {
  isPending: boolean;
  isFetching: boolean;
  isError: boolean;
  hasData: boolean;
  rowCount: number;
  hasFilters: boolean;
}): TableState {
  if (isError && !hasData) return 'error';
  if (isPending && !hasData) return 'loading';
  if (rowCount === 0) return hasFilters ? 'no-results' : 'empty';
  return isFetching ? 'reloading' : 'ready';
}
