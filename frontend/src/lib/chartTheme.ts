import type { CSSProperties } from "react";

export const DARK_TOOLTIP_CONTENT_STYLE: CSSProperties = {
  backgroundColor: "#0B1224",
  border: "1px solid #334155",
  borderRadius: "10px",
  color: "#F8FAFC",
  fontSize: "12px",
  boxShadow: "0 12px 28px -8px rgba(0, 0, 0, 0.75)",
};

export const DARK_TOOLTIP_ITEM_STYLE: CSSProperties = {
  color: "#F8FAFC",
  fontWeight: 500,
};

export const DARK_TOOLTIP_LABEL_STYLE: CSSProperties = {
  color: "#CBD5E1",
  fontWeight: 600,
  marginBottom: "4px",
};

export const DARK_CHART_TOOLTIP_PROPS = {
  contentStyle: DARK_TOOLTIP_CONTENT_STYLE,
  itemStyle: DARK_TOOLTIP_ITEM_STYLE,
  labelStyle: DARK_TOOLTIP_LABEL_STYLE,
};
