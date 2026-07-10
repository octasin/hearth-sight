"""PNG → WebP conversion for card images."""

from pathlib import Path
from PIL import Image


def convert_pngs_to_webp(current_dir: Path, logger) -> int:
    """Convert all PNGs in current_dir to lossless WebP.

    Existing .webp files with a corresponding newer .png are re-converted;
    those without a .png are skipped (orphan cleanup is not this step's job).

    Returns the number of WebP files written.
    """
    count = 0
    for png_path in sorted(current_dir.glob("*.png")):
        webp_path = png_path.with_suffix(".webp")
        try:
            im = Image.open(png_path)
            im.save(webp_path, "WEBP", lossless=True)
            count += 1
        except Exception as e:
            logger.warning(f"WebP conversion failed for {png_path.name}: {e}")
    return count


def convert_batch_to_webp(current_dir: Path, outnames: list[str], logger) -> int:
    """Convert a specific batch of PNGs to lossless WebP, then delete the PNG.

    Only converts the PNGs whose stem matches an entry in *outnames*.
    Returns the number of WebP files written.
    """
    count = 0
    for name in outnames:
        png_path = current_dir / f"{name}.png"
        if not png_path.exists():
            continue
        webp_path = current_dir / f"{name}.webp"
        try:
            im = Image.open(png_path)
            im.save(webp_path, "WEBP", lossless=True)
            im.close()
            count += 1
        except Exception as e:
            logger.warning(f"WebP conversion failed for {png_path.name}: {e}")
            continue
        try:
            png_path.unlink()
        except OSError as e:
            logger.warning(f"Failed to delete source PNG {png_path.name}: {e}")
    return count
