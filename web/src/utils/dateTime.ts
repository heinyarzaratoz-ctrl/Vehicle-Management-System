export const VMS_TIME_ZONE = "Asia/Yangon";

function parseDate(value?: string | null) {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

function dateParts(date: Date) {
  const formatter = new Intl.DateTimeFormat("en-US", {
    timeZone: VMS_TIME_ZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
  return Object.fromEntries(formatter.formatToParts(date).map((part) => [part.type, part.value]));
}

export function formatVmsDateTime(value?: string | null) {
  const date = parseDate(value);
  if (!date) return value || "-";
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: VMS_TIME_ZONE,
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  }).format(date);
}

export function toVmsDateTimeLocal(value?: string | null) {
  const date = parseDate(value);
  if (!date) return "";
  const parts = dateParts(date);
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`;
}
