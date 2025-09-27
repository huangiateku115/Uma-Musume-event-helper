Set fso = CreateObject("Scripting.FileSystemObject")
Set WshShell = CreateObject("WScript.Shell")

currentPath = fso.GetParentFolderName(WScript.ScriptFullName)

WshShell.Run "pythonw """ & currentPath & "\uma_musume_sp.pyw""", 0
