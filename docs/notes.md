Human notes. No AI writes this doc.

### TODO
- Reconsider imports structure
- Investigate phantom ids
- Confirm that rhib doesnt cost tickets
- Admin kills? Enemy kit kills

### Ideas
- Return flat player and PlayerSnapshot? Indicate that they are same with a protocol maybe if its needed?
- Backwards iteration
- Seek to tick
- Clone state
- Two-pass - seek to the needed spots
- Derived (inferred) events
    - Confirmed kill (dead-dead) - wounded to dead
    - Instant dead
    - Death inside vehicle
    - 2 messages invariant: player down and confirmed dead - each cost exactly 1. confirmed death?
        - Kill and death count +?
- Selectively ignore message types or skip deriving some events
- Fob-SL deconfliction? Distance, orientation, officer kit?
- AI instructions
    - Use UV
    - No quick fixes
- 


### Facts
- Teamkills dont cause death count (DEATHS) to increase. But they cost full tickets
- Suicides of course do cause DEATHS to increase
- Vehicle accidents are not considered teamkills by the game / tracker
- Tracker does not populate teamkills field of PLAYER_UPDATE, and its not in protocol, just realitytracker
- The Ticks message is a time advance command. So messages are attributed to the tick value at the time they're read, before the next Ticks advances it. The Ticks message says "now advance the clock by N".