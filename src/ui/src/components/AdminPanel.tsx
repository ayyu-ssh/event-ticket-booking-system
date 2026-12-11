import { useState } from "react";
import { Pencil, Plus, PlusCircle, Trash2 } from "lucide-react";
import type { EventItem, EventPayload } from "../types";

interface AdminPanelProps {
  events: EventItem[];
  includePast: boolean;
  onToggleIncludePast: (next: boolean) => void;
  onCreate: (payload: EventPayload) => Promise<void>;
  onUpdate: (eventId: number, payload: EventPayload) => Promise<void>;
  onDelete: (eventId: number) => Promise<void>;
  onAddSeats: (eventId: number, seats: number) => Promise<void>;
}

interface EventFormState {
  event_code: string;
  name: string;
  venue: string;
  category: string;
  event_datetime: string;
  ticket_price: string;
  seats_available: string;
}

function toDatetimeLocalValue(iso: string): string {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

const INITIAL_FORM: EventFormState = {
  event_code: "",
  name: "",
  venue: "",
  category: "concert",
  event_datetime: "",
  ticket_price: "",
  seats_available: "",
};

export function AdminPanel({
  events,
  includePast,
  onToggleIncludePast,
  onCreate,
  onUpdate,
  onDelete,
  onAddSeats,
}: AdminPanelProps) {
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState<EventFormState>(INITIAL_FORM);
  const [seatInputs, setSeatInputs] = useState<Record<number, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  function startEdit(evt: EventItem) {
    setEditingId(evt.id);
    setError(null);
    setForm({
      event_code: evt.event_code,
      name: evt.name,
      venue: evt.venue,
      category: evt.category,
      event_datetime: toDatetimeLocalValue(evt.event_datetime),
      ticket_price: String(evt.ticket_price),
      seats_available: String(evt.seats_available),
    });
  }

  function cancelEdit() {
    setEditingId(null);
    setForm(INITIAL_FORM);
    setError(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const payload: EventPayload = {
        event_code: form.event_code.trim(),
        name: form.name.trim(),
        venue: form.venue.trim(),
        category: form.category.trim().toLowerCase(),
        event_datetime: new Date(form.event_datetime).toISOString(),
        ticket_price: Number(form.ticket_price),
        seats_available: Number(form.seats_available),
      };
      if (editingId !== null) {
        await onUpdate(editingId, payload);
      } else {
        await onCreate(payload);
      }
      cancelEdit();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save event.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleAddSeatsSubmit(eventId: number) {
    const raw = seatInputs[eventId] ?? "";
    const seats = Number(raw);
    if (!Number.isInteger(seats) || seats < 1) {
      setError("Seats to add must be a whole number of at least 1.");
      return;
    }
    setError(null);
    try {
      await onAddSeats(eventId, seats);
      setSeatInputs((prev) => ({ ...prev, [eventId]: "" }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add seats.");
    }
  }

  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
            <PlusCircle className="h-5 w-5 text-indigo-600" />
            {editingId !== null ? "Update Event" : "Create New Event"}
          </h2>
          {editingId !== null && (
            <button
              type="button"
              onClick={cancelEdit}
              className="text-sm font-medium text-slate-600 hover:text-slate-900"
            >
              Cancel Edit
            </button>
          )}
        </div>

        {error && (
          <div
            role="alert"
            className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <label htmlFor="evt-code" className="mb-1 block text-xs font-semibold text-slate-600">
              Event Code
            </label>
            <input
              id="evt-code"
              type="text"
              required
              value={form.event_code}
              onChange={(e) => setForm({ ...form, event_code: e.target.value })}
              placeholder="CONF-2027"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div>
            <label htmlFor="evt-name" className="mb-1 block text-xs font-semibold text-slate-600">
              Event Name
            </label>
            <input
              id="evt-name"
              type="text"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="Global Dev Summit"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div>
            <label htmlFor="evt-venue" className="mb-1 block text-xs font-semibold text-slate-600">
              Venue
            </label>
            <input
              id="evt-venue"
              type="text"
              required
              value={form.venue}
              onChange={(e) => setForm({ ...form, venue: e.target.value })}
              placeholder="Convention Center"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div>
            <label htmlFor="evt-category" className="mb-1 block text-xs font-semibold text-slate-600">
              Category
            </label>
            <select
              id="evt-category"
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
            >
              <option value="concert">Concert</option>
              <option value="conference">Conference</option>
              <option value="sports">Sports</option>
              <option value="theatre">Theatre</option>
            </select>
          </div>

          <div>
            <label htmlFor="evt-datetime" className="mb-1 block text-xs font-semibold text-slate-600">
              Date &amp; Time
            </label>
            <input
              id="evt-datetime"
              type="datetime-local"
              required
              value={form.event_datetime}
              onChange={(e) => setForm({ ...form, event_datetime: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="evt-price" className="mb-1 block text-xs font-semibold text-slate-600">
                Price ($)
              </label>
              <input
                id="evt-price"
                type="number"
                min="0"
                step="0.01"
                required
                value={form.ticket_price}
                onChange={(e) => setForm({ ...form, ticket_price: e.target.value })}
                placeholder="49.99"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            <div>
              <label htmlFor="evt-seats" className="mb-1 block text-xs font-semibold text-slate-600">
                Seats
              </label>
              <input
                id="evt-seats"
                type="number"
                min="0"
                step="1"
                required
                value={form.seats_available}
                onChange={(e) => setForm({ ...form, seats_available: e.target.value })}
                placeholder="100"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>
          </div>

          <div className="flex items-end sm:col-span-2 lg:col-span-3">
            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-60"
            >
              {submitting
                ? "Saving..."
                : editingId !== null
                  ? "Save Changes"
                  : "Create Event"}
            </button>
          </div>
        </form>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-bold text-slate-900">Manage Events</h2>
          <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-slate-600">
            <input
              type="checkbox"
              checked={includePast}
              onChange={(e) => onToggleIncludePast(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
            />
            Show past events
          </label>
        </div>

        {events.length === 0 ? (
          <p className="text-sm text-slate-500">No events found.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {events.map((evt) => (
              <div
                key={evt.id}
                className="flex flex-col justify-between gap-4 py-4 lg:flex-row lg:items-center"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-indigo-600">
                      {evt.event_code}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium capitalize text-slate-700">
                      {evt.category}
                    </span>
                  </div>
                  <h3 className="font-semibold text-slate-900">{evt.name}</h3>
                  <p className="text-xs text-slate-500">
                    {evt.venue} ·{" "}
                    {new Date(evt.event_datetime).toLocaleString(undefined, {
                      dateStyle: "medium",
                      timeStyle: "short",
                    })}{" "}
                    · ${evt.ticket_price.toFixed(2)} ·{" "}
                    <strong className="text-slate-700">{evt.seats_available} seats</strong>
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <div className="flex items-center gap-1.5">
                    <input
                      type="number"
                      min="1"
                      step="1"
                      aria-label={`Add seats for ${evt.name}`}
                      placeholder="+Seats"
                      value={seatInputs[evt.id] ?? ""}
                      onChange={(e) =>
                        setSeatInputs((prev) => ({ ...prev, [evt.id]: e.target.value }))
                      }
                      className="w-24 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs outline-none focus:border-indigo-500"
                    />
                    <button
                      type="button"
                      onClick={() => handleAddSeatsSubmit(evt.id)}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                    >
                      <Plus className="h-3.5 w-3.5" />
                      Add Seats
                    </button>
                  </div>

                  <button
                    type="button"
                    onClick={() => startEdit(evt)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    <Pencil className="h-3.5 w-3.5" />
                    Edit
                  </button>

                  <button
                    type="button"
                    onClick={() => onDelete(evt.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
