#!/bin/bash
# one.sh <scenario> <controller> <outdir> [max_steps]
cd /home/claude/ext/project1-boptest && . /home/claude/anukul/.venv/bin/activate
export LD_LIBRARY_PATH=/home/claude/anukul/libs/ex/usr/lib/x86_64-linux-gnu
sc=$1; c=$2; out=$3; mkdir -p $out; tag=$(echo $c | tr ':,' '__')$TAGSUFFIX
MAX_STEPS=$4 timeout ${TMO:-3000} python /home/claude/anukul/boptest_local/runner.py $sc "$c" $out/${sc}__$tag.json > $out/${sc}__$tag.txt 2>/dev/null
