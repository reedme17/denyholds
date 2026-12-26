# runs inside the rulesync image; /out holds the seeds
cd /out || exit 1
for d in */*; do (
  cd "/out/$d"; t=$(cat target); export HOME="/out/$d/home"
  cd work; rulesync import --targets claudecode --features permissions
  cp -r .rulesync "$HOME/"
  rulesync generate --targets "$t" --features permissions
  cd "$HOME" && rulesync generate --global --targets "$t" --features permissions
) > "/out/$d/rulesync.log" 2>&1 & 
  while [ "$(jobs -r | wc -l)" -ge 3 ]; do sleep 0.05; done
done; wait
