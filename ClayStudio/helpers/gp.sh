#!/bin/bash
# gp.sh size poses... two at a time
S=$1; shift; a=(); b=(); i=0; for x in "$@"; do if ((i++%2)); then b+=($x); else a+=($x); fi; done
cd /home/user/work/pack/ClayStudio/src; P=/home/user/work/v45/bin/python
CLAY_QUICK=1 CLAY_THREADS=2 $P gino.py -- $S ${a[@]} > /tmp/ga.log 2>&1 & [ ${#b[@]} -gt 0 ] && CLAY_QUICK=1 CLAY_THREADS=2 $P gino.py -- $S ${b[@]} > /tmp/gb.log 2>&1 & wait
grep -hE 'Error|line |FAILED' /tmp/ga.log /tmp/gb.log
