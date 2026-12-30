// Global War IX launcher: checking, downloading, installing and rolling back updates. No window here, see Window.cs.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

namespace GlobalWarLauncher
{
    // the names are those of update.json (make_update.py)
    public class PackInfo { public string url; public string sha256; public long size; }
    public class FileEntry { public string root; public string path; public string sha256; public long size; public string pack; }
    public class RemoveEntry { public string root; public string path; }
    public class NewsEntry { public string version; public string date; public List<string> rus; public List<string> eng; }
    public class BaseInfo { public string version; public string at; public string url; public string sha256; public long size; }
    public class Part { public string Url; public long Size; }
    public class BaseFile { public string Path; public string Sha256; public long Size; public int Part; public long At; public long Packed; public bool Pressed; public bool Soft; }
    public class LauncherInfo { public string version; public string url; }
    public class Manifest
    {
        public int format;
        public string version;
        public string needs;                                    // the installer that has to be there first
        public Dictionary<string, PackInfo> packs = new Dictionary<string, PackInfo>();
        public List<FileEntry> files = new List<FileEntry>();
        public List<RemoveEntry> remove = new List<RemoveEntry>();
        public List<NewsEntry> news = new List<NewsEntry>();
        public LauncherInfo launcher;
        public BaseInfo whole;                                  // the list of the complete game (make_base.py)
    }
    public class Known { public string sha256; public long size; public long time; }
    public class Installed { public string version; public Dictionary<string, Known> known = new Dictionary<string, Known>(); }
    public class Settings { public string lang; public string skipped; public bool dbg; public string args; }
    public class JournalItem { public string path; public bool had; public string sha256; }
    public class Journal { public string from; public string to; public string state; public List<JournalItem> items = new List<JournalItem>(); }

    public class Problem : Exception
    {
        public readonly string Code; public readonly object[] Args;
        public Problem(string code, params object[] args) : base(code + " " + string.Join(" ", args.Select(a => "" + a).ToArray())) { Code = code; Args = args; }
    }

    public class Core
    {
        public const string Version = "1.1";
        const string Home = "https://github.com/NDzyubenko/global-war-ix/releases/";
        const string Exe = "GlobalWarIX_Launcher.exe";
        const string Layer = "ixr_addons/90_gw_update";

        public readonly string Root;
        readonly string source;                                 // tests: a folder or http://127.0.0.1 instead of GitHub
        public readonly Settings Settings;
        public Installed State;
        public Manifest Remote;
        public List<FileEntry> Wanted = new List<FileEntry>();
        public List<string> Extra = new List<string>();
        public List<BaseFile> Lost = new List<BaseFile>();      // of the complete game: missing, after a full check damaged too
        public int Missing, Damaged;                            // both kinds, files of updates included
        public bool SelfChanged;                                // this program was replaced by an update
        List<Part> parts = new List<Part>();
        public volatile bool Cancel;
        public Action<string, long, long> Progress = delegate { };

        string My(params string[] p) { return Path.Combine(new[] { Root, "launcher" }.Concat(p).ToArray()); }
        string Backup { get { return My("backup"); } }

        public Core(string root, string source)
        {
            Root = Path.GetFullPath(root).TrimEnd('\\', '/');
            this.source = source;
            ServicePointManager.SecurityProtocol = (SecurityProtocolType)(3072 | 12288);      // TLS 1.2, 1.3
            Settings = Load<Settings>(My("settings.json")) ?? new Settings();
            State = Load<Installed>(My("installed.json")) ?? new Installed();
        }

        // ------------------------------------------------------------------------------------------ the game folder
        public string GameExe { get { return Path.Combine(Root, "bin", "xrEngine.exe"); } }
        public bool HasGame { get { return File.Exists(GameExe); } }

        /// players of 1.0 have the update layer of the installer 1.2; in the one-piece game the same files lie in gamedata
        string LayerDir()
        {
            string layer = Path.Combine(Root, Layer.Replace('/', Path.DirectorySeparatorChar)), one = Path.Combine(Root, "gamedata");
            if (File.Exists(Path.Combine(layer, "scripts", "gw_language.script")) || (Directory.Exists(layer) && State.version != null)) return layer;
            return OnePiece ? one : null;
        }
        public bool HasBase { get { return LayerDir() != null; } }

        /// only this game is brought back to what the complete list says. A stray folder or another game must never start a download of gigabytes
        public bool OnePiece
        {
            get
            {
                string addons = Path.Combine(Root, "ixr_addons");
                if (Directory.Exists(addons) && Directory.GetDirectories(addons).Any(d => Path.GetFileName(d).Equals("05_gw_war", StringComparison.OrdinalIgnoreCase) || Path.GetFileName(d).Equals("90_gw_update", StringComparison.OrdinalIgnoreCase))) return false;
                return File.Exists(Path.Combine(Root, "gamedata", "scripts", "gw_language.script")) || File.Exists(My("full.txt"));
            }
        }

        /// where a file of the list lies. Saves, settings and everything else outside the game's own folders cannot be named
        string Place(string root, string path)
        {
            if (string.IsNullOrEmpty(path) || path.IndexOfAny(new[] { ':', '\\', '*', '?', '"', '<', '>', '|' }) >= 0 || path.StartsWith("/")
                || path.Split(new[] { '/' }).Any(x => x.Trim(' ', '.').Length == 0 || x.EndsWith(" ") || x.EndsWith("."))) throw new Problem("bad_list", path);
            string dir;
            if (root == "layer") dir = LayerDir();
            else if (root == "game" && (path.StartsWith("bin/") || path.StartsWith("docs/") || path == Exe)) dir = Root;
            else if (root == "whole" && (path.StartsWith("bin/") || path.StartsWith("docs/") || path.StartsWith("gamedata/") || path == "fsgame.ltx" || path == "engine_external.ltx" || path == ".xrignore")) dir = Root;
            else throw new Problem("bad_list", root + ":" + path);
            if (dir == null) throw new Problem("no_base");
            string full = Path.GetFullPath(Path.Combine(dir, path.Replace('/', Path.DirectorySeparatorChar)));
            if (!full.StartsWith(dir + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)) throw new Problem("bad_list", path);
            return full;
        }
        string Short(string full) { return full.Substring(Root.Length + 1); }

        public static bool GameRuns()
        {
            Process[] p = Process.GetProcessesByName("xrEngine");
            foreach (Process x in p) x.Dispose();
            return p.Length > 0;
        }

        /// what the game is started with: the debug menu (Esc, then S) and the player's own words
        public string PlayArgs
        {
            get
            {
                string own = Tidy(Settings.args);
                return Settings.dbg && !own.Split(' ').Contains("-dbg") ? ("-dbg " + own).Trim() : own;
            }
        }
        public static string Tidy(string s) { return string.Join(" ", (s ?? "").Split(new[] { ' ', '\t', '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries)); }

        public void Play()
        {
            string a = PlayArgs;
            Log("play" + (a == "" ? "" : ": " + a));
            Process.Start(new ProcessStartInfo(GameExe, a) { WorkingDirectory = Root, UseShellExecute = false });
        }

        // ------------------------------------------------------------------------------------------ small things
        static string Json(object o) { return new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Serialize(o); }
        static T Parse<T>(string s) { return new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Deserialize<T>(s); }
        static T Load<T>(string path) where T : class
        {
            try { return File.Exists(path) ? Parse<T>(File.ReadAllText(path, Encoding.UTF8)) : null; }
            catch (Exception) { return null; }                  // a damaged file of ours is as good as none
        }
        static void Save(string path, object o)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            using (FileStream f = new FileStream(path + ".new", FileMode.Create))
            {
                byte[] b = Encoding.UTF8.GetBytes(Json(o));
                f.Write(b, 0, b.Length);
                f.Flush(true);
            }
            if (File.Exists(path)) File.Delete(path);
            File.Move(path + ".new", path);
        }
        public void SaveSettings() { try { Save(My("settings.json"), Settings); } catch (Exception e) { Log("settings: " + e.Message); } }

        public void Log(string s)
        {
            try
            {
                Directory.CreateDirectory(My());
                string p = My("launcher.log");
                if (File.Exists(p) && new FileInfo(p).Length > 500000) File.Delete(p);
                File.AppendAllText(p, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss ") + s + "\r\n", Encoding.UTF8);
            }
            catch (Exception) { }
        }

        static string Hash(string path)
        {
            using (SHA256 h = SHA256.Create())
            using (FileStream f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 1 << 20))
                return BitConverter.ToString(h.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
        }

        static void Wipe(string dir) { if (Directory.Exists(dir)) Directory.Delete(dir, true); }
        static void DropFile(string p)
        {
            if (!File.Exists(p)) return;
            File.SetAttributes(p, FileAttributes.Normal);
            File.Delete(p);
        }

        // ------------------------------------------------------------------------------------------ network
        /// Updates come only from the releases of the mod. The parts of the complete game may lie anywhere: update.json has the hash of their list,
        /// the list has the hash of every file, so that another storage cannot slip in anything of its own
        string Address(string url, bool whole = false)
        {
            if (source != null) return source.TrimEnd('/', '\\') + "/" + url.Substring(url.LastIndexOf('/') + 1);
            if (whole && url.StartsWith("https://", StringComparison.Ordinal) && !url.Contains("..")) return url;
            if (!url.StartsWith(Home, StringComparison.Ordinal) || url.Contains("..")) throw new Problem("bad_list", url);
            return url;
        }

        static WebRequest Ask(string address, long from, long to = -1)
        {
            if (!address.StartsWith("http")) return null;
            HttpWebRequest r = (HttpWebRequest)WebRequest.Create(address);
            r.UserAgent = "GlobalWarIX-Launcher";
            r.Timeout = 15000;
            r.ReadWriteTimeout = 30000;
            r.CachePolicy = new System.Net.Cache.RequestCachePolicy(System.Net.Cache.RequestCacheLevel.NoCacheNoStore);
            if (to >= 0) r.AddRange(from, to); else if (from > 0) r.AddRange(from);
            return r;
        }

        string ReadText(string address)
        {
            WebRequest r = Ask(address, 0);
            if (r == null) return File.ReadAllText(address, Encoding.UTF8);
            using (WebResponse a = r.GetResponse())
            using (StreamReader s = new StreamReader(a.GetResponseStream(), Encoding.UTF8)) return s.ReadToEnd();
        }

        /// goes on from where it was cut; the result is checked by its hash
        string Download(string name, PackInfo p, long before, long total, bool whole = false)
        {
            string file = My("download", p.sha256 + ".zip"), part = file + ".part";
            Directory.CreateDirectory(My("download"));
            if (File.Exists(file) && Hash(file) == p.sha256) return file;
            DropFile(file);
            string address = Address(p.url, whole);
            for (int attempt = 1; ; attempt++)
            {
                try
                {
                    long have = File.Exists(part) ? new FileInfo(part).Length : 0;
                    if (have > p.size) { DropFile(part); have = 0; }
                    if (have < p.size)
                    {
                        WebRequest r = Ask(address, have);
                        WebResponse answer = r == null ? null : r.GetResponse();
                        using (Stream s = answer == null ? File.OpenRead(address) : answer.GetResponseStream())
                        {
                            HttpWebResponse h = answer as HttpWebResponse;
                            if (h != null && have > 0 && h.StatusCode != HttpStatusCode.PartialContent) have = 0;
                            if (h == null) s.Seek(have, SeekOrigin.Begin);
                            using (FileStream f = new FileStream(part, have > 0 ? FileMode.Append : FileMode.Create))
                            {
                                byte[] b = new byte[1 << 16];
                                int n;
                                while ((n = s.Read(b, 0, b.Length)) > 0)
                                {
                                    if (Cancel) throw new Problem("cancelled");
                                    f.Write(b, 0, n);
                                    have += n;
                                    if (have > p.size) break;
                                    Progress("download", before + have, total);
                                }
                            }
                        }
                        if (answer != null) answer.Close();
                    }
                    if (have < p.size) throw new IOException("cut at " + have + " of " + p.size);
                    if (Hash(part) == p.sha256) { File.Move(part, file); return file; }
                    DropFile(part);
                    Log("wrong hash of " + name);
                    if (attempt >= 2) throw new Problem("bad_download");
                }
                catch (Exception e)
                {
                    if (e is Problem) throw;
                    if (!(e is WebException || e is IOException)) throw;
                    Log("download " + name + ", attempt " + attempt + ": " + e.Message);
                    if (attempt >= 4 || Full(e)) throw;
                    for (int i = 0; i < attempt * 10 && !Cancel; i++) Thread.Sleep(100);
                }
            }
        }
        static bool Full(Exception e) { int c = System.Runtime.InteropServices.Marshal.GetHRForException(e) & 0xffff; return c == 112 || c == 39; }

        // ------------------------------------------------------------------------------------------ check
        /// deep = read every file anew, else a file with the same size and time is taken as it was
        public void Check(bool deep)
        {
            Remote = null;
            Cancel = false;
            Wanted.Clear();
            Extra.Clear();
            Lost.Clear();
            Missing = Damaged = 0;
            string text = ReadText(Address(Home + "latest/download/update.json"));
            Manifest m = Parse<Manifest>(text);
            if (m == null || m.version == null || m.files == null || m.packs == null) throw new Problem("bad_list", "empty");
            if (m.format != 1) { Remote = new Manifest { launcher = m.launcher }; throw new Problem("old_launcher"); }
            Remote = m;
            if (!HasBase) return;
            List<BaseFile> whole = m.whole != null && OnePiece ? Whole(m.whole) : new List<BaseFile>();
            long done = 0, all = m.files.Sum(f => f.size);
            HashSet<string> seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (FileEntry f in m.files)
            {
                string full = Place(f.root, f.path), key = Short(full);
                if (!seen.Add(key) || !m.packs.ContainsKey(f.pack)) throw new Problem("bad_list", f.path);
                string now = Now(full, key, deep);
                if (now != f.sha256)
                {
                    // a file of the installed version that the player changed is left alone until a full check is asked for
                    bool here = now != null && new FileInfo(full).Length > 0;
                    if (here && !deep && State.version == m.version) continue;
                    Wanted.Add(f);
                    if (here) Damaged++; else Missing++;
                }
                Progress("check", done += f.size, all);
            }
            foreach (RemoveEntry r in m.remove ?? new List<RemoveEntry>())
            {
                string full = Place(r.root, r.path);
                if (seen.Contains(Short(full))) throw new Problem("bad_list", r.path);
                if (File.Exists(full)) Extra.Add(full);
            }
            foreach (RemoveEntry r in m.remove ?? new List<RemoveEntry>()) seen.Add(Short(Place(r.root, r.path)));
            CheckWhole(whole.Where(f => !seen.Contains(f.Path.Replace('/', Path.DirectorySeparatorChar))).ToList(), deep);
            if (Wanted.Count == 0 && Extra.Count == 0) State.version = m.version;
            try { Save(My("installed.json"), State); } catch (Exception e) { Log("installed: " + e.Message); }
            Log("check " + m.version + ": " + Wanted.Count + " files to get, " + Extra.Count + " to remove" + (whole.Count > 0 ? ", complete game: " + Lost.Count + " of " + whole.Count + " to mend" : "") + (deep ? ", full" : ""));
        }

        /// "at": the folder where the list and the parts lie now; without it they are where the list says
        static string At(BaseInfo b, string url) { return b.at == null ? url : b.at.TrimEnd(new[] { '/' }) + "/" + url.Substring(url.LastIndexOf('/') + 1); }

        /// the list of the complete game, kept on the disk: it is several MB and changes only with a new installer
        List<BaseFile> Whole(BaseInfo b)
        {
            if (b.sha256 == null || b.sha256.Length != 64 || !b.sha256.All(c => "0123456789abcdef".IndexOf(c) >= 0)) throw new Problem("bad_list", "whole");
            string file = My("whole_" + b.sha256.Substring(0, 16) + ".gz");
            if (!File.Exists(file) || Hash(file) != b.sha256)
            {
                string got = Download("the list of files", new PackInfo { url = b.at == null ? b.url : At(b, b.url), sha256 = b.sha256, size = b.size }, 0, b.size, true);
                foreach (string old in Directory.GetFiles(My(), "whole_*.gz")) DropFile(old);
                File.Move(got, file);
            }
            List<BaseFile> all = new List<BaseFile>();
            parts = new List<Part>();
            using (StreamReader s = new StreamReader(new GZipStream(File.OpenRead(file), CompressionMode.Decompress), Encoding.UTF8))
            {
                if (s.ReadLine() != "gwbase 1") throw new Problem("old_launcher");
                for (string l; (l = s.ReadLine()) != null;)
                {
                    string[] w = l.Split(new[] { '\t' });
                    if (w[0] == "P" && w.Length == 3) parts.Add(new Part { Url = At(b, w[1]), Size = long.Parse(w[2]) });
                    else if (w[0] == "F" && w.Length == 8)
                    {
                        int kind = int.Parse(w[7]);
                        BaseFile f = new BaseFile { Path = w[1], Sha256 = w[2], Size = long.Parse(w[3]), Part = int.Parse(w[4]), At = long.Parse(w[5]), Packed = long.Parse(w[6]), Pressed = (kind & 1) != 0, Soft = (kind & 2) != 0 };
                        if (f.Part < 0 || f.Part >= parts.Count || f.At < 0 || f.Size < 0 || f.Packed < 0 || f.At + f.Packed > parts[f.Part].Size) throw new Problem("bad_list", f.Path);
                        all.Add(f);
                    }
                    else throw new Problem("bad_list", "whole");
                }
            }
            return all;
        }

        /// quick: what is not there or is empty. Full: every file is read; what the player may change himself is only looked for
        void CheckWhole(List<BaseFile> files, bool deep)
        {
            Dictionary<string, long> there = new Dictionary<string, long>(StringComparer.OrdinalIgnoreCase);
            foreach (string top in files.Select(f => f.Path.IndexOf('/') < 0 ? "" : f.Path.Substring(0, f.Path.IndexOf('/'))).Distinct())
            {
                DirectoryInfo d = new DirectoryInfo(Path.Combine(Root, top));
                if (!d.Exists) continue;
                foreach (FileInfo i in d.EnumerateFiles("*", top == "" ? SearchOption.TopDirectoryOnly : SearchOption.AllDirectories))
                    there[i.FullName.Substring(Root.Length + 1).Replace('\\', '/')] = i.Length;
            }
            long done = 0, all = files.Sum(f => f.Size);
            List<BaseFile> read = new List<BaseFile>();
            foreach (BaseFile f in files)
            {
                string full = Place("whole", f.Path);
                long size;
                if (!there.TryGetValue(f.Path, out size) || (size == 0 && f.Size > 0)) { Lost.Add(f); Missing++; done += f.Size; }
                else if (!deep || f.Soft) done += f.Size;
                else if (size != f.Size) { Lost.Add(f); Damaged++; done += f.Size; Log("differs: " + Short(full)); }
                else read.Add(f);
            }
            if (!deep || read.Count == 0) return;
            Exception fail = null;
            int next = -1;
            object door = new object();
            Thread[] hands = new Thread[Math.Max(1, Math.Min(4, Environment.ProcessorCount / 2))];
            for (int h = 0; h < hands.Length; h++)
            {
                hands[h] = new Thread(delegate()
                {
                    try
                    {
                        for (int i; fail == null && !Cancel && (i = Interlocked.Increment(ref next)) < read.Count;)
                        {
                            BaseFile f = read[i];
                            string sum;
                            try { sum = Hash(Place("whole", f.Path)); }
                            catch (IOException e) { Log("cannot read " + f.Path + ": " + e.Message); sum = null; }   // a bad sector is a defect as well
                            lock (door)
                            {
                                if (sum != f.Sha256) { Lost.Add(f); Damaged++; Log("differs: " + f.Path); }
                                Progress("check", done += f.Size, all);
                            }
                        }
                    }
                    catch (Exception e) { fail = e; }
                });
                hands[h].IsBackground = true;
                hands[h].Start();
            }
            foreach (Thread h in hands) h.Join();
            if (Cancel) throw new Problem("check_stopped");
            if (fail != null) throw new IOException("check: " + fail.Message, fail);
        }

        /// a new version, then what is missing
        public void Fix()
        {
            Cancel = false;
            if (GameRuns()) throw new Problem("game_runs");
            if (Wanted.Count > 0 || Extra.Count > 0) Update();
            if (Lost.Count > 0) Mend();
        }

        /// Files of the complete game, one by one out of the middle of the big parts. Each is checked and put in place by itself,
        /// so that a stop at any moment loses nothing: the next start finds what is still missing.
        void Mend()
        {
            List<BaseFile> todo = Lost.OrderBy(f => f.Part).ThenBy(f => f.At).ToList();
            long total = todo.Sum(f => f.Packed), before = 0, need = todo.Sum(f => f.Size) + 2 * todo.Max(f => f.Size) + (50 << 20), free = long.MaxValue;
            try { free = new DriveInfo(Path.GetPathRoot(Root)).AvailableFreeSpace; } catch (Exception) { }
            if (free < need) throw new Problem("no_space", need >> 20);
            Directory.CreateDirectory(My("download"));
            string piece = My("download", "piece"), ready = My("download", "ready");
            int at = 0, tries = 0;
            long have = 0;                                      // of the file at hand
            DropFile(piece);
            while (at < todo.Count)
            {
                // neighbours go in one request; small gaps are cheaper to read than to skip
                int end = at + 1;
                long stop = todo[at].At + todo[at].Packed;
                while (end < todo.Count && todo[end].Part == todo[at].Part && todo[end].At <= stop + (256 << 10) && stop - todo[at].At < (256 << 20))
                { stop = Math.Max(stop, todo[end].At + todo[end].Packed); end++; }
                int from = at;
                try
                {
                    long pos = todo[at].At + have;
                    string address = Address(parts[todo[at].Part].Url, true);
                    WebRequest r = stop > pos ? Ask(address, pos, stop - 1) : null;
                    WebResponse answer = r == null ? null : r.GetResponse();
                    try
                    {
                        HttpWebResponse h = answer as HttpWebResponse;
                        if (h != null && h.StatusCode != HttpStatusCode.PartialContent) throw new Problem("bad_download");
                        using (Stream s = stop <= pos ? Stream.Null : h != null ? answer.GetResponseStream() : File.OpenRead(address))
                        {
                            if (s is FileStream) s.Seek(pos, SeekOrigin.Begin);
                            byte[] b = new byte[1 << 16];
                            for (; at < end; at++, have = 0)
                            {
                                BaseFile f = todo[at];
                                if (at > from && todo[at - 1].At == f.At && todo[at - 1].Sha256 == f.Sha256) { }      // the same content once more: the piece is still there
                                else
                                {
                                    while (pos < f.At + have) { int n = s.Read(b, 0, (int)Math.Min(b.Length, f.At + have - pos)); if (n <= 0) throw new IOException("cut at a gap"); pos += n; }
                                    using (FileStream o = new FileStream(piece, have > 0 ? FileMode.Append : FileMode.Create))
                                        while (have < f.Packed)
                                        {
                                            if (Cancel) throw new Problem("cancelled");
                                            int n = s.Read(b, 0, (int)Math.Min(b.Length, f.Packed - have));
                                            if (n <= 0) throw new IOException("cut at " + have + " of " + f.Path);
                                            o.Write(b, 0, n);
                                            pos += n; have += n; tries = 0;
                                            Progress("download", before + have, total);
                                        }
                                }
                                using (Stream i = f.Pressed ? new DeflateStream(File.OpenRead(piece), CompressionMode.Decompress) : (Stream)File.OpenRead(piece))
                                using (FileStream o = new FileStream(ready, FileMode.Create))
                                    for (int n; (n = i.Read(b, 0, b.Length)) > 0;) { o.Write(b, 0, n); if (o.Length > f.Size) throw new Problem("bad_download"); }
                                if (Hash(ready) != f.Sha256) throw new Problem("bad_download");
                                Put(ready, Place("whole", f.Path), true);
                                Lost.Remove(f);
                                before += f.Packed;
                                Progress("download", before, total);
                            }
                        }
                    }
                    finally { if (answer != null) answer.Close(); }
                }
                catch (Exception e)
                {
                    if (e is InvalidDataException) throw new Problem("bad_download");
                    if (!(e is WebException) && !(e is IOException && e.Message.StartsWith("cut at")) && !(e is IOException && e.InnerException is System.Net.Sockets.SocketException)) throw;
                    Log("mending, attempt " + (tries + 1) + ": " + e.Message);
                    if (++tries >= 5) throw;
                    for (int i = 0; i < tries * 10 && !Cancel; i++) Thread.Sleep(100);
                    if (Cancel) throw new Problem("cancelled");
                }
            }
            Log("mended " + todo.Count + " files, " + (total >> 20) + " MB");
            Missing = Damaged = 0;
            try { Wipe(My("download")); } catch (Exception e) { Log("download: " + e.Message); }
        }

        string Now(string full, string key, bool deep)
        {
            FileInfo i = new FileInfo(full);
            if (!i.Exists) { State.known.Remove(key); return null; }
            Known k;
            if (!deep && State.known.TryGetValue(key, out k) && k.size == i.Length && k.time == i.LastWriteTimeUtc.Ticks) return k.sha256;
            k = new Known { size = i.Length, time = i.LastWriteTimeUtc.Ticks, sha256 = Hash(full) };
            State.known[key] = k;
            return k.sha256;
        }

        public bool UpToDate { get { return Remote != null && Wanted.Count == 0 && Extra.Count == 0 && Lost.Count == 0; } }
        IEnumerable<string> Packs { get { return Wanted.Select(f => f.pack).Distinct(); } }
        public long DownloadSize { get { return Packs.Sum(p => Remote.packs[p].size); } }
        public long AllSize { get { return DownloadSize + Lost.Sum(f => f.Packed); } }
        public bool IsNew { get { return Remote != null && State.version != Remote.version && (Wanted.Count > 0 || Extra.Count > 0); } }
        public bool IsRepair { get { return Remote != null && State.version == Remote.version; } }

        // ------------------------------------------------------------------------------------------ install
        void Update()
        {
            string stage = My("stage");
            try
            {
                Wipe(stage);
                Directory.CreateDirectory(stage);
                long total = DownloadSize, need = total + 2 * Wanted.Sum(f => f.size), before = 0;
                long free = long.MaxValue;
                try { free = new DriveInfo(Path.GetPathRoot(Root)).AvailableFreeSpace; } catch (Exception) { }
                if (free < need + (50 << 20)) throw new Problem("no_space", (need >> 20) + 50);

                foreach (string name in Packs.ToList())
                {
                    PackInfo p = Remote.packs[name];
                    string zip = Download(name, p, before, total);
                    before += p.size;
                    List<FileEntry> mine = Wanted.Where(f => f.pack == name).ToList();
                    using (ZipArchive z = ZipFile.OpenRead(zip))
                        for (int i = 0; i < mine.Count; i++)
                        {
                            if (Cancel) throw new Problem("cancelled");
                            FileEntry f = mine[i];
                            ZipArchiveEntry e = z.GetEntry(f.root + "/" + f.path);
                            string to = StagePlace(stage, f);
                            if (e == null || e.Length != f.size) throw new Problem("bad_download");
                            Directory.CreateDirectory(Path.GetDirectoryName(to));
                            using (Stream a = e.Open())
                            using (FileStream b = new FileStream(to, FileMode.Create)) a.CopyTo(b, 1 << 20);
                            if (Hash(to) != f.sha256) throw new Problem("bad_download");
                            Progress("unpack", i + 1, mine.Count);
                        }
                }
                if (GameRuns()) throw new Problem("game_runs");
                Install(stage);
            }
            finally
            {
                try { Wipe(stage); } catch (Exception e) { Log("stage: " + e.Message); }
            }
            try { Wipe(My("download")); } catch (Exception e) { Log("download: " + e.Message); }
        }

        string StagePlace(string stage, FileEntry f) { return Path.Combine(stage, f.root, f.path.Replace('/', Path.DirectorySeparatorChar)); }

        /// first everything old is copied aside, only then the game is touched; a break in the middle is undone at the next start
        void Install(string stage)
        {
            bool repair = IsRepair;
            string keep = My("backup_new");
            Wipe(keep);
            Journal j = new Journal { from = State.version ?? Remote.needs ?? "?", to = Remote.version, state = "copying" };
            List<string> targets = Wanted.Select(f => Place(f.root, f.path)).Concat(Extra).ToList();
            Save(Path.Combine(keep, "journal.json"), j);
            foreach (string t in targets)
            {
                JournalItem i = new JournalItem { path = Short(t), had = File.Exists(t) };
                if (i.had)
                {
                    string to = Path.Combine(keep, "files", i.path);
                    Directory.CreateDirectory(Path.GetDirectoryName(to));
                    File.Copy(t, to, true);
                    i.sha256 = Hash(to);
                }
                j.items.Add(i);
            }
            j.state = "installing";
            Save(Path.Combine(keep, "journal.json"), j);
            try
            {
                for (int i = 0; i < Wanted.Count; i++)
                {
                    if (Environment.GetEnvironmentVariable("GW_LAUNCHER_TEST_BREAK") == "" + i) { Process.GetCurrentProcess().Kill(); Thread.Sleep(5000); }
                    Put(StagePlace(stage, Wanted[i]), targets[i], true);
                    Progress("install", i + 1, Wanted.Count);
                }
                foreach (string x in Extra) DropFile(x);
            }
            catch (Exception e)
            {
                Log("install: " + e);
                Restore(keep, j);
                Wipe(keep);
                throw;
            }
            if (repair) Wipe(keep);                             // the way back to the last version stays
            else
            {
                j.state = "done";
                Save(Path.Combine(keep, "journal.json"), j);
                Wipe(Backup);
                Directory.Move(keep, Backup);
            }
            State.version = Remote.version;
            State.known.Clear();
            Settings.skipped = null;
            Save(My("installed.json"), State);
            SaveSettings();
            Log((repair ? "repaired " : "installed ") + Remote.version + ", files: " + Wanted.Count);
            Wanted.Clear();
            Extra.Clear();
        }

        /// through a new file next to the old one: the old one is whole until the last moment
        void Put(string from, string to, bool move)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(to));
            string near = to + ".gwnew";
            DropFile(near);
            if (move) File.Move(from, near); else File.Copy(from, near);
            if (File.Exists(to) && to.Equals(System.Reflection.Assembly.GetExecutingAssembly().Location, StringComparison.OrdinalIgnoreCase))
            {
                // a running program cannot be deleted, but it can be renamed; the next start clears it away
                DropFile(to + ".gwold");
                File.Move(to, to + ".gwold");
                SelfChanged = true;
            }
            else DropFile(to);
            File.Move(near, to);
        }

        void Restore(string from, Journal j)
        {
            int n = 0;
            foreach (JournalItem i in j.items)
            {
                string to = Path.GetFullPath(Path.Combine(Root, i.path));
                if (!to.StartsWith(Root + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)) throw new Problem("bad_list", i.path);
                DropFile(to + ".gwnew");
                if (!i.had) DropFile(to);
                else if (!File.Exists(to) || Hash(to) != i.sha256) Put(Path.Combine(from, "files", i.path), to, false);
                Progress("restore", ++n, j.items.Count);
            }
        }

        /// true when an update was cut (power, crash) and the old files are back
        public bool FixBroken()
        {
            try { DropFile(System.Reflection.Assembly.GetExecutingAssembly().Location + ".gwold"); } catch (Exception) { }  // the old one may still be closing
            string keep = My("backup_new");
            if (!Directory.Exists(keep)) return false;
            Journal j = Load<Journal>(Path.Combine(keep, "journal.json"));
            if (j != null && j.state == "done")                 // cut between the last file and the renaming
            {
                Wipe(Backup);
                Directory.Move(keep, Backup);
                return false;
            }
            bool was = j != null && j.state == "installing";
            if (was) { if (GameRuns()) throw new Problem("game_runs"); Restore(keep, j); State.known.Clear(); Log("a cut update was undone"); }
            Wipe(keep);
            return was;
        }

        public string BackVersion
        {
            get { Journal j = Load<Journal>(Path.Combine(Backup, "journal.json")); return j == null || j.state != "done" ? null : j.from; }
        }

        public void RollBack()
        {
            if (GameRuns()) throw new Problem("game_runs");
            Journal j = Load<Journal>(Path.Combine(Backup, "journal.json"));
            if (j == null || j.state != "done") return;
            foreach (JournalItem i in j.items)                  // all or nothing
                if (i.had && (!File.Exists(Path.Combine(Backup, "files", i.path)) || Hash(Path.Combine(Backup, "files", i.path)) != i.sha256)) throw new Problem("bad_backup");
            Restore(Backup, j);
            State.version = j.from;
            State.known.Clear();
            Settings.skipped = j.to;
            Save(My("installed.json"), State);
            SaveSettings();
            Wipe(Backup);
            Log("rolled back from " + j.to + " to " + j.from);
        }
    }
}
