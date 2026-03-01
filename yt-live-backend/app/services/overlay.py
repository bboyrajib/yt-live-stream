import logging
from pathlib import Path
from app.config import settings

logger = logging.getLogger(__name__)


def write_overlay(title: str, artist: str | None = None):
    """
    Writes the current track info to a text file.
    FFmpeg reads this via the 'drawtext' filter using textfile=.
    Also writes a simple HTML file usable as an OBS browser source.
    """
    overlay_path = Path(settings.OVERLAY_PATH)
    overlay_path.parent.mkdir(parents=True, exist_ok=True)

    display = f"{artist} — {title}" if artist else title

    # Plain text for FFmpeg drawtext filter
    try:
        overlay_path.write_text(display, encoding="utf-8")
    except Exception as e:
        logger.error(f"Failed to write overlay text: {e}")

    # HTML for OBS browser source
    html_path = overlay_path.parent / "overlay.html"
    html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="5">
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
      background: transparent;
      font-family: 'Segoe UI', sans-serif;
      display: flex;
      align-items: flex-end;
      justify-content: flex-start;
      height: 100vh;
      padding: 32px;
    }}
    .card {{
      background: rgba(0,0,0,0.65);
      backdrop-filter: blur(8px);
      border-left: 4px solid #6366f1;
      padding: 12px 20px;
      border-radius: 4px;
      max-width: 600px;
    }}
    .label {{ font-size: 11px; color: #6366f1; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 4px; }}
    .title {{ font-size: 22px; font-weight: 600; color: #fff; }}
    .artist {{ font-size: 15px; color: #94a3b8; margin-top: 2px; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="label">Now Playing</div>
    <div class="title">{title}</div>
    {"<div class='artist'>" + artist + "</div>" if artist else ""}
  </div>
</body>
</html>"""
    try:
        html_path.write_text(html, encoding="utf-8")
    except Exception as e:
        logger.error(f"Failed to write overlay HTML: {e}")


def clear_overlay():
    write_overlay("", None)
