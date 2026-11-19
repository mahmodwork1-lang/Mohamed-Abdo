#!/usr/bin/env bash
# بناء الفيديو النهائي (60 ثانية بالضبط، 1080×1920)
# إن وُضعت ملفات التعليق الصوتي في vo/ (s1..s5 بأي امتداد صوتي) تُدمج تلقائيًا كلٌّ في بداية مشهده.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
[ -f build/sfx.wav ] || python3 sfx.py
[ -f build/seg0.mp4 ] || node render.js 4
ffmpeg -y -loglevel error -f concat -safe 0 -i build/list.txt -c copy build/video.mp4

# بدايات المشاهد ومدة كل مقطع صوتي المتاحة
STARTS=(0.6 8.3 18.3 33.3 45.3); SLOTS=(7.2 9.6 14.6 11.6 14.4)
inputs=(-i build/sfx.wav); filters=""; mix="[0:a]"; n=1
for i in 0 1 2 3 4; do
  f=$(ls vo/s$((i+1)).* 2>/dev/null | head -1 || true)
  [ -n "$f" ] || continue
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  tempo=$(python3 -c "d=$d;s=${SLOTS[$i]};print(max(1.0,round(d/s,4)))")
  ms=$(python3 -c "print(int(${STARTS[$i]}*1000))")
  inputs+=(-i "$f")
  filters+="[$n:a]aresample=48000,aformat=channel_layouts=stereo,atempo=$tempo,adelay=${ms}|${ms},volume=1.0[v$n];"
  mix+="[v$n]"; n=$((n+1))
done
if [ $n -gt 1 ]; then
  # خفض المؤثرات قليلًا تحت صوت الراوي
  filt="${filters}[0:a]volume=0.6[bg];${mix/\[0:a\]/[bg]}amix=inputs=$n:normalize=0,alimiter=limit=0.95[a]"
else
  filt="[0:a]anull[a]"
fi
ffmpeg -y -loglevel error -i build/video.mp4 "${inputs[@]}" -filter_complex "$filt" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t 60 -movflags +faststart \
  "الأربعون_النووية_مسجد_اليسر.mp4"
ffprobe -v error -show_entries format=duration:stream=width,height,codec_name -of compact "الأربعون_النووية_مسجد_اليسر.mp4"
