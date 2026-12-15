# Checkout retries exhausted

Title: Checkout retries exhausted

On 2026-03-12 at 14:10 UTC the checkout service stopped completing orders.
Cause: the payments gateway returned HTTP 429, and the retry loop treated that status as a final success, so it stopped after one attempt.
Impact: customers saw a spinner and no order confirmation for 18 minutes.
Related ticket: SUP-1842.
