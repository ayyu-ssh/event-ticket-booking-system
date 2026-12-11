import { Calendar, MapPin, Ticket, XCircle } from "lucide-react";
import type { BookingItem } from "../types";

interface MyBookingsViewProps {
  bookings: BookingItem[];
  loading: boolean;
  cancellingId: number | null;
  onCancel: (bookingId: number) => Promise<void>;
}

export function MyBookingsView({
  bookings,
  loading,
  cancellingId,
  onCancel,
}: MyBookingsViewProps) {
  if (loading) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">
        Loading your bookings...
      </div>
    );
  }

  if (bookings.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
        <Ticket className="mx-auto mb-3 h-8 w-8 text-slate-400" />
        <h3 className="text-base font-semibold text-slate-800">No bookings yet</h3>
        <p className="mt-1 text-sm text-slate-500">
          Browse upcoming events and book your first ticket!
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {bookings.map((booking) => {
        const eventDate = new Date(booking.event.event_datetime);
        const canCancel =
          booking.status === "confirmed" && eventDate.getTime() > Date.now();

        return (
          <div
            key={booking.id}
            className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center"
          >
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-xs font-semibold text-indigo-600">
                  {booking.event.event_code}
                </span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide ${
                    booking.status === "confirmed"
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-rose-100 text-rose-800"
                  }`}
                >
                  {booking.status}
                </span>
              </div>

              <h3 className="text-lg font-bold text-slate-900">{booking.event.name}</h3>

              <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-slate-600">
                <span className="inline-flex items-center gap-1.5">
                  <MapPin className="h-4 w-4 text-slate-400" />
                  {booking.event.venue}
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Calendar className="h-4 w-4 text-slate-400" />
                  {eventDate.toLocaleString(undefined, {
                    dateStyle: "medium",
                    timeStyle: "short",
                  })}
                </span>
              </div>

              <p className="text-xs text-slate-500">
                Booked on{" "}
                {new Date(booking.booked_at).toLocaleString(undefined, {
                  dateStyle: "medium",
                  timeStyle: "short",
                })}
              </p>
            </div>

            <div className="flex flex-row items-center justify-between gap-6 border-t border-slate-100 pt-3 sm:border-t-0 sm:pt-0">
              <div className="text-left sm:text-right">
                <p className="text-sm font-semibold text-slate-700">
                  {booking.tickets} {booking.tickets === 1 ? "ticket" : "tickets"}
                </p>
                <p className="text-xl font-bold tabular-nums text-slate-900">
                  ${booking.total_price.toFixed(2)}
                </p>
              </div>

              {canCancel && (
                <button
                  type="button"
                  disabled={cancellingId === booking.id}
                  onClick={() => onCancel(booking.id)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-sm font-semibold text-rose-700 transition hover:bg-rose-100 disabled:opacity-60"
                >
                  <XCircle className="h-4 w-4" />
                  {cancellingId === booking.id ? "Cancelling..." : "Cancel"}
                </button>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
