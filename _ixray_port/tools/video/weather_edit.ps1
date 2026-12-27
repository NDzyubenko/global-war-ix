# Joins the scenes of film_weather.ps1 into one video with the name of the weather and the clock.
# powershell -ExecutionPolicy Bypass -File weather_edit.ps1 -Edit <gwedit.exe> -Raw <folder with s01.mp4 and film.log>
param([string]$Edit, [string]$Raw)
$ErrorActionPreference = "Stop"
$names = @{
	gw_clear_1 = "Ясно, вариант 1"; gw_clear_2 = "Ясно, вариант 2"; gw_partly_1 = "Переменная облачность"
	gw_cloudy_1 = "Пасмурно, вариант 1"; gw_cloudy_2 = "Пасмурно, вариант 2"
	gw_rain_1 = "Дождь, вариант 1"; gw_rain_2 = "Дождь, вариант 2"
	gw_storm_1 = "Гроза, вариант 1"; gw_storm_2 = "Гроза, вариант 2"
}
Add-Type -ReferencedAssemblies System.Drawing @"
using System; using System.IO; using System.Drawing; using System.Drawing.Imaging; using System.Drawing.Text;
public static class Caption {
	public static void Save(string file, string text, float size, int w, int h) {
		using (var b = new Bitmap(w, h, PixelFormat.Format32bppArgb)) {
			using (var g = Graphics.FromImage(b)) using (var f = new Font("Segoe UI Semibold", size, GraphicsUnit.Pixel)) using (var back = new SolidBrush(Color.FromArgb(120, 0, 0, 0))) {
				g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
				g.FillRectangle(back, 0, 0, Math.Min(w, g.MeasureString(text, f).Width + 28), h);
				g.DrawString(text, f, Brushes.White, 14, (h - f.GetHeight(g)) / 2);
			}
			var d = b.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
			var p = new byte[w * h * 4]; System.Runtime.InteropServices.Marshal.Copy(d.Scan0, p, 0, p.Length); b.UnlockBits(d);
			for (int i = 0; i < p.Length; i += 4) { byte t = p[i]; p[i] = p[i + 2]; p[i + 2] = t; }
			using (var o = new BinaryWriter(File.Create(file))) { o.Write(w); o.Write(h); o.Write(p); }
		}
	}
}
"@
$inv = [Globalization.CultureInfo]::InvariantCulture
function N($x) { ([double]$x).ToString("0.###", $inv) }
$cap = "$Raw\cap"; New-Item -ItemType Directory -Force $cap | Out-Null
$edl = @(); $t = 0.0
foreach ($line in Get-Content "$Raw\film.log") {
	if ($line -notmatch "scene (\d+) (\S+) from (\d+):(\d+) hours ([\d.]+) seconds (\d+)") { continue }
	$n = "{0:d2}" -f [int]$Matches[1]; $weather = $Matches[2]
	$from = [int]$Matches[3] * 60 + [int]$Matches[4]; $rate = [double]::Parse($Matches[5], $inv) * 60 / [int]$Matches[6]; $len = [int]$Matches[6]
	$name = $names[$weather]
	if (!$name) { $name = if ($weather -like "*clear*") { "Ясная ночь, вечер и утро" } else { "Пасмурная ночь" } }
	$edl += "clip src=s$n.mp4 len=$len vol=0.6"
	[Caption]::Save("$cap\n$n.rgba", $name, 40, 700, 64)
	$edl += "over src=cap/n$n.rgba t0=$(N $t) t1=$(N ($t + $len)) x=60 y=930 anim=cut"
	# the clock moves in steps of 15 minutes
	$a = 0.0
	while ($a -lt $len) {
		$minute = [math]::Floor(($from + $a * $rate) / 15 + 0.001) * 15
		$b = [math]::Min([double]$len, ($minute + 15 - $from) / $rate)
		$m = $minute % 1440; $id = "{0:d2}{1:d2}" -f [int][math]::Floor($m / 60), [int]($m % 60)
		if (!(Test-Path "$cap\c$id.rgba")) { [Caption]::Save("$cap\c$id.rgba", $id.Insert(2, ":"), 40, 150, 64) }
		$edl += "over src=cap/c$id.rgba t0=$(N ($t + $a)) t1=$(N ($t + $b)) x=60 y=858 anim=cut"
		$a = $b
	}
	$t += $len
}
[IO.File]::WriteAllLines("$Raw\weather.edl", $edl)
& $Edit still "$Raw\weather.edl" "$Raw\still.ppm" 3 7.5 40 97.5 112.5 127.5 145 155
& $Edit cut "$Raw\weather.edl" "$Raw\weather_1080p60.mp4" 1080 16 60
& $Edit cut "$Raw\weather.edl" "$Raw\weather_720p30.mp4" 720 3.5 30
Get-ChildItem $Raw -Filter weather_*.mp4 | Select-Object Name, Length
