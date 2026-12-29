#!/bin/bash
# par.sh size ids... : two processes, 2 threads each
S=$1; shift; a=(); b=(); i=0; for x in "$@"; do if ((i++%2)); then b+=($x); else a+=($x); fi; done
cd /home/user/work/pack/ClayStudio/src; P=/home/user/work/v45/bin/python
CLAY_QUICK=1 CLAY_THREADS=2 $P try_pizza.py -- $S ${a[@]} > /tmp/a.log 2>&1 & [ ${#b[@]} -gt 0 ] && CLAY_QUICK=1 CLAY_THREADS=2 $P try_pizza.py -- $S ${b[@]} > /tmp/b.log 2>&1 & wait
grep -hE '^\[2.*parts|Error|line ' /tmp/a.log /tmp/b.log
