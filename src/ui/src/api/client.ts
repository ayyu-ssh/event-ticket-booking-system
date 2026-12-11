import type {
  AuthResponse,
  BookingItem,
  EventItem,
  EventPayload,
  SearchFilters,
  User,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    if (data && typeof data.detail === "string") {
      message = data.detail;
    } else if (data && Array.isArray(data.detail) && data.detail[0]?.msg) {
      message = data.detail[0].msg;
    }
    throw new ApiError(message, response.status);
  }

  return data as T;
}

export const api = {
  register(payload: { name: string; email: string; password: string }) {
    return request<AuthResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  login(payload: { email: string; password: string }) {
    return request<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  fetchMe(token: string) {
    return request<User>("/api/auth/me", {}, token);
  },

  fetchEvents(token: string, includePast = false) {
    const query = includePast ? "?include_past=true" : "";
    return request<EventItem[]>(`/api/events${query}`, {}, token);
  },

  searchEvents(token: string, filters: SearchFilters) {
    const params = new URLSearchParams();
    if (filters.name.trim()) params.set("name", filters.name.trim());
    if (filters.venue.trim()) params.set("venue", filters.venue.trim());
    if (filters.category.trim()) params.set("category", filters.category.trim());
    if (filters.startDate) {
      params.set("start_date", new Date(`${filters.startDate}T00:00:00`).toISOString());
    }
    if (filters.endDate) {
      params.set("end_date", new Date(`${filters.endDate}T23:59:59`).toISOString());
    }
    if (filters.minPrice.trim()) params.set("min_price", filters.minPrice.trim());
    if (filters.maxPrice.trim()) params.set("max_price", filters.maxPrice.trim());

    const qs = params.toString();
    return request<EventItem[]>(
      qs ? `/api/events/search?${qs}` : "/api/events/search",
      {},
      token,
    );
  },

  createEvent(token: string, payload: EventPayload) {
    return request<EventItem>(
      "/api/events",
      { method: "POST", body: JSON.stringify(payload) },
      token,
    );
  },

  updateEvent(token: string, eventId: number, payload: Partial<EventPayload>) {
    return request<EventItem>(
      `/api/events/${eventId}`,
      { method: "PUT", body: JSON.stringify(payload) },
      token,
    );
  },

  deleteEvent(token: string, eventId: number) {
    return request<void>(`/api/events/${eventId}`, { method: "DELETE" }, token);
  },

  addSeats(token: string, eventId: number, seats: number) {
    return request<EventItem>(
      `/api/events/${eventId}/add-seats`,
      { method: "POST", body: JSON.stringify({ seats }) },
      token,
    );
  },

  bookTickets(token: string, eventId: number, tickets: number) {
    return request<BookingItem>(
      `/api/events/${eventId}/book`,
      { method: "POST", body: JSON.stringify({ tickets }) },
      token,
    );
  },

  fetchMyBookings(token: string) {
    return request<BookingItem[]>("/api/bookings/me", {}, token);
  },

  cancelBooking(token: string, bookingId: number) {
    return request<BookingItem>(
      `/api/bookings/${bookingId}/cancel`,
      { method: "POST" },
      token,
    );
  },
};
