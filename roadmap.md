# Desktop app completion

- [x] Export generated speech as compressed MP3, with WAV fallback only if MP3 encoding is unavailable; update the save dialog.
- [x] Correct lab-flag parsing so unit suffixes such as `mmol/L` cannot override critical or range-based status.
- [x] Add a minimal Windows GitHub Actions workflow for syntax validation and a 30-second packaged-app smoke run.
- [x] Configure the Windows workflow to build the PyInstaller `--onedir` folder, run its 30-second smoke check, and upload the folder as a ZIP artifact.
- [ ] Check the first Windows Actions run and its downloadable ZIP artifact after GitHub runs the workflow.
- [x] Assemble, inspect, and deliver a clean source ZIP in Files.