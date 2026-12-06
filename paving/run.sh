#!/bin/bash
# Resumable: skips cities whose part file exists. Log lines: city + result only.
cd /home/user/google-maps-scraper-kit
python3 scripts/engine.py status >/dev/null 2>&1 || python3 scripts/engine.py start >/dev/null 2>&1
while read -r name st lat lon; do
  [ -z "$name" ] && continue
  [ -e "paving/parts/${name}_${st}.csv" ] && continue
  r=$(python3 scripts/scrape.py "parking lot striping" "$lat" "$lon" --keyword "asphalt sealcoating" \
      --keyword "parking lot maintenance" --keyword "line striping contractor" --keyword "commercial asphalt paving" \
      --depth 5 --country us --max-time 1800 --has-phone --min-reviews 5 --no-socials \
      --fields "title,phone,emails,website,category,categories,address,review_count,place_id" \
      --out "paving/parts/${name}_${st}.tmp.csv" 2>&1 | tr '\r' '\n' | grep -E "✓ Done|emails found|✗|unusual|Incomplete" | tr '\n' ' ')
  [ -e "paving/parts/${name}_${st}.tmp.csv" ] && echo "$r" | grep -q "emails found" && mv "paving/parts/${name}_${st}.tmp.csv" "paving/parts/${name}_${st}.csv"
  echo "$(date +%H:%M) ${name}_${st}: $r"
  if echo "$r" | grep -q "unusual"; then echo "BLOCKED - pausing 20 min"; sleep 1200; fi
done < paving/cities.txt
echo "ALL DONE"
