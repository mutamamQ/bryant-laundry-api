# Bryant laundry API

Logs machine status from Bryant University's public laundry trackers (laundryconnectlive.com / Alliance Wash Alert) for a study on the best times to do laundry.

- API_NOTES.md: endpoints, room ids, websocket protocol, what needs auth
- laundry_api.py: `peak` = 7x24 busyness grid for all rooms, `log 300` = poll every machine every 5 min
- ws_logger.py: live websocket logger, every status change (cycle start/end) to data/ws_changes.csv
- recon/history_probe.md: which endpoints expose history (only the peak-times aggregate is public)

Python stdlib + websockets. Output goes to data/ (not committed).
