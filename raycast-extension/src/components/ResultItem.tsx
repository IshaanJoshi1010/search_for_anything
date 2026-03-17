import {
  List,
  ActionPanel,
  Action,
  Icon,
  Color,
  Clipboard,
  showInFinder,
  openWithDefaultApplication,
} from "@raycast/api";
import { MemoryResult } from "../search-memory";
import { PreviewDetail } from "./PreviewDetail";

const FILE_TYPE_ICONS: Record<string, { source: Icon; tintColor?: Color }> = {
  ".pdf": { source: Icon.Document, tintColor: Color.Red },
  ".txt": { source: Icon.Document, tintColor: Color.Blue },
  ".md": { source: Icon.Document, tintColor: Color.Purple },
  ".png": { source: Icon.Image, tintColor: Color.Green },
  ".jpg": { source: Icon.Image, tintColor: Color.Green },
  ".jpeg": { source: Icon.Image, tintColor: Color.Green },
  ".gif": { source: Icon.Image, tintColor: Color.Yellow },
  ".mp4": { source: Icon.Video, tintColor: Color.Blue },
  ".mov": { source: Icon.Video, tintColor: Color.Blue },
  ".mp3": { source: Icon.Music, tintColor: Color.Orange },
  ".m4a": { source: Icon.Music, tintColor: Color.Orange },
  ".wav": { source: Icon.Music, tintColor: Color.Orange },
};

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

interface ResultItemProps {
  result: MemoryResult;
  isSelected: boolean;
  onDelete: () => void;
  apiUrl: string;
}

export function ResultItem({ result, isSelected, onDelete, apiUrl }: ResultItemProps) {
  const icon = FILE_TYPE_ICONS[result.file_type] ?? { source: Icon.Document };
  const similarityPct = Math.round(result.similarity * 100);
  const similarityColor =
    similarityPct >= 80 ? Color.Green : similarityPct >= 60 ? Color.Yellow : Color.SecondaryText;

  return (
    <List.Item
      id={result.id}
      icon={icon}
      title={result.file_name}
      subtitle={result.snippet.slice(0, 80)}
      accessories={[
        {
          tag: { value: `${similarityPct}%`, color: similarityColor },
          tooltip: "Similarity score",
        },
        {
          text: formatDate(result.created_at),
          tooltip: "Created",
        },
        {
          text: formatBytes(result.file_size),
          tooltip: "File size",
        },
      ]}
      detail={isSelected ? <PreviewDetail result={result} /> : undefined}
      actions={
        <ActionPanel>
          <ActionPanel.Section>
            <Action
              title="Open File"
              icon={Icon.ArrowRight}
              onAction={() => openWithDefaultApplication(result.file_path)}
            />
            <Action
              title="Show in Finder"
              icon={Icon.Finder}
              onAction={() => showInFinder(result.file_path)}
            />
            <Action
              title="Copy File Path"
              icon={Icon.Clipboard}
              onAction={() => Clipboard.copy(result.file_path)}
            />
          </ActionPanel.Section>
          <ActionPanel.Section>
            <Action
              title="Delete from Memory"
              icon={Icon.Trash}
              style={Action.Style.Destructive}
              onAction={onDelete}
            />
          </ActionPanel.Section>
        </ActionPanel>
      }
    />
  );
}
