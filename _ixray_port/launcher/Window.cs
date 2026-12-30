// Global War IX launcher: the window. Everything is drawn by hand on a 960x560 picture that is scaled to the screen's DPI.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.IO;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Global War IX Launcher")]
[assembly: AssemblyProduct("Global War IX")]
[assembly: AssemblyVersion("1.2.0.0")]

namespace GlobalWarLauncher
{
    static class Words
    {
        public static bool Rus;
        static readonly Dictionary<string, string[]> T = new Dictionary<string, string[]> {
            { "play", new[] { "ИГРАТЬ", "PLAY" } },
            { "fix", new[] { "ИСПРАВИТЬ", "REPAIR" } },
            { "update", new[] { "ОБНОВИТЬ", "UPDATE" } },
            { "cancel", new[] { "ОТМЕНА", "CANCEL" } },
            { "wait", new[] { "ПОДОЖДИ", "WAIT" } },
            { "play_old", new[] { "Играть так", "Play anyway" } },
            { "check", new[] { "Проверить всю игру", "Check the whole game" } },
            { "back", new[] { "Вернуть версию {0}", "Go back to {0}" } },
            { "folder", new[] { "Папка игры", "Game folder" } },
            { "news", new[] { "ЧТО НОВОГО", "WHAT'S NEW" } },
            { "no_news", new[] { "Здесь появится список изменений.", "The list of changes will appear here." } },
            { "looking", new[] { "Ищу обновления…", "Looking for updates…" } },
            { "s_check", new[] { "Проверяю файлы: {0} из {1} ГБ", "Checking files: {0} of {1} GB" } },
            { "s_download", new[] { "Качаю: {0} из {1} МБ", "Downloading: {0} of {1} MB" } },
            { "s_unpack", new[] { "Распаковываю", "Unpacking" } },
            { "s_install", new[] { "Устанавливаю, не закрывай окно", "Installing, do not close the window" } },
            { "s_restore", new[] { "Возвращаю прежние файлы", "Putting the old files back" } },
            { "latest", new[] { "Установлена последняя версия", "You have the latest version" } },
            { "found", new[] { "Есть обновление {0}, {1} МБ", "Update {0} is available, {1} MB" } },
            { "found_skipped", new[] { "Обновление {0} отложено: ты вернул прошлую версию", "Update {0} is on hold: you went back to the old version" } },
            { "found_lost", new[] { "Не хватает файлов: {0}, скачать {1} МБ", "Missing files: {0}, {1} MB to download" } },
            { "found_defects", new[] { "Не хватает файлов: {0}, изменены или повреждены: {1}. Скачать {2} МБ. Свои правки и моды в этих файлах пропадут", "Missing files: {0}, changed or damaged: {1}. {2} MB to download. Your own edits and mods in these files will be lost" } },
            { "whole", new[] { "Вся игра проверена, все файлы на месте и целы", "The whole game is checked, every file is in place and intact" } },
            { "whole_part", new[] { "Файлы обновлений целы. Всю игру лаунчер проверяет только в полной версии", "The files of the updates are intact. The whole game is checked only in the full version" } },
            { "mended", new[] { "Готово, все файлы на месте", "Done, every file is in place" } },
            { "check_stopped", new[] { "Проверка остановлена", "The check was stopped" } },
            { "found_broken", new[] { "Часть файлов обновления изменена или повреждена, скачать заново: {0} МБ", "Some files of the update are changed or damaged, download again: {0} MB" } },
            { "updated", new[] { "Готово, установлена версия {0}", "Done, version {0} is installed" } },
            { "rolled", new[] { "Готово, вернулась версия {0}", "Done, version {0} is back" } },
            { "unbroken", new[] { "Прошлое обновление оборвалось, прежние файлы на месте", "The last update was cut off, the old files are back" } },
            { "cancelled", new[] { "Загрузка остановлена, в следующий раз продолжится с этого места", "Download stopped, it will go on from here next time" } },
            { "offline", new[] { "Не получилось проверить обновления. Играть можно и так", "Could not check for updates. You can still play" } },
            { "none", new[] { "Обновлений пока не выпускали", "No updates have been published yet" } },
            { "net", new[] { "Загрузка оборвалась. Попробуй ещё раз, продолжится с того же места", "The download was cut off. Try again, it will go on from the same place" } },
            { "bad_download", new[] { "Скачанный файл повреждён, игра не тронута. Попробуй ещё раз", "The downloaded file is damaged, the game was not touched. Try again" } },
            { "bad_list", new[] { "В списке обновлений ошибка, игра не тронута", "The update list has a mistake, the game was not touched" } },
            { "bad_backup", new[] { "Запасные файлы повреждены, вернуть прошлую версию нельзя", "The saved files are damaged, cannot go back" } },
            { "old_launcher", new[] { "Нужен новый лаунчер. Нажми сюда, чтобы открыть страницу", "A new launcher is needed. Click here to open the page" } },
            { "restarts", new[] { "Лаунчер обновился и сейчас откроется заново", "The launcher was updated and will open again now" } },
            { "no_game", new[] { "Здесь нет игры. Положи лаунчер в папку игры, где лежит папка bin", "The game is not here. Put the launcher into the game folder, next to the bin folder" } },
            { "no_base", new[] { "Для обновлений сначала поставь патч 1.2", "Install patch 1.2 first to get updates" } },
            { "game_runs", new[] { "Сначала закрой игру", "Close the game first" } },
            { "no_space", new[] { "Мало места на диске, нужно {0} МБ", "Not enough disk space, {0} MB needed" } },
            { "no_rights", new[] { "Нет доступа к папке игры. Запусти лаунчер от имени администратора", "No access to the game folder. Run the launcher as administrator" } },
            { "busy_file", new[] { "Файл занят другой программой, прежние файлы на месте. Закрой её и повтори", "A file is used by another program, the old files are back. Close it and try again" } },
            { "error", new[] { "Ошибка, подробности в launcher\\launcher.log", "Error, see launcher\\launcher.log" } },
            { "dbg", new[] { "Отладка -dbg: Esc, затем S", "Debug -dbg: Esc, then S" } },
            { "args", new[] { "Параметры запуска", "Launch options" } },
            { "args_now", new[] { "Параметры запуска: {0}", "Launch options: {0}" } },
            { "args_hint", new[] { "Эти слова добавятся к запуску игры, через пробел. Пусто: обычный запуск.", "These words are added when the game starts, separated by spaces. Empty: a normal start." } },
            { "ok", new[] { "Сохранить", "Save" } },
            { "no", new[] { "Отмена", "Cancel" } },
            { "version", new[] { "Версия {0}", "Version {0}" } },
            { "ask_back", new[] { "Вернуть версию {0}?\n\nФайлы последнего обновления заменятся прежними. Сохранения и настройки не трогаются.", "Go back to version {0}?\n\nThe files of the last update will be replaced with the old ones. Saves and settings are not touched." } },
        };
        public static string Get(string key, params object[] a) { return string.Format(T[key][Rus ? 0 : 1], a); }
        public static bool Has(string key) { return T.ContainsKey(key); }
    }

    class Zone { public string Name; public RectangleF Box; public Action Do; }

    class Window : Form
    {
        const int W = 960, H = 560;
        static readonly Color Amber = Color.FromArgb(232, 170, 60), Pale = Color.FromArgb(222, 220, 210), Dim = Color.FromArgb(150, 150, 142), Bad = Color.FromArgb(232, 120, 90);
        readonly Core core;
        readonly Image back;
        readonly float scale;
        readonly List<Zone> zones = new List<Zone>();
        readonly string family;
        string hover = "", key = "looking"; object[] args = new object[0];
        bool bad, busy, canCancel;
        volatile string step; long now, all;                    // told by the worker
        float scroll, scrollMax;
        Point drag; bool dragging;
        readonly System.Windows.Forms.Timer tick = new System.Windows.Forms.Timer { Interval = 60 };

        public Window(Core core)
        {
            this.core = core;
            using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("back.jpg")) if (s != null) back = new Bitmap(s);
            using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("icon.ico")) try { if (s != null) Icon = new Icon(s); } catch (ArgumentException) { }
            using (Graphics g = CreateGraphics()) scale = Math.Max(1f, g.DpiX / 96f);
            Rectangle room = Screen.PrimaryScreen.WorkingArea;
            scale = Math.Min(scale, Math.Min(room.Width / (float)W, room.Height / (float)H));
            family = "Segoe UI";
            using (Font f = new Font(family, 10)) if (f.Name != family) family = "DejaVu Sans";
            Text = "Global War IX";
            FormBorderStyle = FormBorderStyle.None;
            StartPosition = FormStartPosition.CenterScreen;
            AutoScaleMode = AutoScaleMode.None;
            ClientSize = new Size((int)(W * scale), (int)(H * scale));
            DoubleBuffered = true;
            KeyPreview = true;
            tick.Tick += delegate { if (busy) Invalidate(); };
            tick.Start();
            core.Progress = delegate(string s, long a, long b) { step = s; Interlocked.Exchange(ref now, a); Interlocked.Exchange(ref all, b); };
            Shown += delegate { Start(false, true); };
        }

        // ------------------------------------------------------------------------------------------ work
        void Say(string k, bool wrong, params object[] a) { key = k; bad = wrong; args = a; }

        void Work(bool cancellable, Action job, Action after)
        {
            if (busy) return;
            busy = true; canCancel = cancellable; step = null; core.Cancel = false;
            Invalidate();
            Thread t = new Thread(delegate()
            {
                Exception fail = null;
                try { job(); } catch (Exception e) { fail = e; if (!(e is Problem)) core.Log(e.ToString()); else core.Log(e.Message); }
                try
                {
                    BeginInvoke((Action)delegate
                    {
                        busy = false; step = null;
                        if (fail != null) Explain(fail); else after();
                        Invalidate();
                    });
                }
                catch (InvalidOperationException) { }           // the window is gone
            });
            t.IsBackground = true;
            t.Start();
        }

        void Explain(Exception e)
        {
            Problem p = e as Problem;
            WebException w = e as WebException;
            if (p != null) Say(Words.Has(p.Code) ? p.Code : "error", p.Code != "cancelled", p.Args);
            else if (core.Remote == null && w != null && w.Response is HttpWebResponse && ((HttpWebResponse)w.Response).StatusCode == HttpStatusCode.NotFound) Say("none", false);
            else if (core.Remote == null && (w != null || e is IOException)) Say("offline", false);
            else if (w != null) Say("net", true);
            else if (e is UnauthorizedAccessException) Say("no_rights", true);
            else if (e is IOException) Say((e.Message ?? "").StartsWith("cut at") ? "net" : "busy_file", true);
            else Say("error", true);
        }

        void Start(bool deep, bool first)
        {
            if (!core.HasGame && !core.OnePiece) { Say("no_game", true); Invalidate(); return; }
            bool undone = false;
            Say("looking", false);
            Work(deep, delegate { if (first) undone = core.FixBroken(); core.Check(deep); }, delegate
            {
                string mb = Mb(core.AllSize);
                if (!core.HasBase) Say("no_base", true);
                else if (core.UpToDate) Say(undone ? "unbroken" : !deep ? "latest" : core.Remote.whole != null && core.OnePiece ? "whole" : "whole_part", false);
                else if (deep && !core.IsNew) Say("found_defects", true, core.Missing, core.Damaged, mb);
                else if (Held) Say("found_skipped", false, core.Remote.version);
                else if (core.IsNew) Say("found", false, core.Remote.version, mb);
                else Say("found_lost", true, core.Missing, mb);
                // at the opening a new version and missing files are fetched without a question; what the player went back from is not
                if (first && CanUpdate && !Held) Update_();
            });
        }
        static string Mb(long n) { return n < 1000000 ? (n / 1e6).ToString("0.0") : (n / 1e6).ToString("0"); }

        bool CanUpdate { get { return core.HasBase && core.Remote != null && core.Remote.version != null && !core.UpToDate; } }
        bool Held { get { return CanUpdate && core.IsNew && core.Settings.skipped == core.Remote.version; } }

        void Update_() { bool fresh = core.IsNew; Work(true, core.Fix, delegate
        {
            if (fresh) Say("updated", false, core.State.version); else Say("mended", false);
            if (!core.SelfChanged) return;
            Say("restarts", false);
            string me = Assembly.GetExecutingAssembly().Location;
            System.Windows.Forms.Timer t = new System.Windows.Forms.Timer { Interval = 1500 };
            t.Tick += delegate { t.Stop(); Program.Again = me; Close(); };
            t.Start();
        }); }
        void Play()
        {
            if (busy || !core.HasGame) return;
            try { core.Play(); Close(); } catch (Exception e) { core.Log(e.ToString()); Say("error", true); Invalidate(); }
        }
        void Back()
        {
            string v = core.BackVersion;
            if (v == null || busy || MessageBox.Show(this, Words.Get("ask_back", v), "Global War IX", MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK) return;
            Work(false, delegate { core.RollBack(); core.Check(false); }, delegate { Say("rolled", false, v); });
        }
        static void Open(string what) { try { Process.Start(new ProcessStartInfo(what) { UseShellExecute = true }); } catch (Exception) { } }
        void OpenPage() { Open("https://github.com/NDzyubenko/global-war-ix/releases"); }
        void Main_() { if (busy) { if (canCancel && step != "install" && step != "restore") core.Cancel = true; } else if (CanUpdate && !Held) Update_(); else Play(); }

        // ------------------------------------------------------------------------------------------ drawing
        Font F(float size, bool bold) { return new Font(family, size, bold ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel); }

        void Button(Graphics g, string name, string text, RectangleF r, bool on, bool big, Action act)
        {
            bool hot = on && hover == name;
            if (on) zones.Add(new Zone { Name = name, Box = r, Do = act });
            Color c = on ? Amber : Dim;
            using (Brush b = new SolidBrush(big && on ? (hot ? Color.FromArgb(250, 192, 84) : Amber) : Color.FromArgb(hot ? 90 : 60, hot ? 90 : 20, hot ? 74 : 22, hot ? 40 : 22))) g.FillRectangle(b, r);
            using (Pen p = new Pen(big && on ? Color.FromArgb(255, 214, 130) : Color.FromArgb(hot ? 220 : 110, c))) g.DrawRectangle(p, r.X, r.Y, r.Width, r.Height);
            using (Font f = F(big ? 24 : 13.5f, big))
            using (Brush b = new SolidBrush(big && on ? Color.FromArgb(24, 20, 12) : on ? Pale : Dim))
            using (StringFormat s = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center, FormatFlags = StringFormatFlags.NoWrap }) g.DrawString(text, f, b, r, s);
        }

        void Word(Graphics g, string name, string text, float x, float y, float size, Color c, Action act)
        {
            using (Font f = F(size, false))
            using (Brush b = new SolidBrush(act != null && hover == name ? Amber : c))
            {
                g.DrawString(text, f, b, x, y);
                if (act != null) { SizeF s = g.MeasureString(text, f); zones.Add(new Zone { Name = name, Box = new RectangleF(x, y, s.Width, s.Height), Do = act }); }
            }
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            Graphics g = e.Graphics;
            zones.Clear();
            g.ScaleTransform(scale, scale);
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.InterpolationMode = InterpolationMode.HighQualityBicubic;
            g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
            g.Clear(Color.FromArgb(18, 20, 20));
            if (back != null) g.DrawImage(back, new Rectangle(0, 0, W, H));
            using (Brush b = new LinearGradientBrush(new Rectangle(-1, -1, W + 2, H + 2), Color.FromArgb(205, 10, 12, 12), Color.FromArgb(40, 10, 12, 12), 0f)) g.FillRectangle(b, 0, 0, W, H);
            using (Brush b = new LinearGradientBrush(new Rectangle(0, 339, W, 222), Color.FromArgb(0, 8, 10, 10), Color.FromArgb(235, 8, 10, 10), 90f)) g.FillRectangle(b, 0, 340, W, 220);

            using (Font f = F(38, true)) using (Brush b = new SolidBrush(Pale)) g.DrawString("GLOBAL WAR", f, b, 34, 26);
            using (Font f = F(38, true)) using (Brush b = new SolidBrush(Amber)) { SizeF s; using (Font k = F(38, true)) s = g.MeasureString("GLOBAL WAR", k); g.DrawString("IX", f, b, 34 + s.Width + 2, 26); }
            using (Brush b = new SolidBrush(Amber)) g.FillRectangle(b, 42, 78, 56, 3);

            using (Brush b = new SolidBrush(Color.FromArgb(150, 10, 12, 12))) g.FillRectangle(b, W - 274, 10, 262, 36);
            Word(g, "rus", "Русский", W - 262, 20, 14, Words.Rus ? Amber : Dim, delegate { SetLang(true); });
            Word(g, "eng", "English", W - 186, 20, 14, Words.Rus ? Dim : Amber, delegate { SetLang(false); });
            Word(g, "min", "–", W - 82, 14, 20, Pale, delegate { WindowState = FormWindowState.Minimized; });
            Word(g, "close", "×", W - 48, 10, 24, Pale, Close);

            News(g, new RectangleF(42, 104, 500, 270));

            // state
            string text = null; float part = -1;
            if (busy && step != null)
            {
                long a = Interlocked.Read(ref now), b = Interlocked.Read(ref all);
                part = b > 0 ? Math.Min(1f, a / (float)b) : 0;
                text = step == "check" ? (b < 1000000000 ? Words.Get("looking") : Words.Get("s_check", (a / 1e9).ToString("0.0"), (b / 1e9).ToString("0.0"))) : step == "download" ? Words.Get("s_download", (a / 1e6).ToString("0.0"), (b / 1e6).ToString("0.0")) : Words.Get("s_" + step);
            }
            else text = Words.Get(key, args);
            string v = core.State.version;
            using (Font f = F(13, false)) using (Brush b = new SolidBrush(Dim)) g.DrawString(v == null ? "" : Words.Get("version", v), f, b, 40, 404);
            using (Font f = F(16, false)) using (Brush b = new SolidBrush(bad && !busy ? Bad : Pale)) g.DrawString(text, f, b, new RectangleF(39, 424, 580, 50));
            if (key == "old_launcher" && !busy) zones.Add(new Zone { Name = "page", Box = new RectangleF(39, 424, 560, 40), Do = OpenPage });
            
            using (Brush b = new SolidBrush(Color.FromArgb(90, 255, 255, 255))) g.FillRectangle(b, 42, 476, 560, 3);
            if (part >= 0) using (Brush b = new SolidBrush(Amber)) g.FillRectangle(b, 42, 476, 560 * part, 3);

            float x = 42;
            bool free = !busy && core.HasGame, able = !busy && (core.HasGame || core.OnePiece);
            if (CanUpdate) { Button(g, "alt", Held ? Words.Get("update").Substring(0, 1) + Words.Get("update").Substring(1).ToLower() : Words.Get("play_old"), new RectangleF(x, 498, 120, 32), free, false, Held ? (Action)Update_ : Play); x += 130; }
            Button(g, "check", Words.Get("check"), new RectangleF(x, 498, 180, 32), able, false, delegate { Start(true, false); }); x += 190;
            string back_ = core.BackVersion;
            if (back_ != null) { Button(g, "back", Words.Get("back", back_), new RectangleF(x, 498, 180, 32), free, false, Back); x += 190; }
            if (x < 500) Button(g, "folder", Words.Get("folder"), new RectangleF(x, 498, 110, 32), true, false, delegate { Open(core.Root); });

            // how the game is started
            RectangleF tickBox = new RectangleF(W - 291, 404, 15, 15);
            bool hot = hover == "dbg";
            using (Brush b = new SolidBrush(core.Settings.dbg ? Amber : Color.FromArgb(120, 20, 22, 22))) g.FillRectangle(b, tickBox);
            using (Pen p = new Pen(core.Settings.dbg || hot ? Amber : Dim)) g.DrawRectangle(p, tickBox.X, tickBox.Y, tickBox.Width, tickBox.Height);
            if (core.Settings.dbg) using (Pen p = new Pen(Color.FromArgb(24, 20, 12), 2.4f)) g.DrawLines(p, new[] { new PointF(W - 288, 411.5f), new PointF(W - 285, 415), new PointF(W - 279, 407.5f) });
            Word(g, "dbg", Words.Get("dbg"), W - 270, 402, 14, Pale, SwitchDbg);
            zones.Add(new Zone { Name = "dbg", Box = new RectangleF(W - 296, 399, 24, 25), Do = SwitchDbg });
            string own = Core.Tidy(core.Settings.args);
            Word(g, "args", own == "" ? Words.Get("args") + "…" : Words.Get("args_now", own.Length > 13 ? own.Substring(0, 12) + "…" : own), W - 295, 430, 14, own == "" ? Dim : Pale, AskArgs);

            bool stop = busy && canCancel && step != "install" && step != "restore";
            string main = stop ? "cancel" : busy ? "wait" : CanUpdate && !Held ? (core.IsNew ? "update" : "fix") : "play";
            Button(g, "main", Words.Get(main), new RectangleF(W - 292, 462, 250, 68), stop || (CanUpdate && !Held ? able : free), true, Main_);
            using (Pen p = new Pen(Color.FromArgb(120, Amber))) g.DrawRectangle(p, 0.5f, 0.5f, W - 1, H - 1);
        }

        void News(Graphics g, RectangleF r)
        {
            using (Font f = F(13, true)) using (Brush b = new SolidBrush(Amber)) g.DrawString(Words.Get("news"), f, b, r.X - 3, r.Y);
            r = new RectangleF(r.X, r.Y + 24, r.Width, r.Height - 24);
            GraphicsState was = g.Save();
            g.SetClip(r);
            float y = r.Y - scroll;
            using (Font head = F(17, true)) using (Font f = F(14, false)) using (Brush p = new SolidBrush(Pale)) using (Brush d = new SolidBrush(Dim)) using (Brush a = new SolidBrush(Amber))
            {
                List<NewsEntry> all = core.Remote == null ? null : core.Remote.news;
                if (all == null || all.Count == 0) { g.DrawString(Words.Get("no_news"), f, d, r.X - 3, y); y += 24; }
                else foreach (NewsEntry n in all)
                {
                    g.DrawString(n.version, head, p, r.X - 3, y);
                    g.DrawString(n.date ?? "", f, d, r.X + g.MeasureString(n.version, head).Width + 4, y + 3);
                    y += 28;
                    foreach (string line in (Words.Rus ? n.rus : n.eng) ?? new List<string>())
                    {
                        float h = g.MeasureString(line, f, (int)r.Width - 26).Height;
                        g.FillRectangle(a, r.X + 1, y + 8, 5, 5);
                        g.DrawString(line, f, p, new RectangleF(r.X + 14, y, r.Width - 26, h + 2));
                        y += h + 5;
                    }
                    y += 12;
                }
            }
            g.Restore(was);
            scrollMax = Math.Max(0, y - 17 + scroll - r.Bottom);  // 17: the empty space after the last line
            if (scrollMax > 0)
            {
                float h = r.Height * r.Height / (r.Height + scrollMax);
                using (Brush b = new SolidBrush(Color.FromArgb(110, Amber))) g.FillRectangle(b, r.Right - 4, r.Y + (r.Height - h) * scroll / scrollMax, 3, h);
            }
        }

        void SwitchDbg() { core.Settings.dbg = !core.Settings.dbg; core.SaveSettings(); Invalidate(); }

        void AskArgs()
        {
            using (Form f = new Form { Text = Words.Get("args"), FormBorderStyle = FormBorderStyle.FixedDialog, StartPosition = FormStartPosition.CenterParent, MinimizeBox = false, MaximizeBox = false,
                ShowInTaskbar = false, AutoScaleMode = AutoScaleMode.None, ClientSize = new Size((int)(440 * scale), (int)(132 * scale)), BackColor = Color.FromArgb(24, 26, 26), ForeColor = Pale, Font = F(14 * scale, false) })
            {
                Func<int, int, int, int, Rectangle> at = delegate(int x, int y, int w, int h) { return new Rectangle((int)(x * scale), (int)(y * scale), (int)(w * scale), (int)(h * scale)); };
                TextBox t = new TextBox { Bounds = at(16, 56, 408, 26), Text = Core.Tidy(core.Settings.args), MaxLength = 500, BackColor = Color.FromArgb(40, 42, 42), ForeColor = Pale, BorderStyle = BorderStyle.FixedSingle };
                Button yes = new Button { Bounds = at(212, 92, 102, 28), Text = Words.Get("ok"), DialogResult = DialogResult.OK, FlatStyle = FlatStyle.Flat, BackColor = Amber, ForeColor = Color.FromArgb(24, 20, 12) };
                Button no = new Button { Bounds = at(322, 92, 102, 28), Text = Words.Get("no"), DialogResult = DialogResult.Cancel, FlatStyle = FlatStyle.Flat };
                f.Controls.AddRange(new Control[] { new Label { Bounds = at(14, 10, 412, 42), Text = Words.Get("args_hint") }, t, yes, no });
                f.AcceptButton = yes; f.CancelButton = no;
                if (f.ShowDialog(this) != DialogResult.OK) return;
                core.Settings.args = Core.Tidy(t.Text);
                core.SaveSettings();
                Invalidate();
            }
        }

        void SetLang(bool rus) { Words.Rus = rus; core.Settings.lang = rus ? "rus" : "eng"; core.SaveSettings(); scroll = 0; Invalidate(); }
        

        // ------------------------------------------------------------------------------------------ mouse, keys
        Zone At(Point p) { float x = p.X / scale, y = p.Y / scale; return zones.FindLast(z => z.Box.Contains(x, y)); }
        protected override void OnMouseMove(MouseEventArgs e)
        {
            if (dragging) { Location = new Point(Location.X + e.X - drag.X, Location.Y + e.Y - drag.Y); return; }
            Zone z = At(e.Location);
            string n = z == null ? "" : z.Name;
            if (n != hover) { hover = n; Cursor = n == "" ? Cursors.Default : Cursors.Hand; Invalidate(); }
        }
        protected override void OnMouseDown(MouseEventArgs e) { if (e.Button == MouseButtons.Left && At(e.Location) == null) { dragging = true; drag = e.Location; } }
        protected override void OnMouseUp(MouseEventArgs e)
        {
            if (dragging) { dragging = false; return; }
            Zone z = e.Button == MouseButtons.Left ? At(e.Location) : null;
            if (z != null) z.Do();
        }
        protected override void OnMouseWheel(MouseEventArgs e) { scroll = Math.Max(0, Math.Min(scrollMax, scroll - e.Delta * 0.4f)); Invalidate(); }
        protected override void OnKeyDown(KeyEventArgs e) { if (e.KeyCode == Keys.Enter && !busy) Main_(); else if (e.KeyCode == Keys.Escape) Close(); }
        protected override void OnFormClosing(FormClosingEventArgs e)
        {
            // a download may be left, putting files in place may not
            if (busy && (step == "install" || step == "restore") && e.CloseReason != CloseReason.WindowsShutDown) e.Cancel = true;
            else core.Cancel = true;
            base.OnFormClosing(e);
        }
    }

    static class Program
    {
        public static string Again;                              // the launcher replaced itself: open the new one
        [DllImport("user32.dll")] static extern bool SetProcessDPIAware();

        [STAThread]
        static int Main(string[] args)
        {
            string root = AppDomain.CurrentDomain.BaseDirectory, source = null, todo = null;
            foreach (string a in args)
            {
                if (a.StartsWith("/root:")) root = a.Substring(6);
                else if (a.StartsWith("/source:")) source = a.Substring(8);
                else if (a.StartsWith("/do:")) todo = a.Substring(4);
            }
            Uri u;                                              // tests only: this computer, nothing from the net
            if (source != null && !Directory.Exists(source) && !(Uri.TryCreate(source, UriKind.Absolute, out u) && u.Scheme == "http" && u.Host == "127.0.0.1")) source = null;
            Core core = new Core(root, source);
            if (todo != null) return Silent(core, todo);
            bool one;
            using (Mutex m = new Mutex(true, "GlobalWarIX_Launcher", out one))
            {
                if (!one) return 0;
                try { SetProcessDPIAware(); } catch (Exception) { }
                string lang = core.Settings.lang ?? System.Globalization.CultureInfo.CurrentUICulture.TwoLetterISOLanguageName;
                Words.Rus = lang == "rus" || lang == "ru" || lang == "uk" || lang == "be" || lang == "kk";
                Application.EnableVisualStyles();
                Application.Run(new Window(core));
            }
            if (Again != null) Process.Start(new ProcessStartInfo(Again) { UseShellExecute = false, WorkingDirectory = root });
            return 0;
        }

        /// /do:check, verify (full), update, repair (full), back, play - for tests. 0 = done, 1 = there is an update, 2 = a problem (its name is in the log)
        static int Silent(Core core, string todo)
        {
            try
            {
                bool undone = core.FixBroken();
                if (undone) core.Log("undone");
                if (todo == "play") { core.Play(); return 0; }
                if (todo == "back") { core.RollBack(); return 0; }
                core.Check(todo == "verify" || todo == "repair");
                if (!core.HasBase) throw new Problem("no_base");
                if ((todo == "update" || todo == "repair") && !core.UpToDate) core.Fix();
                return core.UpToDate ? 0 : 1;
            }
            catch (Exception e) { core.Log("PROBLEM " + (e is Problem ? e.Message : e.ToString())); Console.WriteLine(e is Problem ? e.Message : e.GetType().Name + " " + e.Message); return 2; }
        }
    }
}
