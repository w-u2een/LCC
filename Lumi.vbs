Set sh = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
root = fs.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = root
sh.Run """runtime\pythonw.exe"" -E -s -B ""welcome.py""", 1, False
