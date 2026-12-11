import { Calendar, MapPin, Ticket } from "lucide-react";
import type { EventItem } from "../types";

interface EventCardProps {
  event: EventItem;
  onBookClick: (event: EventItem) => void;
}

const CATEGORY_COLORS: Record<string, string> = {
  concert: "bg-purple-100 text-purple-800",
  conference: "bg-sky-100 text-sky-800",
  sports: "bg-emerald-100 text-emerald-800",
  theatre: "bg-amber-100 text-amber-800",
};

export function EventCard({ event, onBookClick }: EventCardProps) {
  const eventDate = new Date(event.event_datetime);
  const hasStarted = eventDate.getTime() <= Date.now();
  const isSoldOut = event.seats_available <= 0;
  const isBookDisabled = hasStarted || isSoldOut;

  const badgeClass =
    CATEGORY_COLORS[event.category.toLowerCase()] ?? "bg-slate-100 text-slate-700";

  let statusLabel = `${event.seats_available} seats left`;
  let statusTone = "text-emerald-700 bg-emerald-50";
  if (hasStarted) {
    statusLabel = "Event started";
    statusTone = "text-slate-600 bg-slate-100";
  } else if (isSoldOut) {
    statusLabel = "Sold out";
    statusTone = "text-rose-700 bg-rose-50";
  } else if (event.seats_available <= 10) {
    statusTone = "text-amber-700 bg-amber-50";
  }

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
      <div>
        <div className="mb-3 flex items-center justify-between gap-2">
          <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${badgeClass}`}>
            {event.category}
          </span>
          <span className="font-mono text-xs font-medium text-slate-500">
            {event.event_code}
          </span>
        </div>

        <h3 className="text-lg font-bold text-slate-900">{event.name}</h3>

        <div className="mt-3 space-y-1.5 text-sm text-slate-600">
          <div className="flex items-center gap-2">
            <MapPin className="h-4 w-4 shrink-0 text-slate-400" />
            <span>{event.venue}</span>
          </div>
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 shrink-0 text-slate-400" />
            <span>
              {eventDate.toLocaleString(undefined, {
                dateStyle: "medium",
                timeStyle: "short",
              })}
            </span>
          </div>
        </div>
      </div>

      <div className="mt-5 border-t border-slate-100 pt-4">
        <div className="mb-3 flex items-center justify-between">
          <div>
            <span className="text-xs text-slate-500">Ticket Price</span>
            <p className="text-xl font-bold tabular-nums text-slate-900">
              ${event.ticket_price.toFixed(2)}
            </p>
          </div>
          <span className={`rounded-full px-2.5 py-1 text-xs font-semibold tabular-nums ${statusTone}`}>
            {statusLabel}
          </span>
        </div>

        <button
          type="button"
          disabled={isBookDisabled}
          onClick={() => onBookClick(event)}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500"
        >
          <Ticket className="h-4 w-4" />
          {hasStarted ? "Event Started" : isSoldOut ? "Sold Out" : "Book"}
        </button>
      </div>
    </article>
  );
}
