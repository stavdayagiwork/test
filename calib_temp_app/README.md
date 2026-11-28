# Calibration Temperature Tracker

For each configured calibration this app finds when it last ran, takes the temperature the dedicated temperature PC recorded at that moment, and stores the value permanently. It also shows how far the current camera temperature (from the ACQ at 10.0.10.1) is from that stored value.

UI: "Return to Calibration" (design concept 3). It uses Python 3.8+ and only the standard library, so there is nothing to install.

![main](docs/screenshot.png)

## Run

```
copy config.example.json config.json     (Windows)
python run.py                             opens http://127.0.0.1:8765/
python -m unittest discover -s tests      tests
```

## How it works

```
EventSource ──► Scanner (every scan_interval_s) ──► RecordStore (data/calibration_temps.jsonl)
TemperatureHistorySource ─┘                               │
LiveCameraSource (ACQ) ──► LivePoller (every live_interval_s) ──► /api/state ──► UI
```

- **Matching**: the scanner uses the temperature sample nearest to the event time, within ±`match_window_s` seconds. The signed offset is stored with every record.
- **Pending**: the temperature PC may log with a delay. If it has no sample yet, the item stays pending and is retried on every scan. After `give_up_after_h` hours it is reported as unresolvable.
- **Store**: append-only JSON Lines.
  - Each write is fsync'ed.
  - The key is calibration + event time + channel, so re-scans never create duplicates.
  - If a crash leaves a truncated last line, that line is skipped and reported. It never blocks startup.
  - Records are never re-derived, so deleting the source logs does not affect them.
- **Snapshot**: every record also stores all temperature channels at the event time, not only the mapped one.
- **Δ** = live camera temperature (ACQ) minus stored temperature (temperature PC channel). The mapping is per calibration in config (`camera`, `temp_channel`).

## Connecting the real machine

All three sources are simulated (`"type": "mock"`). To connect the real machine, implement the matching class in `app/sources/real.py` and set `type` to anything other than `mock`:

| Source | Class | Needed |
|---|---|---|
| Calibration runs | `LogFolderEventSource` | log location, file pattern, line format, timestamp format and timezone |
| Temperature PC | `TemperaturePcHistory` | address, access method (share/HTTP/DB/CSV), sample period, channel names |
| ACQ 10.0.10.1 | `AcqLiveCameras` | API/protocol for current camera temperatures |

A source that fails raises `SourceError`. The UI shows it as a banner and keeps running.

## Known limitations / open decisions

- **Clock sync**: event time comes from the machine and samples come from the temperature PC. If their clocks differ, the matched value is wrong and nothing reports it. Both clocks must be synced with NTP. `sample_offset_s` only measures the gap between the timestamps; it cannot detect clock skew.
- **Only the last run**: the scanner asks for each calibration's last run. If a calibration runs twice between scans, the earlier run is never stored. Keep `scan_interval_s` well below the shortest time between two runs, or extend `EventSource` to return all runs since a given time.
- **Two different sensors**: Δ compares a camera sensor (ACQ) with a temperature PC channel. If the two sensors have a constant offset between them, Δ includes it. Confirm the offset or calibrate it out.
- **Scanner runs only with the app**: the scanner runs only while `run.py` is running. Run it at logon or as a scheduled task, or logs deleted while it is down will cause missed runs.

## Windows EXE

Every push that touches `calib_temp_app/` triggers the GitHub Actions workflow `Build CalibTemp.exe` on `windows-latest`. The workflow runs the tests, builds the EXE with PyInstaller (one file), checks that the EXE serves the API and the UI, and uploads the artifact `CalibTemp-windows`.

To download it: GitHub → Actions → Build CalibTemp.exe → latest run → Artifacts.

- Put `CalibTemp.exe` in its own folder, for example `C:\CalibTemp\`. On first run it creates `config.json` and `data\` next to itself.
- Double-click the EXE. A console window shows the log, and the browser opens http://127.0.0.1:8765/.
- To start it automatically, use Task Scheduler → At log on → `C:\CalibTemp\CalibTemp.exe --no-browser`.
