### TODO
- License (MIT/WTF?)
- Reconsider imports structure
- Investigate phantom ids
- Confirm that rhib doesnt cost tickets

### Ideas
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