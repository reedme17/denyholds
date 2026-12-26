# runs inside the rulesync image; /out holds one directory per rule. Prints one JSON line per rule and target.
[ -d /out ] || exit 1
one() { d=$1; t=$2; w=/tmp/$d-$t; mkdir -p $w; cp -r /out/$d/.claude $w/; cd $w || exit 1; export HOME=$w
  rulesync import --targets claudecode --features permissions > import.log 2>&1; rm -rf .claude
  case $t in goose|hermesagent) g=--global;; *) g=;; esac
  rulesync generate $g --targets $t --features permissions > generate.log 2>&1
  D=$d T=$t node -e '
    const fs=require("fs"),p=require("path"),o={};(function w(d){for(const f of fs.readdirSync(d)){const q=p.join(d,f);if([".rulesync","import.log","generate.log"].includes(f))continue;fs.statSync(q).isDirectory()?w(q):o[q]=fs.readFileSync(q,"utf8")}})(".");
    console.log(JSON.stringify({id:process.env.D,target:process.env.T,import_log:fs.readFileSync("import.log","utf8"),log:fs.readFileSync("generate.log","utf8"),files:o}))' > /tmp/r-$d-$t.json; }
for d in $IDS; do for t in goose cline opencodev1 codexcli qwencode hermesagent; do one $d $t & while [ "$(jobs -r | wc -l)" -ge 3 ]; do sleep 0.05; done; done; done; wait; cat /tmp/r-*.json
