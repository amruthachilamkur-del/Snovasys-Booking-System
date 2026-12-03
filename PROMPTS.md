# AI Prompts – Snovasys Event Booking System

This file documents AI assistance used during the development of the Snovasys Event Booking System. The entries summarize the actual development tasks and discussions.

## 1. Flask Backend Development
**Date:** 2026-12-02

**Prompt summary:** Help build a Flask backend for an event booking system with user registration, login, event creation, event listing, and booking APIs.

**Outcome:** Developed the Flask application structure, authentication routes, event routes, database models, and API endpoints.

## 2. Temporary Seat Holds and Expiry
**Date:** 2026-12-02

**Prompt summary:** Implement temporary seat holds with a two-minute expiry and restore event availability when holds expire.

**Outcome:** Implemented hold creation, expiry handling, and seat restoration.

## 3. Idempotent Booking Confirmation
**Date:** 2026-12-03

**Prompt summary:** Implement booking confirmation using an idempotency key so that retrying the same confirmation does not create duplicate bookings.

**Outcome:** Added idempotency-key handling and verified that repeated confirmation requests return the existing booking.

## 4. Concurrency and Prevention of Overselling
**Date:** 2026-12-03

**Prompt summary:** Improve booking logic to handle simultaneous seat-hold requests safely and prevent event capacity from being exceeded.

**Outcome:** Used database locking and conditional seat updates. Tested competing booking requests to verify that available capacity was not oversold.

## 5. Booking Authorization and Cancellation
**Date:** 2026-12-03

**Prompt summary:** Implement booking ownership checks, cancellation, and restoration of seats after cancellation.

**Outcome:** Added authorization checks and cancellation handling. Tested that another user cannot cancel a booking they do not own.

## 6. Deployment and Frontend Integration
**Date:** 2026-12-03

**Prompt summary:** Deploy the Flask backend and static frontend, configure Supabase, and connect frontend API requests to the deployed backend.

**Outcome:** Deployed the backend on Render, hosted the frontend as a Render Static Site, and tested registration, login, event listing, holding, confirmation, and cancellation.