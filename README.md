# cabalab-media

Public media host for Cabalab social posts (Buffer needs public, permanent URLs).
Not connected to the cabalab.co site: pushing here triggers no site build.

- `media/YYYY-MM-DD/*.png|mp4` — daily cards and videos. Public URL:
  `https://raw.githubusercontent.com/SSC023/cabalab-media/main/media/YYYY-MM-DD/FILE`
- `tools/render_placa.py` — renders brand cards (1080x1350 IG, 1080x1920 story) from a JSON spec.
- `tools/brand`, `tools/fonts` — Cabalab logo, mascots (guino, segura only for marketing), Outfit/Inter (OFL).

Housekeeping: folders older than 14 days whose posts are already published can be deleted.
