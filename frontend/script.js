
const API_BASE_URL = "https://snovasys-booking-system.onrender.com";

// DISPLAY MESSAGES
function showMessage(text) {
    document.getElementById("message").textContent = text;
}

// REGISTER
async function register() {
    const name = document.getElementById("regName").value.trim();
    const email = document.getElementById("regEmail").value.trim();
    const password = document.getElementById("regPassword").value;
    const role = document.getElementById("regRole").value;

    try {
        const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, email, password, role })
        });

        const data = await response.json();
        showMessage(data.message || data.error || "Registration failed.");

    } catch (error) {
        showMessage("Cannot connect to backend. Check Flask server.");
        console.error(error);
    }
}

// LOGIN
async function login() {
    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;

    if (!email || !password) {
        showMessage("Please enter email and password.");
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password })
        });

        const data = await response.json();

        if (!response.ok) {
            showMessage(data.error || "Login failed.");
            return;
        }

        localStorage.setItem("access_token", data.access_token);
        localStorage.setItem("user", JSON.stringify(data.user));

        showMessage(`Login successful! Welcome ${data.user.name}`);

        await loadEvents();

        const pendingHold = localStorage.getItem("current_hold_id");

        if (pendingHold) {
            showConfirmButton(pendingHold);
        }

    } catch (error) {
        showMessage("Cannot connect to backend.");
        console.error(error);
    }
}

// LOAD EVENTS
async function loadEvents() {
    const token = localStorage.getItem("access_token");
    const eventsList = document.getElementById("eventsList");

    if (!token) {
        eventsList.textContent = "Please login to view events.";
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/events/`, {
            headers: { "Authorization": `Bearer ${token}` }
        });

        const events = await response.json();

        if (!response.ok) {
            eventsList.textContent = events.error || "Unable to load events.";
            return;
        }

        eventsList.innerHTML = "";

        if (!Array.isArray(events) || events.length === 0) {
            eventsList.textContent = "No events available.";
            return;
        }

        events.forEach(event => {
            const card = document.createElement("div");
            card.className = "event-card";

            card.innerHTML = `
                <h3>${event.title}</h3>
                <p>${event.description || ""}</p>
                <p>Location: ${event.location}</p>
                <p>Date: ${event.event_date}</p>
                <p>Available seats: ${event.available_seats}</p>
                <input type="number" min="1" value="1"
                    id="quantity-${event.id}">
                <button type="button" class="hold-button">
                    Hold Seats
                </button>
            `;

            card.querySelector(".hold-button").addEventListener("click", () => {
                const quantity = document.getElementById(
                    `quantity-${event.id}`
                ).value;

                holdSeats(event.id, quantity);
            });

            eventsList.appendChild(card);
        });

    } catch (error) {
        eventsList.textContent = "Unable to connect to backend.";
        console.error(error);
    }
}

// HOLD SEATS
async function holdSeats(eventId, quantity) {
    const token = localStorage.getItem("access_token");
    const seatCount = Number(quantity);

    if (!Number.isInteger(seatCount) || seatCount < 1) {
        showMessage("Please enter a valid number of seats.");
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/bookings/hold`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({
                event_id: eventId,
                quantity: seatCount
            })
        });

        const data = await response.json();

        if (!response.ok) {
            showMessage(data.error || "Unable to hold seats.");
            return;
        }

        localStorage.setItem("current_hold_id", data.hold_id);

        showMessage("Seats held successfully! Hold ID: " + data.hold_id);

        showConfirmButton(data.hold_id);

        await loadEvents();

    } catch (error) {
        showMessage("Backend connection failed.");
        console.error(error);
    }
}

// SHOW CONFIRM BUTTON
function showConfirmButton(holdId) {
    let button = document.getElementById("confirmButton");

    if (!button) {
        button = document.createElement("button");
        button.id = "confirmButton";
        button.textContent = "Confirm Booking";

        document.querySelector(".events-section").appendChild(button);
    }

    button.onclick = () => confirmBooking(holdId);
}

// CONFIRM BOOKING
async function confirmBooking(holdId) {
    const token = localStorage.getItem("access_token");
    const storageKey = "booking_idempotency_" + holdId;

    let idempotencyKey = localStorage.getItem(storageKey);

    if (!idempotencyKey) {
        idempotencyKey = crypto.randomUUID();
        localStorage.setItem(storageKey, idempotencyKey);
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/bookings/confirm`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({
                hold_id: holdId,
                idempotency_key: idempotencyKey
            })
        });

        const data = await response.json();

        if (!response.ok) {
            showMessage(data.error || "Booking confirmation failed.");
            return;
        }

        showMessage("Booking confirmed! Booking ID: " + data.booking_id);

        document.getElementById("confirmButton")?.remove();
        localStorage.removeItem("current_hold_id");

        await loadEvents();

    } catch (error) {
        showMessage("Backend connection failed.");
        console.error(error);
    }
}

// LOAD MY BOOKINGS
async function loadMyBookings() {
    const token = localStorage.getItem("access_token");
    const bookingsList = document.getElementById("myBookingsList");

    if (!token) {
        bookingsList.textContent = "Please login first.";
        return;
    }

    bookingsList.textContent = "Loading your bookings...";

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/bookings/my-bookings`,
            {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        const data = await response.json();

        if (!response.ok) {
            bookingsList.textContent =
                data.error || "Unable to load bookings.";
            return;
        }

        // Backend returns the list inside data.bookings
        const bookings = data.bookings;

        bookingsList.innerHTML = "";

        if (!Array.isArray(bookings) || bookings.length === 0) {
            bookingsList.textContent = "You have no bookings yet.";
            return;
        }

        bookings.forEach(booking => {
            const card = document.createElement("div");
            card.className = "booking-card";

            const title = document.createElement("h3");
            title.textContent = booking.event_name;

            const details = document.createElement("p");
            details.textContent =
                `Booking ID: ${booking.booking_id}`;

            const date = document.createElement("p");
            date.textContent = `Event Date: ${booking.event_date}`;

            const location = document.createElement("p");
            location.textContent = `Location: ${booking.location}`;

            const seats = document.createElement("p");
            seats.textContent = `Seats: ${booking.quantity}`;

            const status = document.createElement("p");
            status.textContent = `Status: ${booking.booking_status}`;

            card.append(title, details, date, location, seats, status);

            if (booking.booking_status === "confirmed") {
                const cancelButton = document.createElement("button");
                cancelButton.textContent = "Cancel Booking";
                cancelButton.type = "button";

                cancelButton.addEventListener("click", () => {
                    cancelBooking(booking.booking_id);
                });

                card.appendChild(cancelButton);
            }

            bookingsList.appendChild(card);
        });

    } catch (error) {
        bookingsList.textContent = "Backend connection failed.";
        console.error(error);
    }
}

// CANCEL BOOKING
async function cancelBooking(bookingId) {
    const token = localStorage.getItem("access_token");

    if (!confirm("Are you sure you want to cancel this booking?")) {
        return;
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/bookings/cancel/${bookingId}`,
            {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        const data = await response.json();

        if (!response.ok) {
            showMessage(data.error || "Unable to cancel booking.");
            return;
        }

        showMessage(data.message || "Booking cancelled successfully.");

        await loadMyBookings();
        await loadEvents();

    } catch (error) {
        showMessage("Backend connection failed.");
        console.error(error);
    }
}

// CONNECT HTML BUTTONS
window.register = register;
window.login = login;
window.loadMyBookings = loadMyBookings;
window.cancelBooking = cancelBooking;

console.log("Snovasys frontend JavaScript loaded successfully.");
