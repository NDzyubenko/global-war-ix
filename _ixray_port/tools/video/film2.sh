# film.sh <save: field|cordon|bar|name> <scene> <seconds>
S=D:/gw_scratch; V=$S/video; G="/d/Games/Global War IX Clean"; A="$G/appdata_ix"
for w in $(seq 90); do mkdir $V/lock 2>/dev/null && break; sleep 1; done; trap "rmdir $V/lock" EXIT
tasklist | grep -qi xrengine && { echo GAME RUNNING; exit 1; }
mkdir -p $V/raw; rm -f $V/raw/cmd.txt $V/raw/film.log
case $1 in field) n="test_obvesov";; cordon) n="save - На Болота";; bar) n="";; *) n="$1";; esac
python - "$(cygpath -m "$A/savedgames")" "$n" <<'P' || exit 1
import os,sys,shutil
d=sys.argv[1]; want=sys.argv[2].lower(); got={}
if not want:
    b='D:/Games/Global War/_ixray_port/save_backup_20261224_1210/'
    for e in('.scop','.scoc'): shutil.copyfile(b+'gwtest_c1'+e,d+'/gwtest_c1'+e)
    sys.exit()
def norm(n):
    try: return b''.join(bytes([ord(c)]) if ord(c)<256 else c.encode('cp1252') for c in n).decode('utf-8')
    except Exception: return n
for x in os.listdir(d):
    for n in (x,norm(x)):
        r,e=os.path.splitext(n.lower())
        if r==want and e in('.scop','.scoc'): got[e]=x
if len(got)!=2: sys.exit('no save '+repr(got))
for e,x in got.items(): shutil.copyfile(os.path.join(d,x),os.path.join(d,'gwtest_c1'+e))
P
cp $V/gw_film.script "$G/ixr_addons/10_gw_ixray_compat/scripts/"; cp "$A/user.ltx" $V/user.ltx.bak
(timeout $(( $3 + 100 )) powershell -ExecutionPolicy Bypass -File $S/${HITCH:-hitch.ps1} -Post "run_string gw_film.run('$2')" -Name film -Warm 60 -Frames 60000 -Extra "-gw_verbose -gw_sound -gw_video" > $V/raw/run.txt 2>&1) & R=$!
for k in $(seq 40); do P=$(tasklist | grep -i xrengine | awk '{print $2}'); [ -n "$P" ] && break; sleep 0.5; done
$V/gwcap.exe 0 "$V/raw" ring > $V/raw/cap.txt 2>&1 & C=$!
if [ "$2" = menu ]; then for k in $(seq 80); do grep -q "rec mainmenu" $V/raw/film.log 2>/dev/null && break; sleep 0.5; done; sleep 7; echo quit > $V/raw/cmd.txt; sleep 2; taskkill //PID $P //F; fi
wait $R; wait $C
cmp -s "$A/user.ltx" $V/user.ltx.bak || cp $V/user.ltx.bak "$A/user.ltx"
rm -f "$G/ixr_addons/10_gw_ixray_compat/scripts/gw_film.script"
cat $V/raw/cap.txt $V/raw/film.log; L=$(ls -t "$A/logs"/ixray-*.log|head -1); grep -aE "FATAL|LUA. Error|RUNTIME" "$L" | sort | uniq -c | head -5; tasklist | grep -i xrengine
