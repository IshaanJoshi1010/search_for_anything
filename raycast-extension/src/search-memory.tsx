import {
  List,
  ActionPanel,
  Action,
  Icon,
  Color,
  getPreferenceValues,
  showToast,
  Toast,
  confirmAlert,
  Alert,
  openWithDefaultApplication,
  showInFinder,
  Clipboard,
} from "@raycast/api";
import { useState, useEffect, useRef } from "react";
import { PreviewDetail } from "./components/PreviewDetail";
import { ResultItem } from "./components/ResultItem";

interface Preferences {
  apiUrl: string;
}

export interface MemoryResult {
  id: string;
  file_name: string;
  file_path: string;
  file_type: string;
  thumbnail_path: string | null;
  similarity: number;
  snippet: string;
  created_at: string;
  modified_at: string;
  file_size: number;
}

export default function SearchMemory() {
  const { apiUrl } = getPreferenceValues<Preferences>();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<MemoryResult[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedItemId, setSelectedItemId] = useState<string | undefined>();
  const debounceTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (debounceTimer.current) clearTimeout(debounceTimer.current);

    if (query.trim().length < 2) {
      setResults([]);
      setIsLoading(false);
      return;
    }

    setIsLoading(true);
    debounceTimer.current = setTimeout(async () => {
      try {
        const params = new URLSearchParams({ q: query, limit: "20" });
        const res = await fetch(`${apiUrl}/search?${params}`);

        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        const data = await res.json();
        setResults(data.results ?? []);
      } catch (err) {
        await showToast({
          style: Toast.Style.Failure,
          title: "Search failed",
          message: "Is the Search Memory backend running?",
        });
        setResults([]);
      } finally {
        setIsLoading(false);
      }
    }, 300);
  }, [query]);

  async function deleteMemory(result: MemoryResult) {
    const confirmed = await confirmAlert({
      title: "Delete Memory",
      message: `Remove "${result.file_name}" from your search index? The original file is not deleted.`,
      primaryAction: { title: "Delete", style: Alert.ActionStyle.Destructive },
    });

    if (!confirmed) return;

    try {
      const res = await fetch(`${apiUrl}/memory/${result.id}`, { method: "DELETE" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);

      setResults((prev) => prev.filter((r) => r.id !== result.id));
      await showToast({ style: Toast.Style.Success, title: "Memory deleted" });
    } catch {
      await showToast({ style: Toast.Style.Failure, title: "Failed to delete memory" });
    }
  }

  const selectedResult = results.find((r) => r.id === selectedItemId);

  return (
    <List
      isLoading={isLoading}
      searchText={query}
      onSearchTextChange={setQuery}
      searchBarPlaceholder="Search your memories..."
      selectedItemId={selectedItemId}
      onSelectionChange={setSelectedItemId}
      isShowingDetail={!!selectedResult}
      throttle
    >
      {results.length === 0 && query.length >= 2 && !isLoading ? (
        <List.EmptyView
          icon={Icon.MagnifyingGlass}
          title="No results found"
          description={`No memories match "${query}"`}
        />
      ) : (
        results.map((result) => (
          <ResultItem
            key={result.id}
            result={result}
            isSelected={result.id === selectedItemId}
            onDelete={() => deleteMemory(result)}
            apiUrl={apiUrl}
          />
        ))
      )}
    </List>
  );
}
