using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Windows.Forms;

internal static class Launcher {
    [STAThread]
    static void Main() {
        try {
            var assembly = Assembly.GetExecutingAssembly();
            string digest;
            using (var input = assembly.GetManifestResourceStream("bundle.zip"))
            using (var sha = SHA256.Create()) {
                if (input == null) throw new Exception("Missing application bundle");
                digest = BitConverter.ToString(sha.ComputeHash(input)).Replace("-", "").Substring(0, 16).ToLowerInvariant();
            }
            string baseDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "CampusWifiAssistant", "runtime");
            string dest = Path.Combine(baseDir, digest);
            string exe = Path.Combine(dest, "pythonw.exe");
            string app = Path.Combine(dest, "app.py");
            Directory.CreateDirectory(baseDir);
            if (!File.Exists(exe) || !File.Exists(app)) {
                string tmp = Path.Combine(baseDir, ".unpack-" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(tmp);
                try {
                    using (var input = assembly.GetManifestResourceStream("bundle.zip"))
                    using (var zip = new ZipArchive(input, ZipArchiveMode.Read)) {
                        zip.ExtractToDirectory(tmp);
                    }
                    try { Directory.Move(tmp, dest); }
                    catch (IOException) { if (!Directory.Exists(dest)) throw; }
                } finally {
                    if (Directory.Exists(tmp)) Directory.Delete(tmp, true);
                }
            }
            if (!File.Exists(exe) || !File.Exists(app)) throw new Exception("The application runtime is incomplete.");
            var start = new ProcessStartInfo();
            start.FileName = exe;
            start.Arguments = "-S \"" + app + "\"";
            start.WorkingDirectory = dest;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.EnvironmentVariables["PYTHONHOME"] = dest;
            start.EnvironmentVariables.Remove("PYTHONPATH");
            start.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
            start.EnvironmentVariables["TCL_LIBRARY"] = Path.Combine(dest, "tcl", "tcl8.6");
            start.EnvironmentVariables["TK_LIBRARY"] = Path.Combine(dest, "tcl", "tk8.6");
            start.EnvironmentVariables["PATH"] = Path.Combine(dest, "DLLs") + ";" + Path.Combine(dest, "Library", "bin") + ";" + start.EnvironmentVariables["PATH"];
            Process.Start(start);
        } catch (Exception e) {
            MessageBox.Show("无法启动校园网助手：" + e.Message, "校园网助手", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
