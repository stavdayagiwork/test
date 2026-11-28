# Calibration Temperature Tracker - project context

Owner: system engineer at Camtek. Prefers direct, critical, structured answers; questions in English via the question UI; no em dashes (use "-"). Chat replies may be in Hebrew.

## Goal
Desktop app for the machines: for each calibration, find when it last ran and the CTS camera temperature at that moment. Store that value permanently (it must not depend on the source files, which can be deleted). Show the live camera temperature and whether current conditions match the calibration.

## Real data sources (given by the owner)
- Calibration file, one per lens:
  `C:\Falcon\Data\Machine\<machine e.g. Hawk_109143>\Cameras\CTS_GEN_9\Calibration\<lens e.g. x4.9>\MicronToRow\Local_Um2RowPair.csv`
  `<machine>` is this computer's name (COMPUTERNAME), matched case-insensitively. Config `machine: auto` (or `*`); any other value overrides it.
  The calibration time is the file's mtime. Lenses are discovered by glob.
- Camera temperature: ACQ PC, daily log `\\10.0.10.1\c$\Bis\errorlog\CtsGrabServer_YYYY_MM_DD.net` (the date changes daily).
  Line format: `2026-11-17 13:07:27,315 [02272:   25] INFO  CtsGrabberCLI::Radient(Slave )::Info(0) - DeviceTemperature: 57`
  Channels: Master and Slave. Integer degrees C.
- Calibration families (relative to the `<lens>` folder). They are built in via `BUILTIN_FAMILIES` in `app/sources/falcon.py` and merged with the config:
  - MicronToRow: `MicronToRow\Local_Um2RowPair.csv`
  - Line Deformation: `CameraMatching\CameraMatching_Master.csv`
  - Intensity Matching: `GainOffset_Master.bin` (directly in the lens folder)
  More families will be added over time: add each one to `BUILTIN_FAMILIES`.

## Current state (branch ccr-f7cb4079-gfdb79)
- `calib_temp_app/`: Python 3.8+, standard library only.
  - `app/sources/falcon.py`: real adapters (discovery, log parser, history, live).
  - `app/sources/mock.py`: simulated sources (`config.mock.json`).
  - `app/scanner.py`: background scan; nearest log line within +/- `match_window_s`; pending/retry; one record per channel.
  - `app/store.py`: append-only JSONL with fsync, idempotent key (calibration|event_time|channel), skips a truncated last line.
  - `app/state.py`: view model.
  - `app/gui.py`: native tkinter window (no port, no browser). Design concept 3 "Return to Calibration", dark Camtek palette.
    - Side list of calibration families; hovering one shows its lenses as rows.
    - "Same conditions as calibration" when every channel is within tolerance.
    - Widgets are updated in place (no flicker; the selftest enforces this).
  - `run.py`: entry point. `--config`, `--selftest OUTDIR`. Windows named mutex keeps it to a single instance.
- Tests: `python -m unittest discover -s calib_temp_app/tests` (25 tests).
- EXE: `build.bat` locally, or the GitHub Actions workflow `.github/workflows/build-calib-exe.yml`. The workflow builds, self-tests and commits `CalibTemp/CalibTemp.exe` and `ci-screens/` to the branch.

## Machine channels (top-level grouping)
CCS, 2D, Color Verification, CTS, IR, TDI. Each camera folder under `Cameras\` maps to a channel by its name (`channel_of` in falcon.py; `CTS_GEN_9` maps to CTS). The UI hierarchy is channel, then family, then lens.
The temperature source is known only for CTS (Master/Slave, ACQ log): config `temperature_channels`. The other channels show "No temperature source for this channel yet" until the owner says where their temperature comes from.

## UI features
- Hide lens: a per-row Hide button, persisted in `data\ui_prefs.json`. The hide is tied to the lens's last calibration time, so the lens reappears automatically after a recalibration. The family header has a "Show hidden (N)" toggle.

## Confirmed on the real machine
- The live temperature parse works (the owner's screenshot shows Live: Slave 60 C, Master 69 C).

## Open questions (not yet answered by the owner)
1. Is `Local_Um2RowPair.csv` written only when a calibration runs? Anything else that touches the file breaks the mtime assumption.
2. How often does `DeviceTemperature` appear in the log? `match_window_s` is 300 s by default.
3. Master vs Slave: are both relevant, or only one?
4. Does the account running the app have rights to `\\10.0.10.1\c$`? (Not SYSTEM via Task Scheduler.)
5. Clock sync (NTP) between the machine PC and the ACQ. Skew silently matches the wrong log line.

## Not yet verified
Nothing has run against a real machine yet. First real run: check `data\app.log` and the window.
