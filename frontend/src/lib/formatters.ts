const ITEM_PREFIX_LABELS: Record<string, string> = {
  Duration: "Flow Duration",
  BytesRate: "Bytes/s",
  PacketRate: "Packet Rate",
  Protocol: "Protocol",
  DstPort: "Dst Port",
  Packets: "Packets",
  PayloadBytes: "Payload Bytes",
  PayloadMean: "Mean Payload",
  FwdInitWin: "Fwd Init Win",
  SynFlags: "SYN Flags",
  RstFlags: "RST Flags",
  AckRatio: "ACK Ratio",
  PshRatio: "PSH Ratio",
  PacketIAT: "Packet IAT",
  DownUpRatio: "Down/Up Ratio",
  Handshake: "TCP Handshake",
};

const FEATURE_LABELS: Record<string, string> = {
  protocol: "Protocol",
  dst_port: "Destination Port",
  duration: "Flow Duration",
  packets_count: "Total Packets",
  fwd_packets_count: "Forward Packets",
  bwd_packets_count: "Backward Packets",
  total_payload_bytes: "Total Payload Bytes",
  payload_bytes_mean: "Mean Payload Size",
  fwd_init_win_bytes: "Fwd Init Window",
  bytes_rate: "Flow Bytes/s",
  packets_rate: "Packet Rate",
  down_up_rate: "Down/Up Ratio",
  syn_flag_counts: "SYN Flag Count",
  rst_flag_counts: "RST Flag Count",
  ack_flag_percentage_in_total: "ACK Flag Ratio",
  psh_flag_percentage_in_total: "PSH Flag Ratio",
  packets_IAT_mean: "Packet IAT Mean",
  handshake_state: "TCP Handshake",
};

export const TRAFFIC_CHART_PALETTE: string[] = [
  "#6366F1",
  "#38BDF8",
  "#F43F5E",
  "#F59E0B",
  "#10B981",
  "#A855F7",
  "#FB7185",
  "#2DD4BF",
  "#818CF8",
  "#F97316",
  "#22D3EE",
  "#EC4899",
  "#84CC16",
  "#EAB308",
];

export function formatReadableRuleItem(token: string): { feature: string; bucket: string } {
  const idx = token.indexOf("_");
  if (idx === -1) {
    return { feature: token, bucket: "" };
  }
  const rawPrefix = token.slice(0, idx);
  const rawBucket = token.slice(idx + 1).replaceAll("_", " ");
  const friendlyPrefix =
    ITEM_PREFIX_LABELS[rawPrefix] ??
    rawPrefix.replace(/([a-z])([A-Z])/g, "$1 $2");
  return { feature: friendlyPrefix, bucket: rawBucket };
}

export function formatReadableFeatureName(featureName: string): string {
  return (
    FEATURE_LABELS[featureName] ??
    featureName
      .replaceAll("_", " ")
      .replace(/\b\w/g, (ch) => ch.toUpperCase())
  );
}

export function formatIntegerCount(value: number): string {
  return new Intl.NumberFormat("en-US").format(Math.round(value));
}

export function formatPercentRatio(ratio: number, digits = 1): string {
  return `${(ratio * 100).toFixed(digits)}%`;
}

export function formatFileSize(bytes: number): string {
  if (bytes >= 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  if (bytes >= 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${bytes} B`;
}

export function formatIsoTimestamp(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("vi-VN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function isBenignTrafficLabel(label: string): boolean {
  const normalized = label.trim().toLowerCase();
  return normalized === "benign" || normalized === "normal";
}

export function getTrafficBadgeClass(label: string): string {
  if (isBenignTrafficLabel(label)) {
    return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
  }
  if (label.toLowerCase() === "uncovered") {
    return "bg-amber-500/15 text-amber-300 border-amber-500/30";
  }
  if (label.toLowerCase().includes("ddos") || label.toLowerCase().includes("dos")) {
    return "bg-rose-500/15 text-rose-300 border-rose-500/35";
  }
  if (label.toLowerCase().includes("brute") || label.toLowerCase().includes("sql")) {
    return "bg-amber-500/15 text-amber-300 border-amber-500/35";
  }
  return "bg-violet-500/15 text-violet-300 border-violet-500/35";
}
