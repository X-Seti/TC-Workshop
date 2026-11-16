# TC Workshop

X-Seti - November 2026 - standalone twin panel file manager (Total Commander / Directory Opus style), from IMG Factory 1.6.

## Run

```
pip install -r requirements.txt
python3 launch.py [folder]
```

Requires Python 3.10+ and PyQt6. rsync is needed for Mirror and Clone. 7z is needed to open archives. udisksctl (or pkexec) mounts ISO / IMG images.

## Features

- Two panels, each with its own folder; detailed, icon and compact views; layout cycle (side by side, top / bottom, swapped)
- Copy column between the panels: copy `-->` / `<--`, Mirror, Clone, Open, Eject
- Mirror: update missing or older files in the next panel; extra files go to Trash or are deleted
- Clone: the next panel becomes an exact copy of the first panel's folder
- rsync does the work with a progress dialog; permission errors offer a retry as root (pkexec)
- Open: extract zip, 7z, rar, tar files to a cache folder, or mount ISO / IMG read-only; Eject undoes it
- Copy, cut, paste, rename, delete to Trash, undo, drag and drop, audio preview, file properties
- Path fields show a short path; click one to see the full path
- App Settings window: themes, fonts, panel styles (Settings button)

## Settings

Stored in `~/.config/imgfactory/` (`tc_workshop.json`, ribbon layout, `app_settings.json`).

## Layout

- `apps/components/TC_Workshop/` - the window
- `apps/components/File_Editor/directory_tree_browser.py` - the twin panel browser
- `apps/methods/` - shared IMG Factory methods (kept identical to IMG Factory): `dir_sync.py`, `archive_open.py`, `twin_copy_column.py`, `short_path.py`, `view_modes.py`
- `apps/themes/`, `apps/utils/` - global themes and App Settings system
