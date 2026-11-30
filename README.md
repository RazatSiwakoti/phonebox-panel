# PhoneBox panel (moto g55)

My custom PhoneBox desk-panel layout.

- `photos/` – pictures for the **Photos** page slideshow (jpg, png, webp; GIFs show as a still frame).
- `gifs/work/`, `gifs/genshin/` – cozy GIFs for the **Work mode** and **Genshin** pages. The Image widget needs a web
  link (https://…), so these GIFs are shown via their GitHub raw link once this repo is pushed, or use a Giphy/Tenor link.
- `apply_layout.py` – rewrites PhoneBox's config with this layout. Quit PhoneBox (tray icon) first, then run
  `python apply_layout.py`, then start PhoneBox again.
- `config/` – local backups of PhoneBox's config. Ignored by git: it contains PhoneBox's access tokens.
