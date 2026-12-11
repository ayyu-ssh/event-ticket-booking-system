import { useCallback, useEffect, useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { api, ApiError } from "./api/client";
import { AdminPanel } from "./components/AdminPanel";
import { AuthView } from "./components/AuthView";
import { BookModal } from "./components/BookModal";
import { EventCard } from "./components/EventCard";
import { EMPTY_FILTERS, EventFilters } from "./components/EventFilters";
import { MyBookingsView } from "./components/MyBookingsView";
import { type ActiveTab, Navbar } from "./components/Navbar";
import type {
  AuthResponse,
  BookingItem,
  EventItem,
  EventPayload,
  SearchFilters,
  User,
} from "./types";

const TOKEN_STORAGE_KEY = "eventbook_jwt";

export function App() {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(TOKEN_STORAGE_KEY),
  );
  const [user, setUser] = useState<User | null>(null);
  const [initializing, setInitializing] = useState<boolean>(Boolean(token));
  const [activeTab, setActiveTab] = useState<ActiveTab>("events");

  const [events, setEvents] = useState<EventItem[]>([]);
  const [adminEvents, setAdminEvents] = useState<EventItem[]>([]);
  const [includePastAdmin, setIncludePastAdmin] = useState(false);
  const [filters, setFilters] = useState<SearchFilters>(EMPTY_FILTERS);
  const [eventsLoading, setEventsLoading] = useState(false);

  const [bookings, setBookings] = useState<BookingItem[]>([]);
  const [bookingsLoading, setBookingsLoading] = useState(false);
  const [cancellingId, setCancellingId] = useState<number | null>(null);

  const [bookingEvent, setBookingEvent] = useState<EventItem | null>(null);
  const [banner, setBanner] = useState<{ type: "success" | "error"; text: string } | null>(
    null,
  );

  const handleLogout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setUser(null);
    setEvents([]);
    setAdminEvents([]);
    setBookings([]);
    setActiveTab("events");
  }, []);

  const loadEvents = useCallback(async (authToken: string) => {
    setEventsLoading(true);
    try {
      const list = await api.fetchEvents(authToken);
      setEvents(list);
    } catch (err) {
      setBanner({
        type: "error",
        text: err instanceof ApiError ? err.message : "Failed to load events.",
      });
    } finally {
      setEventsLoading(false);
    }
  }, []);

  const loadAdminEvents = useCallback(
    async (authToken: string, includePast: boolean) => {
      try {
        const list = await api.fetchEvents(authToken, includePast);
        setAdminEvents(list);
      } catch (err) {
        setBanner({
          type: "error",
          text: err instanceof ApiError ? err.message : "Failed to load admin events.",
        });
      }
    },
    [],
  );

  const loadBookings = useCallback(async (authToken: string) => {
    setBookingsLoading(true);
    try {
      const list = await api.fetchMyBookings(authToken);
      setBookings(list);
    } catch (err) {
      setBanner({
        type: "error",
        text: err instanceof ApiError ? err.message : "Failed to load bookings.",
      });
    } finally {
      setBookingsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!token) {
      setInitializing(false);
      return;
    }
    let cancelled = false;
    api
      .fetchMe(token)
      .then((me) => {
        if (cancelled) return;
        setUser(me);
        loadEvents(token);
        loadBookings(token);
        if (me.role === "admin") {
          loadAdminEvents(token, includePastAdmin);
        }
      })
      .catch(() => {
        if (!cancelled) handleLogout();
      })
      .finally(() => {
        if (!cancelled) setInitializing(false);
      });
    return () => {
      cancelled = true;
    };
  }, [token, includePastAdmin, handleLogout, loadEvents, loadBookings, loadAdminEvents]);

  function handleAuthenticated(auth: AuthResponse) {
    localStorage.setItem(TOKEN_STORAGE_KEY, auth.access_token);
    setToken(auth.access_token);
    setUser(auth.user);
    setBanner(null);
  }

  async function handleSearch() {
    if (!token) return;
    setEventsLoading(true);
    setBanner(null);
    try {
      const results = await api.searchEvents(token, filters);
      setEvents(results);
    } catch (err) {
      setBanner({
        type: "error",
        text: err instanceof ApiError ? err.message : "Search failed.",
      });
    } finally {
      setEventsLoading(false);
    }
  }

  async function handleResetSearch() {
    setFilters(EMPTY_FILTERS);
    if (token) {
      await loadEvents(token);
    }
  }

  async function handleConfirmBooking(eventId: number, tickets: number) {
    if (!token) return;
    const created = await api.bookTickets(token, eventId, tickets);
    setBookingEvent(null);
    setBanner({
      type: "success",
      text: `Booked ${created.tickets} ticket(s) for ${created.event.name} ($${created.total_price.toFixed(2)}).`,
    });
    await Promise.all([
      loadEvents(token),
      loadBookings(token),
      user?.role === "admin" ? loadAdminEvents(token, includePastAdmin) : Promise.resolve(),
    ]);
  }

  async function handleCancelBooking(bookingId: number) {
    if (!token) return;
    setCancellingId(bookingId);
    setBanner(null);
    try {
      const updated = await api.cancelBooking(token, bookingId);
      setBanner({
        type: "success",
        text: `Cancelled booking for ${updated.event.name}. Seats have been returned.`,
      });
      await Promise.all([
        loadEvents(token),
        loadBookings(token),
        user?.role === "admin" ? loadAdminEvents(token, includePastAdmin) : Promise.resolve(),
      ]);
    } catch (err) {
      setBanner({
        type: "error",
        text: err instanceof ApiError ? err.message : "Failed to cancel booking.",
      });
    } finally {
      setCancellingId(null);
    }
  }

  async function refreshAllAfterAdminMutation(message: string) {
    if (!token) return;
    setBanner({ type: "success", text: message });
    await Promise.all([
      loadEvents(token),
      loadAdminEvents(token, includePastAdmin),
      loadBookings(token),
    ]);
  }

  async function handleCreateEvent(payload: EventPayload) {
    if (!token) return;
    const created = await api.createEvent(token, payload);
    await refreshAllAfterAdminMutation(`Created event "${created.name}".`);
  }

  async function handleUpdateEvent(eventId: number, payload: EventPayload) {
    if (!token) return;
    const updated = await api.updateEvent(token, eventId, payload);
    await refreshAllAfterAdminMutation(`Updated event "${updated.name}".`);
  }

  async function handleDeleteEvent(eventId: number) {
    if (!token) return;
    await api.deleteEvent(token, eventId);
    await refreshAllAfterAdminMutation("Event deleted.");
  }

  async function handleAddSeats(eventId: number, seats: number) {
    if (!token) return;
    const updated = await api.addSeats(token, eventId, seats);
    await refreshAllAfterAdminMutation(
      `Added ${seats} seat(s) to "${updated.name}" (now ${updated.seats_available} available).`,
    );
  }

  if (initializing) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Restoring your session...
      </div>
    );
  }

  if (!token || !user) {
    return <AuthView onAuthenticated={handleAuthenticated} />;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar
        user={user}
        activeTab={activeTab}
        onSelectTab={(tab) => {
          setActiveTab(tab);
          setBanner(null);
        }}
        onLogout={handleLogout}
      />

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {banner && (
          <div
            role="status"
            className={`mb-6 flex items-center gap-2.5 rounded-xl border px-4 py-3 text-sm font-medium ${
              banner.type === "success"
                ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                : "border-rose-200 bg-rose-50 text-rose-800"
            }`}
          >
            {banner.type === "success" && <CheckCircle2 className="h-4 w-4 shrink-0" />}
            <span>{banner.text}</span>
          </div>
        )}

        {activeTab === "events" && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                Upcoming Events
              </h1>
              <p className="mt-1 text-sm text-slate-600">
                Search by title, venue, category, date range, or ticket price.
              </p>
            </div>

            <EventFilters
              filters={filters}
              onChange={setFilters}
              onSearch={handleSearch}
              onReset={handleResetSearch}
              loading={eventsLoading}
            />

            {eventsLoading ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">
                Loading upcoming events...
              </div>
            ) : events.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
                <p className="text-base font-semibold text-slate-800">
                  No matching upcoming events
                </p>
                <p className="mt-1 text-sm text-slate-500">
                  Try clearing your filters or check back soon.
                </p>
              </div>
            ) : (
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                {events.map((evt) => (
                  <EventCard
                    key={evt.id}
                    event={evt}
                    onBookClick={(selected) => setBookingEvent(selected)}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === "bookings" && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                My Bookings
              </h1>
              <p className="mt-1 text-sm text-slate-600">
                Review your ticket reservations or cancel before an event begins.
              </p>
            </div>

            <MyBookingsView
              bookings={bookings}
              loading={bookingsLoading}
              cancellingId={cancellingId}
              onCancel={handleCancelBooking}
            />
          </div>
        )}

        {activeTab === "admin" && user.role === "admin" && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                Admin Console
              </h1>
              <p className="mt-1 text-sm text-slate-600">
                Create, update, delete events, and manage seat inventory.
              </p>
            </div>

            <AdminPanel
              events={adminEvents}
              includePast={includePastAdmin}
              onToggleIncludePast={setIncludePastAdmin}
              onCreate={handleCreateEvent}
              onUpdate={handleUpdateEvent}
              onDelete={handleDeleteEvent}
              onAddSeats={handleAddSeats}
            />
          </div>
        )}
      </main>

      {bookingEvent && (
        <BookModal
          event={bookingEvent}
          onClose={() => setBookingEvent(null)}
          onConfirm={handleConfirmBooking}
        />
      )}
    </div>
  );
}

export default App;
