# waits till the filming is over (the lock is gone)
for q in $(seq 20); do [ -d D:/gw_scratch/video/lock ] && break; sleep 0.5; done; while [ -d D:/gw_scratch/video/lock ]; do sleep 1; done
