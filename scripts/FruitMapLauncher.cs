using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

// Local Windows launcher. The Python environment, assets and database stay in the project.
internal static class Program
{
    internal static readonly string Root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar);
    internal static readonly string Runtime = Path.Combine(Root, ".runtime");
    internal static readonly object LogLock = new object();

    [STAThread]
    private static int Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        bool smoke = Array.IndexOf(args, "--smoke-test") >= 0;
        bool noBrowser = Array.IndexOf(args, "--no-browser") >= 0;
        try
        {
            Directory.CreateDirectory(Runtime);
            if (smoke) return SmokeTest();
            string id;
            using (var hash = SHA256.Create())
                id = BitConverter.ToString(hash.ComputeHash(Encoding.UTF8.GetBytes(Root.ToUpperInvariant()))).Replace("-", "").Substring(0, 24);
            bool first;
            using (var mutex = new Mutex(true, "Local\\FruitMap-" + id, out first))
            using (var signal = new EventWaitHandle(false, EventResetMode.AutoReset, "Local\\FruitMap-Open-" + id))
            {
                if (!first) { signal.Set(); return 0; }
                try { Application.Run(new TrayLauncher(signal, noBrowser)); }
                finally { mutex.ReleaseMutex(); }
            }
            return 0;
        }
        catch (Exception ex)
        {
            Log(ex.ToString());
            if (!smoke) MessageBox.Show("无法启动水果地图。\n" + ex.Message, "水果地图", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    internal static void Log(string message)
    {
        try { lock (LogLock) File.AppendAllText(Path.Combine(Runtime, "launcher.log"), DateTime.Now.ToString("s") + " " + message + Environment.NewLine, Encoding.UTF8); }
        catch { /* Failure to write a diagnostic must not prevent cleanup. */ }
    }

    private static int SmokeTest()
    {
        bool fallback = false, ready = false, stopped = false;
        string error = "";
        var blocker = new TcpListener(IPAddress.Loopback, 0);
        var server = new LocalServer();
        try
        {
            blocker.Start();
            int occupied = ((IPEndPoint)blocker.LocalEndpoint).Port;
            server.Start(occupied);
            fallback = server.Port != occupied;
            ready = server.Ready();
        }
        catch (Exception ex) { error = ex.Message; Log(ex.ToString()); }
        finally { server.Dispose(); blocker.Stop(); stopped = server.Stopped; }
        string json = "{\"ready\":" + ready.ToString().ToLowerInvariant() + ",\"occupied_port_fallback\":" + fallback.ToString().ToLowerInvariant() + ",\"owned_process_stopped\":" + stopped.ToString().ToLowerInvariant() + ",\"error\":\"" + error.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", "").Replace("\n", " ") + "\"}";
        File.WriteAllText(Path.Combine(Runtime, "launcher-selftest.json"), json, Encoding.UTF8);
        return ready && fallback && stopped ? 0 : 1;
    }
}

internal sealed class LocalServer : IDisposable
{
    private Process process;
    private ProcessJob job;
    private volatile bool disposed;
    internal int Port { get; private set; }
    internal string Url { get { return "http://127.0.0.1:" + Port; } }
    internal bool Stopped
    {
        get { try { return process == null || process.HasExited; } catch (InvalidOperationException) { return true; } }
    }

    internal void Start(int preferredPort)
    {
        string python = Path.Combine(Program.Root, ".venv", "Scripts", "python.exe");
        if (!File.Exists(python)) throw new InvalidOperationException("找不到项目运行环境。请保留 exe 与 .venv 文件夹在同一目录。");
        if (!File.Exists(Path.Combine(Program.Root, "frontend", "dist", "index.html")))
            throw new InvalidOperationException("找不到已构建的页面。请先完成前端构建，详见本地启动说明。");
        if (!File.Exists(Path.Combine(Program.Root, "backend", "app", "main.py")))
            throw new InvalidOperationException("找不到后端程序。请在完整的 FruitMap 文件夹内运行。");
        // Never attach to, or terminate, a server owned by another process or project.
        Port = FindPort(preferredPort);
        var info = new ProcessStartInfo(python, "-m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port " + Port);
        info.WorkingDirectory = Program.Root;
        info.UseShellExecute = false;
        info.CreateNoWindow = true;
        info.WindowStyle = ProcessWindowStyle.Hidden;
        info.RedirectStandardError = true;
        info.RedirectStandardOutput = true;
        info.StandardErrorEncoding = Encoding.UTF8;
        info.StandardOutputEncoding = Encoding.UTF8;
        info.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        info.EnvironmentVariables["PYTHONUNBUFFERED"] = "1";
        // The explicitly requested local EXE opens directly, with no web login.
        info.EnvironmentVariables["PRIVATE_MODE"] = "false";
        process = new Process { StartInfo = info };
        process.OutputDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) Program.Log(e.Data); };
        process.ErrorDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) Program.Log(e.Data); };
        lock (this)
        {
            if (disposed) throw new OperationCanceledException();
            process.Start();
            job = new ProcessJob(process);
        }
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();
        Program.Log("Starting local server on " + Url);
        for (int i = 0; i < 120; i++)
        {
            if (disposed) throw new OperationCanceledException();
            if (process.HasExited) throw new InvalidOperationException("服务未能启动。可点击“查看日志”了解原因，再点击“重试启动”。");
            if (Ready()) return;
            Thread.Sleep(250);
        }
        throw new TimeoutException("启动等待超时。可查看日志后重试。");
    }

    private static int FindPort(int preferred)
    {
        for (int i = 0; i < 20; i++)
        {
            int candidate = preferred + i;
            if (candidate > 65535) break;
            var probe = new TcpListener(IPAddress.Loopback, candidate);
            try { probe.Start(); return candidate; }
            catch (SocketException) { }
            finally { probe.Stop(); }
        }
        var automatic = new TcpListener(IPAddress.Loopback, 0);
        try { automatic.Start(); return ((IPEndPoint)automatic.LocalEndpoint).Port; }
        finally { automatic.Stop(); }
    }

    internal bool Ready()
    {
        if (Port == 0) return false;
        try
        {
            string health = Get("/api/health");
            string page = Get("/");
            return health.Contains("\"status\":\"ok\"") && page.Contains("<div id=\"root\"");
        }
        catch (WebException) { return false; }
        catch (IOException) { return false; }
    }

    private string Get(string path)
    {
        var request = (HttpWebRequest)WebRequest.Create(Url + path);
        request.Timeout = 500;
        request.ReadWriteTimeout = 500;
        request.Proxy = null;
        using (var response = request.GetResponse())
        using (var reader = new StreamReader(response.GetResponseStream())) return reader.ReadToEnd();
    }

    public void Dispose()
    {
        lock (this)
        {
            disposed = true;
            if (process != null)
            {
                try
                {
                    if (!process.HasExited) { process.Kill(); process.WaitForExit(5000); }
                }
                catch (InvalidOperationException) { }
                Program.Log("Local server stopped.");
            }
            if (job != null) { job.Dispose(); job = null; }
        }
    }
}

// Windows closes this handle even if the launcher is terminated unexpectedly.
// KILL_ON_JOB_CLOSE prevents a hidden Python service being left behind.
internal sealed class ProcessJob : IDisposable
{
    private IntPtr handle;
    [StructLayout(LayoutKind.Sequential)]
    private struct BasicLimits
    {
        public long PerProcessTime, PerJobTime;
        public uint Flags;
        public UIntPtr MinimumWorkingSet, MaximumWorkingSet;
        public uint ActiveProcessLimit;
        public UIntPtr Affinity;
        public uint PriorityClass, SchedulingClass;
    }
    [StructLayout(LayoutKind.Sequential)]
    private struct IoCounters { public ulong A, B, C, D, E, F; }
    [StructLayout(LayoutKind.Sequential)]
    private struct ExtendedLimits
    {
        public BasicLimits Basic;
        public IoCounters Io;
        public UIntPtr ProcessMemory, JobMemory, PeakProcessMemory, PeakJobMemory;
    }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr CreateJobObject(IntPtr security, string name);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool SetInformationJobObject(IntPtr job, int type, IntPtr info, uint size);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
    [DllImport("kernel32.dll")]
    private static extern bool CloseHandle(IntPtr handle);

    internal ProcessJob(Process process)
    {
        handle = CreateJobObject(IntPtr.Zero, null);
        if (handle == IntPtr.Zero) throw new InvalidOperationException("无法建立本地服务退出保护。");
        var limits = new ExtendedLimits();
        limits.Basic.Flags = 0x2000;
        int size = Marshal.SizeOf(limits);
        IntPtr memory = Marshal.AllocHGlobal(size);
        try
        {
            Marshal.StructureToPtr(limits, memory, false);
            if (!SetInformationJobObject(handle, 9, memory, (uint)size) || !AssignProcessToJobObject(handle, process.Handle))
            {
                int error = Marshal.GetLastWin32Error();
                Dispose();
                throw new InvalidOperationException("无法建立服务退出保护（Windows " + error + "）。请查看日志。");
            }
        }
        finally { Marshal.FreeHGlobal(memory); }
    }
    public void Dispose() { if (handle != IntPtr.Zero) { CloseHandle(handle); handle = IntPtr.Zero; } }
}

internal sealed class TrayLauncher : ApplicationContext
{
    private readonly EventWaitHandle signal;
    private readonly bool noBrowser;
    private readonly NotifyIcon tray;
    private readonly System.Windows.Forms.Timer timer;
    private readonly Control dispatcher;
    private readonly ToolStripMenuItem open;
    private readonly ToolStripMenuItem retry;
    private LocalServer server;
    private bool starting, closing, pendingStart = true;

    internal TrayLauncher(EventWaitHandle signal, bool noBrowser)
    {
        this.signal = signal; this.noBrowser = noBrowser;
        dispatcher = new Control();
        var handle = dispatcher.Handle;
        SynchronizationContext.SetSynchronizationContext(new WindowsFormsSynchronizationContext());
        var menu = new ContextMenuStrip();
        open = new ToolStripMenuItem("打开水果地图");
        open.Enabled = false;
        open.Click += delegate { OpenPage(); };
        retry = new ToolStripMenuItem("重新启动");
        retry.Click += delegate { StartServer(); };
        var logs = new ToolStripMenuItem("查看日志");
        logs.Click += delegate
        {
            Program.Log("Log opened.");
            Process.Start(new ProcessStartInfo("notepad.exe", "\"" + Path.Combine(Program.Runtime, "launcher.log") + "\"") { UseShellExecute = true });
        };
        var exit = new ToolStripMenuItem("退出水果地图");
        exit.Click += delegate { ExitThread(); };
        menu.Items.AddRange(new ToolStripItem[] { open, retry, logs, new ToolStripSeparator(), exit });
        tray = new NotifyIcon { Icon = SystemIcons.Application, Text = "水果地图 · 正在启动", ContextMenuStrip = menu, Visible = true };
        tray.DoubleClick += delegate { OpenPage(); };
        timer = new System.Windows.Forms.Timer { Interval = 400 };
        timer.Tick += delegate
        {
            if (pendingStart) { pendingStart = false; StartServer(); }
            if (signal.WaitOne(0) && open.Enabled && !noBrowser) OpenPage();
            if (!starting && open.Enabled && server != null && server.Stopped)
            {
                open.Enabled = false;
                tray.Text = "水果地图 · 服务已停止";
                tray.ShowBalloonTip(5000, "水果地图已停止", "右键托盘图标可重新启动或查看日志。", ToolTipIcon.Warning);
            }
        };
        timer.Start();
    }

    private async void StartServer()
    {
        if (starting) return;
        starting = true; open.Enabled = false;
        tray.Text = "水果地图 · 正在启动";
        if (server != null) server.Dispose();
        var current = new LocalServer(); server = current;
        try
        {
            await Task.Run(delegate { current.Start(8018); });
            if (closing) return;
            open.Enabled = true;
            tray.Text = "水果地图 · 已就绪";
            Program.Log("Tray ready. No startup window. Direct local access.");
            if (!noBrowser) OpenPage();
        }
        catch (Exception ex)
        {
            current.Dispose(); Program.Log(ex.ToString());
            if (!closing)
            {
                tray.Text = "水果地图 · 启动失败";
                tray.ShowBalloonTip(8000, "水果地图未能启动", ex.Message + " 右键图标可重试或查看日志。", ToolTipIcon.Error);
            }
        }
        finally { starting = false; }
    }

    private void OpenPage()
    {
        try { if (server != null && open.Enabled) Process.Start(new ProcessStartInfo(server.Url) { UseShellExecute = true }); }
        catch (Exception ex)
        {
            Program.Log(ex.ToString());
            tray.ShowBalloonTip(8000, "浏览器未能打开", "请手动打开 " + server.Url, ToolTipIcon.Warning);
        }
    }

    protected override void ExitThreadCore()
    {
        closing = true; timer.Stop();
        if (server != null) server.Dispose();
        tray.Visible = false; tray.Dispose(); timer.Dispose(); dispatcher.Dispose();
        base.ExitThreadCore();
    }
}
