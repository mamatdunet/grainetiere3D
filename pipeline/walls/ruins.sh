# the blocks side by side, then all together; "bash ruins.sh merge" keeps the blocks
# from the working folder
if [ "$1" != merge ]; then rm -f ru/part-*.pkl
(python3 ruins.py C1 C2 > r5.log 2>&1; python3 ruins.py apS N1 > r1.log 2>&1) & python3 ruins.py apN N2 T2 W3 > r2.log 2>&1 & python3 ruins.py gard N3 N5 W1 > r3.log 2>&1 & python3 ruins.py T1 N4 L2 W2 P1 > r4.log 2>&1 & wait; fi
date +%T; python3 ruins.py > ruins.log 2>&1; tail -2 ruins.log; date +%T
