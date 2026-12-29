#!/usr/bin/env bash
set -euo pipefail
# Instant lossless merge of all 10 chapter MP4s -> single 58m 39s HD movie!
DIR="$(cd "$(dirname "$0")" && pwd)"
LIST="$(mktemp)"
for i in 01 02 03 04 05 06 07 08 09 10; do
  echo "file '$DIR/chapters/ch${i}.mp4'" >> "$LIST"
done
ffmpeg -y -f concat -safe 0 -i "$LIST" -c copy -movflags +faststart "$DIR/ink_to_intelligence_full_en.mp4"
rm -f "$LIST"
echo "Done! Saved: $DIR/ink_to_intelligence_full_en.mp4"
