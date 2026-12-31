using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
class Launcher {
    [STAThread]
    static void Main() {
        var root=AppDomain.CurrentDomain.BaseDirectory;
        var exe=Path.Combine(root,@"runtime\pythonw.exe");
        var script=Path.Combine(root,System.Reflection.Assembly.GetExecutingAssembly().GetName().Name=="Dashboard" ? @"agent-orchestrator\dashboard\server.py" : "welcome.py");
        try {
            if(!File.Exists(script)||!File.Exists(exe)) throw new IOException("请先完整解压 Lumi 压缩包。");
            Process.Start(new ProcessStartInfo(exe,"-E -s -X utf8 -B \""+script+"\" show") {
                WorkingDirectory=root,UseShellExecute=false
            });
        } catch(Exception e) {MessageBox.Show(e.Message,"Lumi");}
    }
}