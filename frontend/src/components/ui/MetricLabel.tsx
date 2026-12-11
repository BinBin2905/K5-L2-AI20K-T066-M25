// Tên chỉ số/tham số + InfoTip. Tự nhận diện MetricKey hay ParamKey.
import { InfoTip } from "../ui/InfoTip";
import {
  GLOSSARY_METRICS,
  GLOSSARY_PARAMS,
  METRIC_LABELS,
  type MetricKey,
  type ParamKey,
} from "../../content/glossary";

// Type guard giúp TypeScript phân biệt chính xác key nào là metric, key nào là param
function isMetricKey(k: string): k is MetricKey {
  return k in GLOSSARY_METRICS;
}

export function MetricLabel({
  k,
  name,
  compact,
}: {
  k: MetricKey | ParamKey;
  name?: string;
  compact?: boolean;
}) {
  if (isMetricKey(k)) {
    const e = GLOSSARY_METRICS[k];
    if (compact) return <span title={e.meaning}>{name ?? METRIC_LABELS[k]}</span>;
    return (
      <span className="inline-flex items-center gap-1">
        <span>{name ?? METRIC_LABELS[k]}</span>
        <InfoTip
          meaning={e.meaning}
          howToRead={e.howToRead}
          example={e.example}
        />
      </span>
    );
  }

  const e = GLOSSARY_PARAMS[k];
  return (
    <span className="inline-flex items-center gap-1">
      <span>{name ?? k}</span>
      <InfoTip meaning={e.meaning} howToRead="—" example={e.example} />
    </span>
  );
}
