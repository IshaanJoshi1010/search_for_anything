import { List, Color, Icon } from "@raycast/api";
import { MemoryResult } from "../search-memory";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

interface PreviewDetailProps {
  result: MemoryResult;
}

export function PreviewDetail({ result }: PreviewDetailProps) {
  const similarityPct = Math.round(result.similarity * 100);

  return (
    <List.Item.Detail
      markdown={`## ${result.file_name}\n\n${result.snippet || "_No preview available_"}`}
      metadata={
        <List.Item.Detail.Metadata>
          <List.Item.Detail.Metadata.Label
            title="Match Score"
            text={`${similarityPct}%`}
            icon={{
              source: Icon.CircleFilled,
              tintColor:
                similarityPct >= 80
                  ? Color.Green
                  : similarityPct >= 60
                  ? Color.Yellow
                  : Color.Red,
            }}
          />
          <List.Item.Detail.Metadata.Separator />
          <List.Item.Detail.Metadata.Label
            title="File Type"
            text={result.file_type.toUpperCase().replace(".", "")}
          />
          <List.Item.Detail.Metadata.Label title="Size" text={formatBytes(result.file_size)} />
          <List.Item.Detail.Metadata.Separator />
          <List.Item.Detail.Metadata.Label title="Created" text={formatDate(result.created_at)} />
          <List.Item.Detail.Metadata.Label
            title="Modified"
            text={formatDate(result.modified_at)}
          />
          <List.Item.Detail.Metadata.Separator />
          <List.Item.Detail.Metadata.Label title="Path" text={result.file_path} />
        </List.Item.Detail.Metadata>
      }
    />
  );
}
