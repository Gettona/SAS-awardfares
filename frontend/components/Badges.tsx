type BadgeProps = {
  children: React.ReactNode;
  tone?: "green" | "amber" | "red" | "blue" | "neutral";
};

export function Badge({ children, tone = "neutral" }: BadgeProps) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

export function FreshnessBadge({ value }: { value: string }) {
  const tone =
    value === "Live" || value === "Fresh" ? "green" : value === "Recent" ? "blue" : value === "Estimated" ? "amber" : "red";
  return <Badge tone={tone}>{value}</Badge>;
}

export function ConfidenceBadge({ value }: { value: string }) {
  const normalized = value.toLowerCase();
  const tone = normalized === "high" ? "green" : normalized === "estimated" ? "amber" : "blue";
  return <Badge tone={tone}>{value}</Badge>;
}

export function ValueBadge({ value }: { value: string }) {
  const tone = value === "Excellent value" ? "green" : value === "Good value" ? "blue" : value === "Expensive" ? "red" : "neutral";
  return <Badge tone={tone}>{value}</Badge>;
}

export function EuroBonusStatusBadge({ value }: { value: string }) {
  const tone =
    value === "confirmed" ? "green" : value === "likely" ? "blue" : value === "not_bookable" ? "red" : value === "partner_signal_only" ? "amber" : "neutral";
  return <Badge tone={tone}>{value.replaceAll("_", " ")}</Badge>;
}
