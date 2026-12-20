// Satucord Setup: per-user installer for the Satucord desktop app (Windows).
// Build: desktop\windows\build.cmd  (uses the C# compiler that ships with Windows, .NET Framework 4)
//
// Downloads the host package from the server (checked by sha256), unpacks it into
// %LOCALAPPDATA%\Satucord, points the app at the server, adds Start menu + desktop shortcuts
// and a Settings > Apps entry. No admin rights, nothing outside the user's profile.
// Self-hosting? Change HostName (and PackageSha256 if you built your own package).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Satucord Setup")]
[assembly: AssemblyProduct("Satucord")]
[assembly: AssemblyVersion("1.0.9002.1")]

static class Config
{
    public const string HostName = "satucord.meowed.fyi";
    public const string Version = "1.0.9002";
    public const string PackageSha256 = "@SHA256@";
}

static class Installer
{
    public static string Root { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Satucord"); } }
    public static string AppDir { get { return Path.Combine(Root, "app-" + Config.Version); } }
    public static string Exe { get { return Path.Combine(AppDir, "Discord.exe"); } }
    public static string DataDir { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "discordsatucord"); } }
    static string MenuLnk { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Satucord.lnk"); } }
    static string DeskLnk { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Satucord.lnk"); } }
    const string UninstKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Satucord";

    public static bool Installed { get { return File.Exists(Exe); } }

    public static void StopRunning()
    {
        foreach (var p in Process.GetProcessesByName("Discord"))
        {
            try
            {
                if (p.MainModule.FileName.StartsWith(Root, StringComparison.OrdinalIgnoreCase)) { p.Kill(); p.WaitForExit(3000); }
            }
            catch { }
        }
    }

    public static void Install(string host, Action<int, string> report)
    {
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072; // TLS 1.2
        string url = "https://" + host + "/install/satucord-host-" + Config.Version + "-win.tar.gz";
        string tmp = Path.Combine(Path.GetTempPath(), "satucord-" + Config.Version + ".tar.gz");

        report(0, "Downloading...");
        var req = (HttpWebRequest)WebRequest.Create(url);
        req.UserAgent = "SatucordSetup/" + Config.Version;
        using (var resp = req.GetResponse())
        using (var src = resp.GetResponseStream())
        using (var dst = File.Create(tmp))
        {
            long total = resp.ContentLength, done = 0;
            var buf = new byte[1 << 16];
            int n, last = -1;
            while ((n = src.Read(buf, 0, buf.Length)) > 0)
            {
                dst.Write(buf, 0, n);
                done += n;
                int pct = total > 0 ? (int)(done * 80 / total) : 0;
                if (pct != last) { last = pct; report(pct, string.Format("Downloading... {0:0.0} / {1:0.0} MB", done / 1048576.0, total / 1048576.0)); }
            }
        }

        report(80, "Checking download...");
        string got;
        using (var f = File.OpenRead(tmp)) got = BitConverter.ToString(SHA256.Create().ComputeHash(f)).Replace("-", "").ToLowerInvariant();
        if (got != Config.PackageSha256) { File.Delete(tmp); throw new Exception("The download didn't match the expected checksum, so nothing was installed.\n(got " + got + ")"); }

        report(85, "Unpacking...");
        StopRunning();
        if (Directory.Exists(AppDir)) Directory.Delete(AppDir, true);
        Directory.CreateDirectory(Root);
        string dbPath = Path.Combine(Root, "installer.db");
        if (File.Exists(dbPath)) File.Delete(dbPath); // fresh state: updater re-fetches modules
        Tar.ExtractGz(tmp, Root);
        File.Delete(tmp);

        report(93, "Setting up...");
        WriteSettings(host);
        // keep a copy of this setup for uninstalling from Settings > Apps
        string self = Assembly.GetExecutingAssembly().Location;
        string setupCopy = Path.Combine(Root, "SatucordSetup.exe");
        if (!string.Equals(self, setupCopy, StringComparison.OrdinalIgnoreCase)) File.Copy(self, setupCopy, true);
        string ico = Path.Combine(AppDir, "app.ico");
        MakeShortcut(MenuLnk, ico);
        MakeShortcut(DeskLnk, ico);
        using (var k = Registry.CurrentUser.CreateSubKey(UninstKey))
        {
            k.SetValue("DisplayName", "Satucord");
            k.SetValue("DisplayVersion", Config.Version);
            k.SetValue("Publisher", "satu");
            k.SetValue("DisplayIcon", ico);
            k.SetValue("InstallLocation", Root);
            k.SetValue("UninstallString", "\"" + setupCopy + "\" --uninstall");
            k.SetValue("NoModify", 1, RegistryValueKind.DWord);
            k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            k.SetValue("EstimatedSize", 190000, RegistryValueKind.DWord);
        }
        report(100, "Installed.");
    }

    static void WriteSettings(string host)
    {
        Directory.CreateDirectory(DataDir);
        string path = Path.Combine(DataDir, "settings.json");
        var js = new JavaScriptSerializer();
        Dictionary<string, object> s = null;
        try { if (File.Exists(path)) s = js.Deserialize<Dictionary<string, object>>(File.ReadAllText(path)); } catch { }
        if (s == null) s = new Dictionary<string, object>();
        s["WEBAPP_ENDPOINT"] = "https://" + host;
        s["NEW_UPDATE_ENDPOINT"] = "https://" + host + "/updates/";
        s["SKIP_HOST_UPDATE"] = true;
        if (!s.ContainsKey("BACKGROUND_COLOR")) s["BACKGROUND_COLOR"] = "#202225";
        File.WriteAllText(path, js.Serialize(s), new UTF8Encoding(false));
    }

    static void MakeShortcut(string lnk, string ico)
    {
        Type t = Type.GetTypeFromProgID("WScript.Shell");
        object shell = Activator.CreateInstance(t);
        object sc = t.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnk });
        Type st = sc.GetType();
        st.InvokeMember("TargetPath", BindingFlags.SetProperty, null, sc, new object[] { Exe });
        st.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, sc, new object[] { AppDir });
        st.InvokeMember("IconLocation", BindingFlags.SetProperty, null, sc, new object[] { ico });
        st.InvokeMember("Description", BindingFlags.SetProperty, null, sc, new object[] { "Satucord" });
        st.InvokeMember("Save", BindingFlags.InvokeMethod, null, sc, null);
    }

    public static void Uninstall()
    {
        StopRunning();
        foreach (var f in new[] { MenuLnk, DeskLnk }) try { File.Delete(f); } catch { }
        try { Registry.CurrentUser.DeleteSubKeyTree(UninstKey); } catch { }
        foreach (var d in Directory.GetDirectories(Root)) try { Directory.Delete(d, true); } catch { }
        foreach (var f in Directory.GetFiles(Root)) try { File.Delete(f); } catch { }
        // the running setup copy can't delete itself: let cmd remove the folder once we exit
        Process.Start(new ProcessStartInfo("cmd.exe", "/c ping -n 3 127.0.0.1 >nul & rmdir /s /q \"" + Root + "\"")
        { CreateNoWindow = true, UseShellExecute = false });
    }

    public static void Launch() { Process.Start(new ProcessStartInfo(Exe) { WorkingDirectory = AppDir }); }
}

// Minimal tar.gz reader (ustar + pax/gnu long names), enough for our own package.
static class Tar
{
    public static void ExtractGz(string file, string dest)
    {
        string root = Path.GetFullPath(dest);
        using (var gz = new GZipStream(File.OpenRead(file), CompressionMode.Decompress))
        {
            var hdr = new byte[512];
            string longName = null;
            while (ReadFull(gz, hdr, 512) == 512)
            {
                if (hdr[0] == 0) break;
                string name = Str(hdr, 0, 100), prefix = Str(hdr, 345, 155);
                if (prefix.Length > 0) name = prefix + "/" + name;
                long size = Convert.ToInt64(Str(hdr, 124, 12).Trim().Length == 0 ? "0" : Str(hdr, 124, 12).Trim(), 8);
                char type = (char)hdr[156];
                byte[] data = null;
                long pad = (512 - (size % 512)) % 512;
                if (type == 'x' || type == 'L' || type == 'g') { data = new byte[size]; ReadFull(gz, data, (int)size); }
                if (type == 'L') longName = Encoding.UTF8.GetString(data).TrimEnd('\0');
                else if (type == 'x')
                {
                    foreach (var line in Encoding.UTF8.GetString(data).Split('\n'))
                    {
                        int sp = line.IndexOf(' '), eq = line.IndexOf('=');
                        if (sp > 0 && eq > sp && line.Substring(sp + 1, eq - sp - 1) == "path") longName = line.Substring(eq + 1);
                    }
                }
                else if (type != 'g')
                {
                    if (longName != null) { name = longName; longName = null; }
                    string target = Path.GetFullPath(Path.Combine(root, name.Replace('/', Path.DirectorySeparatorChar)));
                    if (!target.StartsWith(root, StringComparison.OrdinalIgnoreCase)) throw new Exception("bad path in package: " + name);
                    if (type == '5') Directory.CreateDirectory(target);
                    else if (type == '0' || type == '\0')
                    {
                        Directory.CreateDirectory(Path.GetDirectoryName(target));
                        using (var o = File.Create(target)) Copy(gz, o, size);
                        size = 0;
                    }
                }
                if (data == null && size > 0) Copy(gz, Stream.Null, size);
                if (pad > 0) Copy(gz, Stream.Null, pad);
            }
        }
    }

    static string Str(byte[] b, int off, int len)
    {
        int end = off; while (end < off + len && b[end] != 0) end++;
        return Encoding.UTF8.GetString(b, off, end - off);
    }

    static int ReadFull(Stream s, byte[] buf, int count)
    {
        int got = 0, n;
        while (got < count && (n = s.Read(buf, got, count - got)) > 0) got += n;
        return got;
    }

    static void Copy(Stream src, Stream dst, long count)
    {
        var buf = new byte[1 << 16];
        while (count > 0)
        {
            int n = src.Read(buf, 0, (int)Math.Min(buf.Length, count));
            if (n <= 0) throw new EndOfStreamException();
            dst.Write(buf, 0, n);
            count -= n;
        }
    }
}

class SetupForm : Form
{
    static readonly Color Bg = Color.FromArgb(30, 31, 34), Fg = Color.FromArgb(242, 243, 245),
        Muted = Color.FromArgb(148, 155, 164), Purple = Color.FromArgb(124, 58, 237), Track = Color.FromArgb(56, 58, 64);
    readonly string host;
    readonly Label status;
    readonly Panel bar, fill;
    readonly Button main, second;
    bool done;

    public SetupForm(string host)
    {
        this.host = host;
        Text = "Satucord Setup";
        Icon = Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        BackColor = Bg;
        ForeColor = Fg;
        Font = new Font("Segoe UI", 10f);
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(440, 300);

        var logo = new PictureBox { Image = new Icon(Icon, 96, 96).ToBitmap(), SizeMode = PictureBoxSizeMode.Zoom, Size = new Size(72, 72), Location = new Point(184, 28) };
        var title = new Label { Text = "Satucord", Font = new Font("Segoe UI Semibold", 17f), AutoSize = false, TextAlign = ContentAlignment.MiddleCenter, Bounds = new Rectangle(0, 108, 440, 36) };
        var sub = new Label { Text = "Desktop app for " + host, ForeColor = Muted, AutoSize = false, TextAlign = ContentAlignment.MiddleCenter, Bounds = new Rectangle(0, 144, 440, 22) };
        bar = new Panel { BackColor = Track, Bounds = new Rectangle(40, 188, 360, 6), Visible = false };
        fill = new Panel { BackColor = Purple, Bounds = new Rectangle(0, 0, 0, 6) };
        bar.Controls.Add(fill);
        status = new Label { ForeColor = Muted, AutoSize = false, TextAlign = ContentAlignment.MiddleCenter, Bounds = new Rectangle(20, 198, 400, 24), Font = new Font("Segoe UI", 9f) };
        main = MakeButton(Installer.Installed ? "Reinstall" : "Install", true);
        second = MakeButton("Uninstall", false);
        second.Visible = Installer.Installed;
        Layout2();
        main.Click += OnMain;
        second.Click += OnUninstall;
        Controls.AddRange(new Control[] { logo, title, sub, bar, status, main, second });
        if (Installer.Installed) status.Text = "Satucord is already installed.";
    }

    Button MakeButton(string text, bool primary)
    {
        var b = new Button { Text = text, FlatStyle = FlatStyle.Flat, Size = new Size(140, 38), Cursor = Cursors.Hand, Font = new Font("Segoe UI Semibold", 10f) };
        b.FlatAppearance.BorderSize = primary ? 0 : 1;
        b.FlatAppearance.BorderColor = Track;
        b.BackColor = primary ? Purple : Bg;
        b.ForeColor = Fg;
        b.FlatAppearance.MouseOverBackColor = primary ? Color.FromArgb(109, 40, 217) : Color.FromArgb(43, 45, 49);
        b.FlatAppearance.MouseDownBackColor = primary ? Color.FromArgb(91, 33, 182) : Color.FromArgb(53, 55, 60);
        return b;
    }

    void Layout2()
    {
        if (second.Visible) { main.Location = new Point(70, 238); second.Location = new Point(230, 238); }
        else main.Location = new Point(150, 238);
    }

    void Report(int pct, string text)
    {
        BeginInvoke((Action)(() => { fill.Width = bar.Width * pct / 100; status.Text = text; }));
    }

    void OnMain(object s, EventArgs e)
    {
        if (done) { Installer.Launch(); Close(); return; }
        main.Enabled = second.Enabled = false;
        second.Visible = false; Layout2();
        bar.Visible = true;
        var t = new Thread(() =>
        {
            try
            {
                Installer.Install(host, Report);
                BeginInvoke((Action)(() =>
                {
                    done = true;
                    status.Text = "Installed. It'll download a few parts the first time it opens.";
                    main.Text = "Open Satucord"; main.Enabled = true;
                }));
            }
            catch (Exception ex)
            {
                BeginInvoke((Action)(() =>
                {
                    bar.Visible = false;
                    status.Text = "Install failed.";
                    MessageBox.Show(this, ex.Message, "Satucord Setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    main.Text = "Try again"; main.Enabled = true;
                }));
            }
        });
        t.IsBackground = true;
        t.Start();
    }

    void OnUninstall(object s, EventArgs e)
    {
        if (MessageBox.Show(this, "Remove Satucord? Your login and settings stay in\n" + Installer.DataDir + "\nin case you reinstall.",
            "Satucord Setup", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
        Installer.Uninstall();
        MessageBox.Show(this, "Satucord was removed.", "Satucord Setup");
        Close();
    }
}

static class Program
{
    [STAThread]
    static void Main(string[] args)
    {
        string host = Config.HostName;
        bool uninstall = false;
        for (int i = 0; i < args.Length; i++)
        {
            if (args[i] == "--uninstall") uninstall = true;
            else if (args[i] == "--host" && i + 1 < args.Length) host = args[++i];
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        if (uninstall)
        {
            // running from inside the install folder: re-run from %TEMP% so the folder can go
            string self = Assembly.GetExecutingAssembly().Location;
            if (self.StartsWith(Installer.Root, StringComparison.OrdinalIgnoreCase))
            {
                string tmp = Path.Combine(Path.GetTempPath(), "SatucordUninstall.exe");
                File.Copy(self, tmp, true);
                Process.Start(tmp, "--uninstall");
                return;
            }
            if (MessageBox.Show("Remove Satucord? Your login and settings are kept.", "Satucord Setup",
                MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
            {
                Installer.Uninstall();
                MessageBox.Show("Satucord was removed.", "Satucord Setup");
            }
            return;
        }
        Application.Run(new SetupForm(host));
    }
}
