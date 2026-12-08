Bryant laundry API notes (no login, no key needed unless noted)

Both sites read the same Alliance Laundry (Speed Queen) machine data.

1) laundryconnectlive.com  (best one)
  GET /api/school-rooms/bulldogs                         -> 19 rooms, ids like loc_edca2b
  GET /api/alliance/locations?namePrefix=Bryant%20University
  GET /api/alliance/locations/{loc}                      -> room info, timezone
  GET /api/alliance/locations/{loc}/machines             -> every machine: type, statusId
        (AVAILABLE/IN_USE/COMPLETE/ERROR/NETWORK_ERROR), remainingSeconds, isDoorOpen,
        selectedCycle, receivedAt (last status change)
  GET /api/alliance/locations/{loc}/stream               -> SSE; only sends "ping", the page refetches /machines on events
  GET /api/alliance/rooms/{loc}/peak-times               -> HISTORY SUMMARY: grid[7][24], Sun..Sat x hour 0-23,
        value = average fraction of machines busy, plus totalSamples. Query params ignored (fixed window).
  The /bryant page does POST /api/school-access/unlock {"schoolId":"bulldogs","code":"Bulldogs"}, but the
  endpoints above answered without that cookie.

2) laundrytrackerconnect.com/Bryant_2025/*.html -> iframe wa.sqinsights.com/4052?room=<id> (Alliance "Wash Alert")
  GET https://vxpjcrk7iorjzymtfpuy5csrzm0rwugg.lambda-url.us-east-1.on.aws/rooms/{roomId}   -> room + live machines
  GET https://api.sqinsights.com/washAlert/machines/{roomId}  header alliancels-organization-id: 4052
  WebSocket wss://websocket.alliancelaundrydigital.com/?app=wa&ver=3.0.1
        send {"eventType":"SUBSCRIBE","roomId":"16324","topics":["room:16324"],"app":"wa","ver":"3.0.1"}
        -> MACHINE_STATUS pushes on every change; PING every few min
  Room ids: community 16324, barrington 19153, bristol 19154, charleston 19155, coventry 19156,
  cumberland 19157, exeter 19158, hopkinton 19159, jamestown 19160, kilcup 19161, lincoln 19162,
  newport 19163, providence 19164, puishy1-5 19166-19170, richmond 19172, scituate 19173,
  tiverton 19174, warren N 19175, warren S 19176, westerly 19178

Past data
  - Raw per-cycle history: not public. /api/admin/*, /api/client/{id}/peak-times/{days},
    /api/issues/machine-history/* and the sqinsights rooms endpoint need staff/admin auth (401/400).
  - Public history = peak-times aggregate only (hour x weekday busy fraction).
  - For your own time series: poll /machines every few minutes (laundry_api.py log).
  - Where the real history lives: /api/client/bulldogs/{peak-times/{days}|overview|uptime|quarterly}?days=N
    ("bulldogs" is a valid school id there -> 401 "Authentication required"; other ids -> 404 Unknown school).
    This is the property-manager client portal (laundryconnectlive.com/client). Needs a Bryant
    facilities/ResLife account; the school unlock cookie does not grant it.
  - The Lambda /rooms/{id} ignores any path suffix (/history etc.) and always returns the current state.
  - api.sqinsights.com /machines/{id}/cycles exists but needs an Alliance authToken.
  - Each machine's receivedAt = time of its last status change, so even a 5-min poll gives exact
    cycle start times; the WebSocket gives every change live.

laundry_api.py
  python laundry_api.py peak        -> data/peak_times_YYYYMMDD.csv (all rooms, 7x24)
  python laundry_api.py once        -> one snapshot appended to data/machine_log.csv
  python laundry_api.py log 300     -> snapshot every 300 s, forever

ws_logger.py  (live, real-time; uses system python-websockets)
  python ws_logger.py            -> run forever; one websocket subscribed to all 24 Wash Alert rooms
  python ws_logger.py 180 60     -> run 180 s, force a reconnect every 60 s (testing)
  data/ws_events.csv   every MACHINE_STATUS push (server replays a full snapshot of each room on subscribe)
  data/ws_changes.csv  only rows where status/door/cycle changed, with prev_status -> cycle start/end times
  received_at = machine's own timestamp of the change (exact); ts_utc = server push time.
  Rooms 19166-19170 (puishy1-5) currently have 0 machines on Wash Alert, so they never emit.
