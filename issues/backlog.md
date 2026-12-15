# Backlog

One-liners too small for their own issue. Promote one to a file when work starts.

- One-life events: a player who dies and is banned in one frame shows as one change (up to disconnected) for two tickets. Not supported; left out of samples.
- Tickets overridden on the server (header says 650, play starts at 800 or 850): the first `Tickets` message jumps up. Not supported.
- Moments still unexplained in the ticket case notes kept outside this repo: tickets without a status change, changes without a ticket.
- `scripts/spikes/status_change_tickets.py` takes each team's baseline from its first `Tickets` message, so it never counts each team's first ticket. Use the `ServerDetails` tickets.
- `tickets.py` comment "health 0: no soldier" is wrong: 0 is also an up soldier below 1 HP or a down soldier.
- Reading and walking a demo runs at about 0.6 s per MB. Profile once it matters.
- A down written with health 0 reads as dead in `Status`; one ticket in its frame instead of two would tell it apart.
- `docs/tickets.md` Ticket bleed says an enemy starting to cap a team's last flag starts its bleed. On Saaremaa Winter the bleed flag gives its owner no `areaValue`, so the cap start changes nothing; recapping an enemy-held bleed flag is what stops a bleed.
