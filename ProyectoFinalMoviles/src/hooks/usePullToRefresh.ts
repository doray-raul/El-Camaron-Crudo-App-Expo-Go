/**
 * FILE: src/hooks/usePullToRefresh.ts  |  "Pull down to reload" of the lists.
 */
import { useCallback, useState } from 'react';

/**
 * "Pull down to refresh" for the lists (the gesture every phone app has).
 * Returns the two props FlatList needs: refreshing and onRefresh.
 */
export function usePullToRefresh(load: () => Promise<unknown>) {
  const [refreshing, setRefreshing] = useState(false);

  /** Shows the spinner while load() runs, even if it fails. */
  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    try {
      await load();
    } finally {
      setRefreshing(false);
    }
  }, [load]);

  return { refreshing, onRefresh };
}
