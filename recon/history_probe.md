# Public-endpoint history probe — Bryant laundry (2026-12-08)

Method: grepped `lcl_main.js`, `chunk_*.js`, `wa_index.js` for `/api/...` and sqinsights routes; tested with plain curl at about 1 req/s (about 50 requests total). No passcode guessing and no attempts to get around auth.

**Bottom line: no public endpoint returns per-cycle or time-series history for Bryant.** The only historical data available without login is the 7x24 `peak-times` aggregate (`totalSamples` 4251 for loc_edca2b). Everything with history in its name (machine-history, turns-per-day, engagement, dashboard, peak-usage, weekly-offline-report, alliance-report, analytics, insights) requires auth. To build history, poll the live endpoints yourself (`/machines` or the SSE `/stream`, or the WashAlert lambda) and log state changes.

## laundryconnectlive.com

| Endpoint | Auth? | Returns | History? |
|---|---|---|---|
| GET /api/alliance/rooms/{loc}/peak-times | none | `grid[7][24]` occupancy fractions + `totalSamples` | **aggregate only** (already known) |
| GET /api/alliance/locations/{loc}/machines | none | live per-machine status: statusId, displayStatus, remainingSeconds, selectedCycle/modifiers, isDoorOpen, receivedAt, LQI, serial/model, createdAt | no (snapshot; can be polled) |
| GET /api/alliance/locations/{loc}/stream | none | SSE (`: connected`), live push updates | no (live; can be logged) |
| GET /api/alliance/locations/{loc} | none | name, tz, address, coords | no |
| GET /api/alliance/locations?namePrefix=Bryant&limit=100 | none | all Bryant loc ids/names | no |
| GET /api/school-rooms/bulldogs | none | room list | no |
| GET /api/promoted-rooms/context/{loc} | none | property slug `bryant-university` + room list | no |
| GET /api/report/gateway/{slug} (`bryant`, `bryant-university`) | **none** | HTML "Machine Status Report": per-room gateway last-observed time (some back to Sep/Nov), x/y recent machine observations, last-reported time, machine counts; cached 5 min | **marginal**: only "last seen" timestamps, no usage history |
| GET /api/watch-machine/location/{loc} | none | `{"machineIds":[]}` | no |
| GET /api/announcements?school=bulldogs | none | `[]` | no |
| GET /api/room-logo/{loc} | none | logo/pill colour | no |
| GET /api/healthz | none | `{"status":"ok","v":"20260722-washalert-fix"}` | no |
| GET /api/school-settings/bulldogs/pwa-only | — | 404 (needs a different id form) | no |
| GET /api/property-landing/{loc}, /api/promoted-rooms/{slug} | — | 404 | no |
| GET /api/issues/machine-history/{loc}/{mac} | 401 | — | auth |
| GET /api/tech-status/machine-history/{loc}/{mac}, /capabilities | 401 (needs `x-tech-status-passcode`) | — | auth |
| GET /api/issues/machine-issues, /api/issues/gateway-report.xlsx | 401 | — | auth |
| GET /api/walkthrough/weekly-offline-report?days=N, /walkthrough/schools | 401 | — | auth |
| GET /api/pmclient/{peak-usage,turns-per-day,engagement,dashboard,room-status} | 401 (PM portal login) | per-property turns/day, engagement, etc. | auth (this is where real history lives) |
| /api/client/admin/alliance-report (SchoolCycleSummary chunk), /api/admin/* | 401 | cycle summaries, analytics | auth |

### School-access unlock cookie
`POST /api/school-access/unlock {"schoolId":"bulldogs","code":"Bulldogs"}` → `{"valid":true,"schoolId":"bulldogs"}` and sets a cookie. With the cookie jar:
- peak-times and school-rooms responses were **byte-identical** to the unauthenticated ones.
- issues/machine-history, tech-status/machine-history, pmclient/turns-per-day and issues/machine-issues **still return 401**.
→ The cookie only gates the UI. It unlocks no data.

## WashAlert / sqinsights (room 16324)

| Endpoint | Auth? | Returns | History? |
|---|---|---|---|
| GET lambda `/rooms/16324` | none | `machines{}` live status (statusId, remainingSeconds, selectedCycle, receivedAt, createdAt…), `meta`, `room` | no (snapshot) |
| GET api.sqinsights.com/washAlert/rooms/16324/organization?raw=true (x-api-key) | key only | full Automatic Laundry org (id 4052) room list (about 157 KB) | no |
| GET /rooms/16324/ads?raw=true (key) | key only | `[]` | no |
| GET /washAlert/machines/16324 (key) | 401 (needs `alliancels-organization-id` header) | — | no |
| GET /rooms/16324, /rooms/16324/machines (key) | 400 "must pass an authToken" | — | auth |
| GET /washAlert/rooms/16324/history | 404 route | — | doesn't exist |
