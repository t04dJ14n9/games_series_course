#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
RESULTS_DIR="$PROJECT_DIR/results"
LATEX_DIR="$PROJECT_DIR/.latex-build"

for dependency in python3 ffmpeg tectonic; do
  if ! command -v "$dependency" >/dev/null 2>&1; then
    printf 'error: required command not found: %s\n' "$dependency" >&2
    exit 1
  fi
done

export LC_ALL=C
export TZ=UTC
export SOURCE_DATE_EPOCH=1719792000

rm -rf "$LATEX_DIR"
rm -f "$PROJECT_DIR/report.pdf"
mkdir -p "$LATEX_DIR"

python3 "$PROJECT_DIR/simulate.py" --output "$RESULTS_DIR"

ffmpeg \
  -hide_banner -loglevel error -nostdin -y \
  -framerate 24 -start_number 0 \
  -i "$RESULTS_DIR/frames/frame-%03d.png" \
  -frames:v 72 -an \
  -c:v mpeg4 -q:v 2 -bf 0 -pix_fmt yuv420p \
  -threads 1 -fflags +bitexact -flags:v +bitexact \
  -map_metadata -1 -metadata creation_time=2024-07-01T00:00:00Z \
  "$RESULTS_DIR/physics-animation.mp4"

(
  cd "$PROJECT_DIR"
  tectonic --chatter minimal --keep-logs --outdir "$LATEX_DIR" report.tex
)
cp "$LATEX_DIR/report.pdf" "$PROJECT_DIR/report.pdf"
rm -rf "$LATEX_DIR"

video_bytes="$(wc -c < "$RESULTS_DIR/physics-animation.mp4" | tr -d ' ')"
report_bytes="$(wc -c < "$PROJECT_DIR/report.pdf" | tr -d ' ')"
if (( video_bytes <= 20000 )); then
  printf 'error: encoded video is unexpectedly small (%s bytes)\n' "$video_bytes" >&2
  exit 1
fi
if (( report_bytes <= 20000 )); then
  printf 'error: compiled report is unexpectedly small (%s bytes)\n' "$report_bytes" >&2
  exit 1
fi

printf 'built 72 frames, video (%s bytes), and report (%s bytes)\n' \
  "$video_bytes" "$report_bytes"
