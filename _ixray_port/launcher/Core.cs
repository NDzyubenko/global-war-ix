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
    }
    public class Known { public string sha256; public long size; public long time; }
    public class Installed { public string version; public Dictionary<string, Known> known = new Dictionary<string, Known>(); }
    public class Settings { public string lang; public string skipped; }
    public class JournalItem { public string path; public bool had; public string sha256; }
    public class Journal { public string from; public string to; public string state; public List<JournalItem> items = new List<JournalItem>(); }

    public class Problem : Exception
    {
        public readonly string Code; public readonly object[] Args;
        public Problem(string code, params object[] args) : base(code + " " + string.Join(" ", args.Select(a => "" + a).ToArray())) { Code = code; Args = args; }
    }

    public class Core
    {
        public const string Version = "1.0";
        const string Home = "https://github.com/NDzyubenko/global-war-ix/releases/";
        const string Layer = "ixr_addons/90_gw_update";

        public readonly string Root;
        readonly string source;                                 // tests: a folder or http://127.0.0.1 instead of GitHub
        public readonly Settings Settings;
        public Installed State;
        public Manifest Remote;
        public List<FileEntry> Wanted = new List<FileEntry>();
        public List<string> Extra = new List<string>();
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

        /// players have the update layer of the installer 1.2; in the one-piece game the same files lie in gamedata
        string LayerDir()
        {
            string layer = Path.Combine(Root, Layer.Replace('/', Path.DirectorySeparatorChar)), one = Path.Combine(Root, "gamedata");
            foreach (string d in new[] { layer, one })
                if (File.Exists(Path.Combine(d, "scripts", "gw_language.script"))) return d;
            return null;
        }
        public bool HasBase { get { return LayerDir() != null; } }

        /// where a file of the list lies. Nothing outside the update layer, bin and docs can be named
        string Place(string root, string path)
        {
            if (string.IsNullOrEmpty(path) || path.IndexOfAny(new[] { ':', '\\', '*', '?', '"', '<', '>', '|' }) >= 0 || path.StartsWith("/")
                || path.Split(new[] { '/' }).Any(x => x.Trim(' ', '.').Length == 0 || x.EndsWith(" ") || x.EndsWith("."))) throw new Problem("bad_list", path);
            string dir;
            if (root == "layer") dir = LayerDir();
            else if (root == "game" && (path.StartsWith("bin/") || path.StartsWith("docs/"))) dir = Root;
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

        public void Play()
        {
            Process.Start(new ProcessStartInfo(GameExe) { WorkingDirectory = Root, UseShellExecute = false });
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
        string Address(string url)
        {
            if (source != null) return source.TrimEnd('/', '\\') + "/" + url.Substring(url.LastIndexOf('/') + 1);
            if (!url.StartsWith(Home, StringComparison.Ordinal) || url.Contains("..")) throw new Problem("bad_list", url);
            return url;
        }

        static WebRequest Ask(string address, long from)
        {
            if (!address.StartsWith("http")) return null;
            HttpWebRequest r = (HttpWebRequest)WebRequest.Create(address);
            r.UserAgent = "GlobalWarIX-Launcher";
            r.Timeout = 15000;
            r.ReadWriteTimeout = 30000;
            r.CachePolicy = new System.Net.Cache.RequestCachePolicy(System.Net.Cache.RequestCacheLevel.NoCacheNoStore);
            if (from > 0) r.AddRange(from);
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
        string Download(string name, PackInfo p, long before, long total)
        {
            string file = My("download", p.sha256 + ".zip"), part = file + ".part";
            Directory.CreateDirectory(My("download"));
            if (File.Exists(file) && Hash(file) == p.sha256) return file;
            DropFile(file);
            string address = Address(p.url);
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
            Wanted.Clear();
            Extra.Clear();
            string text = ReadText(Address(Home + "latest/download/update.json"));
            Manifest m = Parse<Manifest>(text);
            if (m == null || m.version == null || m.files == null || m.packs == null) throw new Problem("bad_list", "empty");
            if (m.format != 1) { Remote = new Manifest { launcher = m.launcher }; throw new Problem("old_launcher"); }
            Remote = m;
            if (!HasBase) return;
            long done = 0, all = m.files.Sum(f => f.size);
            HashSet<string> seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (FileEntry f in m.files)
            {
                string full = Place(f.root, f.path), key = Short(full);
                if (!seen.Add(key) || !m.packs.ContainsKey(f.pack)) throw new Problem("bad_list", f.path);
                if (Now(full, key, deep) != f.sha256) Wanted.Add(f);
                Progress("check", done += f.size, all);
            }
            foreach (RemoveEntry r in m.remove ?? new List<RemoveEntry>())
            {
                string full = Place(r.root, r.path);
                if (seen.Contains(Short(full))) throw new Problem("bad_list", r.path);
                if (File.Exists(full)) Extra.Add(full);
            }
            if (UpToDate) State.version = m.version;
            try { Save(My("installed.json"), State); } catch (Exception e) { Log("installed: " + e.Message); }
            Log("check " + m.version + ": " + Wanted.Count + " files to get, " + Extra.Count + " to remove");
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

        public bool UpToDate { get { return Remote != null && Wanted.Count == 0 && Extra.Count == 0; } }
        IEnumerable<string> Packs { get { return Wanted.Select(f => f.pack).Distinct(); } }
        public long DownloadSize { get { return Packs.Sum(p => Remote.packs[p].size); } }
        public bool IsRepair { get { return Remote != null && State.version == Remote.version; } }

        // ------------------------------------------------------------------------------------------ install
        public void Update()
        {
            Cancel = false;
            if (GameRuns()) throw new Problem("game_runs");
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
        static void Put(string from, string to, bool move)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(to));
            string near = to + ".gwnew";
            DropFile(near);
            if (move) File.Move(from, near); else File.Copy(from, near);
            DropFile(to);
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
