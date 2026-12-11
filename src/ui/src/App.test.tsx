import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { api } from "./api/client";
import type { BookingItem, EventItem, User } from "./types";

vi.mock("./api/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("./api/client")>();
  return {
    ...actual,
    api: {
      register: vi.fn(),
      login: vi.fn(),
      fetchMe: vi.fn(),
      fetchEvents: vi.fn(),
      searchEvents: vi.fn(),
      createEvent: vi.fn(),
      updateEvent: vi.fn(),
      deleteEvent: vi.fn(),
      addSeats: vi.fn(),
      bookTickets: vi.fn(),
      fetchMyBookings: vi.fn(),
      cancelBooking: vi.fn(),
    },
  };
});

const mockedApi = vi.mocked(api);

const futureIso = (days: number) =>
  new Date(Date.now() + days * 24 * 60 * 60 * 1000).toISOString();

const sampleUser: User = {
  id: 2,
  name: "Alex User",
  email: "alex@example.com",
  role: "user",
  created_at: new Date().toISOString(),
};

const sampleEvents: EventItem[] = [
  {
    id: 1,
    event_code: "CON-1",
    name: "Indie Rock Live",
    venue: "City Arena",
    category: "concert",
    event_datetime: futureIso(5),
    ticket_price: 50,
    seats_available: 12,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  },
  {
    id: 2,
    event_code: "SOLD-1",
    name: "Sold Out Gala",
    venue: "Grand Hall",
    category: "theatre",
    event_datetime: futureIso(6),
    ticket_price: 80,
    seats_available: 0,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  },
];

describe("EventBook SPA", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("allows login, displays upcoming events, disables sold-out booking, and books tickets", async () => {
    const user = userEvent.setup();
    mockedApi.login.mockResolvedValue({
      access_token: "jwt-token",
      token_type: "bearer",
      user: sampleUser,
    });
    mockedApi.fetchMe.mockResolvedValue(sampleUser);
    mockedApi.fetchEvents.mockResolvedValue(sampleEvents);
    mockedApi.fetchMyBookings.mockResolvedValue([]);
    mockedApi.bookTickets.mockResolvedValue({
      id: 10,
      user_id: 2,
      event_id: 1,
      tickets: 2,
      total_price: 100,
      booked_at: new Date().toISOString(),
      status: "confirmed",
      event: sampleEvents[0],
    });

    render(<App />);

    await user.type(screen.getByLabelText(/email address/i), "alex@example.com");
    await user.type(screen.getByLabelText(/password/i), "Password123!");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByText("Indie Rock Live")).toBeInTheDocument();
    });

    const bookButtons = screen.getAllByRole("button", { name: /^book$/i });
    expect(bookButtons).toHaveLength(1);
    expect(screen.getByRole("button", { name: /sold out/i })).toBeDisabled();

    await user.click(bookButtons[0]);
    const ticketInput = screen.getByLabelText(/number of tickets/i);
    await user.clear(ticketInput);
    await user.type(ticketInput, "2");
    await user.click(screen.getByRole("button", { name: /confirm booking/i }));

    await waitFor(() => {
      expect(mockedApi.bookTickets).toHaveBeenCalledWith("jwt-token", 1, 2);
    });
  });

  it("shows My Bookings with Cancel button only for cancellable bookings", async () => {
    const user = userEvent.setup();
    const bookings: BookingItem[] = [
      {
        id: 1,
        user_id: 2,
        event_id: 1,
        tickets: 2,
        total_price: 100,
        booked_at: new Date().toISOString(),
        status: "confirmed",
        event: sampleEvents[0],
      },
      {
        id: 2,
        user_id: 2,
        event_id: 2,
        tickets: 1,
        total_price: 80,
        booked_at: new Date().toISOString(),
        status: "cancelled",
        event: sampleEvents[1],
      },
    ];

    localStorage.setItem("eventbook_jwt", "jwt-token");
    mockedApi.fetchMe.mockResolvedValue(sampleUser);
    mockedApi.fetchEvents.mockResolvedValue(sampleEvents);
    mockedApi.fetchMyBookings.mockResolvedValue(bookings);
    mockedApi.cancelBooking.mockResolvedValue({ ...bookings[0], status: "cancelled" });

    render(<App />);
    await waitFor(() => expect(screen.getByText("Indie Rock Live")).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: /my bookings/i }));
    await waitFor(() => expect(screen.getByText("Sold Out Gala")).toBeInTheDocument());

    const cancelButtons = screen.getAllByRole("button", { name: /^cancel$/i });
    expect(cancelButtons).toHaveLength(1);

    await user.click(cancelButtons[0]);
    await waitFor(() => {
      expect(mockedApi.cancelBooking).toHaveBeenCalledWith("jwt-token", 1);
    });
  });

  it("supports event search filters and admin console actions", async () => {
    const user = userEvent.setup();
    const adminUser: User = {
      ...sampleUser,
      id: 1,
      name: "System Admin",
      email: "admin@eventbook.local",
      role: "admin",
    };

    localStorage.setItem("eventbook_jwt", "admin-token");
    mockedApi.fetchMe.mockResolvedValue(adminUser);
    mockedApi.fetchEvents.mockResolvedValue(sampleEvents);
    mockedApi.fetchMyBookings.mockResolvedValue([]);
    mockedApi.searchEvents.mockResolvedValue([sampleEvents[0]]);
    mockedApi.addSeats.mockResolvedValue({ ...sampleEvents[1], seats_available: 25 });

    render(<App />);
    await waitFor(() => expect(screen.getByText("Indie Rock Live")).toBeInTheDocument());

    await user.type(screen.getByLabelText(/event name/i), "Indie");
    await user.click(screen.getByRole("button", { name: /search events/i }));
    await waitFor(() => {
      expect(mockedApi.searchEvents).toHaveBeenCalled();
      expect(screen.queryByText("Sold Out Gala")).not.toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /admin console/i }));
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /create new event/i })).toBeInTheDocument(),
    );

    const addSeatsInput = screen.getByLabelText(/add seats for sold out gala/i);
    await user.type(addSeatsInput, "25");
    const addSeatsButtons = screen.getAllByRole("button", { name: /add seats/i });
    await user.click(addSeatsButtons[1]);

    await waitFor(() => {
      expect(mockedApi.addSeats).toHaveBeenCalledWith("admin-token", 2, 25);
    });
  });
});
