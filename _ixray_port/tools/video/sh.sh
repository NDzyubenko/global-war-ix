# sh.sh n cols clip... -> t.png : rows of frames of each clip
V=D:/gw_scratch/video; cd $V; n=$1; c=$2; shift 2; L=""; for x in "$@"; do ./gwedit.exe sheet raw/$x.mp4 t_$x.ppm $n $c; L="$L t_$x.ppm"; done
python - $L <<'P'
import sys; from PIL import Image
im=[Image.open(x) for x in sys.argv[1:]]; w=max(i.width for i in im); h=sum(i.height for i in im); o=Image.new('RGB',(w,h)); y=0
for i in im: o.paste(i,(0,y)); y+=i.height
if w>1900: o=o.resize((1900,int(h*1900/w)))
o.save('t.png')
P
rm -f $L
