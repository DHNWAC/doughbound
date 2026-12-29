#!/bin/bash
cd /home/user/work/pack/ClayStudio/qa/preview; f=(); for x in "${@:3}"; do f+=($x.png); done
/home/user/work/v45/bin/python ../../src/qa.py -- /home/user/work/s.png $1 $2 ${f[@]}
