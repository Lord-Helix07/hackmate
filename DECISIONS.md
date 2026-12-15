# Why HackMate uses swiping

## What we built first
Our first website was a dashboard. One screen showed your profile, your best
matches with scores, a map of who had worked with whom, the reasons for a match,
and a message to send.

## What changed our minds
Our team said it was too much at once. So we switched to one person at a time:
swipe yes or no, then see your choices.

## What's different now
- Each card shows one person: their skills, what they've built, and who connects you.
- Cards come in name order, and scores stay hidden until you've finished choosing.
- At the end, HackMate recommends the highest score among the people you said yes
  to. It shows why, how you're connected, and a message you can edit and copy.
- We gave up the full network map. You now see only the path between you and
  the person you picked.

## What stayed the same
The same Cognee memory is behind both versions. Cognee suggests people, reasons
and connections. Our Python code checks the people and connections against the
cards and works out the score.

## How it was made
We used Claude for both versions. The swipe version was made with Claude in a
separate chat, from our team's sketch. We then went back to the chat where we
built the dashboard, and Claude reviewed the swipe version and fixed two bugs in
how the page handles errors.
