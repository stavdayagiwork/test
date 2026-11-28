# Calibration Temperature Tracker

For each lens calibration this app finds when it last ran and takes the CTS camera temperature (Master and Slave) that the ACQ logged at that moment. It stores that value permanently and shows how far the current camera temperature is from it.

Native Windows desktop window (tkinter), titled "Return to Calibration" (design concept 3).

- The left side lists calibration families (e.g. MicronToRow), each with a summary like "3/5 at calibration conditions".
- Hovering a family shows all of its lenses on the right as compact rows: the delta from the calibration temperature, a tolerance bar per channel, and **"Same conditions as calibration"** when every channel is within tolerance.
- New calibration types added to `sources.calibrations.files` appear as new families automatically. It opens no network port and needs no browser. It uses Python 3.8+ and only the standard library, so there is nothing to install.

![main](../ci-screens/ui-main.png)

## Run

```
python run.py                             opens the window; creates config.json on first run
python run.py --config config.mock.json   simulated data
python -m unittest discover -s tests      tests
```

## Data sources (real machine)

**Calibration time**: the last-write time (mtime) of each calibration file. Lens folders are discovered automatically on every scan:

```
C:\Falcon\Data\Machine\<machine>\Cameras\CTS_GEN_9\Calibration\<lens>\MicronToRow\Local_Um2RowPair.csv
```

`machine` is `*` (auto); the folder name, e.g. `Hawk_109143`, is shown in the header. To track more calibration types, add entries to `sources.calibrations.files`.

**Camera temperature** (history and live) comes from the ACQ daily log:

```
\\10.0.10.1\c$\Bis\errorlog\CtsGrabServer_YYYY_MM_DD.net
2026-11-17 13:07:27,315 [02272:   25] INFO  CtsGrabberCLI::Radient(Slave )::Info(0) - DeviceTemperature: 57
```

- Channels are `Master` and `Slave`. A record is stored for each channel, together with a snapshot of all channels at the run time.
- At calibration time, the app uses the log line nearest to the run time, within ±`match_window_s` seconds (default 300). If the window crosses midnight, both days' files are read.
- Live: the last `DeviceTemperature` line in the tail of today's file. Yesterday's file is used if today's has no reading yet. The age of that line is shown.
- Whole-day parses are cached and re-read only when the file changes.

## How it works

```
CalibFileEventSource ─► Scanner (every scan_interval_s) ─► RecordStore (data/calibration_temps.jsonl)
CtsLogHistory ────────┘                                         │
CtsLogLive ──────────► LivePoller (every live_interval_s) ─► state.build_state ─► tkinter window (refresh 2 s)
```

- **Store**: append-only JSON Lines.
  - Each write is fsync'ed.
  - The key is calibration + run time + channel, so re-scans never create duplicates.
  - If a crash leaves a truncated last line, that line is skipped and reported.
  - Records are never re-derived, so deleting the calibration CSV or the ACQ logs does not affect them.
- **Pending**: if the log has no line near the run yet, the item stays pending and is retried on every scan. After `give_up_after_h` hours it is reported as unresolvable.
- **Δ** = live temperature minus the stored temperature at the run, per channel. The card headline shows the channel with the largest |Δ|.

`config.mock.json` runs everything on simulated data: `CalibTemp.exe --config config.mock.json`.

## Known limitations / open decisions

- **mtime as calibration time**: the app assumes the CSV is written only when the calibration runs. Anything else that rewrites or touches the file (a manual edit, a restore from backup, some copy tools) will look like a new calibration. If the CSV or another file records the real calibration time, that source is better.
- **Clock skew**: the run time comes from this PC's clock and the log timestamps come from the ACQ clock. If the clocks differ, the wrong line is matched and nothing reports it. Sync both with NTP. The UI shows a warning if the latest ACQ line is in the future relative to this PC, but it cannot detect a lag.
- **Integer resolution**: the log reports whole degrees. Tolerance defaults to ±1 °C, so a Δ of ±1 counts as in band.
- **Window vs log rate**: `match_window_s` must be larger than the interval between `DeviceTemperature` lines, or runs stay pending.
- **Only the last run**: a lens recalibrated twice between scans (60 s) keeps only the later run.
- **Access to `\\10.0.10.1\c$`**: the account running the app needs rights to the ACQ admin share. If the app is started by Task Scheduler as SYSTEM, it has no network credentials; run it as the operator user instead.
- **Scanner runs only with the app**: the scanner runs only while the app runs. Start it at logon.

## Windows EXE

Every push that touches `calib_temp_app/` triggers the GitHub Actions workflow `Build CalibTemp.exe` on `windows-latest`. The workflow:

1. Runs the tests.
2. Builds a single-file windowed EXE.
3. Renders the real window on simulated data and saves screenshots to `ci-screens/`.
4. Checks that the EXE starts with the default config even when no machine is present.
5. Commits the result to `CalibTemp/` on the branch.

- Put the `CalibTemp` folder in `C:\CalibTemp\`. On first run it creates `config.json` and `data\` (store and `app.log`) next to the EXE.
- Double-click `CalibTemp.exe` to open the window. A second launch shows "already running" instead of starting a second scanner (Windows named mutex).
- To start it automatically: Task Scheduler → At log on → `C:\CalibTemp\CalibTemp.exe`. Run it as the operator user, not SYSTEM, so it can reach `\\10.0.10.1\c$`.
