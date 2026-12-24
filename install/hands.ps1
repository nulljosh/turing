# Her hands in one Windows app, through UI Automation, which every Windows has. app/app_hands.py is the only caller, and the
# commands and answers are the same as gui/helpers/hands.swift on a Mac: list, press, focus, type, key, text.
param([string]$App, [string]$Do, [string]$A = "", [string]$B = "")
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Windows.Forms
# classic apps only say what their controls are through this library, and Windows does not always load it by itself
try {
  Add-Type -AssemblyName UIAutomationClientsideProviders
  [Windows.Automation.ClientSettings]::RegisterClientSideProviders([UIAutomationClientsideProviders.UIAutomationClientSideProviders]::ClientSideProviderDescriptionTable)
} catch { [Console]::Error.WriteLine("providers: $_") }
$raw = @{ Edit = "Edit"; RichEdit = "Edit"; RichEdit20W = "Edit"; RICHEDIT50W = "Edit"; RichEditD2DPT = "Edit"; Button = "Button"; ComboBox = "ComboBox" }
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr SendMessage(IntPtr h, int m, IntPtr w, System.Text.StringBuilder s); [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int n); [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n); [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();'
function No($why) { "NO $why"; exit 0 }
function Flat($s) { $t = ("$s" -replace '\s+', ' ').Trim(); if ($t.Length -gt 160) { $t.Substring(0, 160) } else { $t } }
# a password box, by what it says of itself or, in a classic app, by its window style (ES_PASSWORD)
function Secret($e) { $c = $e.Current; $c.IsPassword -or ($raw["$($c.ClassName)"] -eq "Edit" -and ([W.U]::GetWindowLong([IntPtr]$c.NativeWindowHandle, -16) -band 0x20)) }
$all = [Windows.Automation.TreeScope]
$any = [Windows.Automation.Condition]::TrueCondition
$want = $App.ToLower()
$win = $null
foreach ($w in [Windows.Automation.AutomationElement]::RootElement.FindAll($all::Children, $any)) {
  $p = Get-Process -Id $w.Current.ProcessId -ErrorAction SilentlyContinue
  if (-not $w.Current.Name) { continue }
  if ($p -and $p.ProcessName.ToLower() -eq ($want -replace ' ', '')) { $win = $w; break }   # the app itself before a window that only names it
  if (-not $win -and $w.Current.Name.ToLower().Contains($want)) { $win = $w }
}
if (-not $win) { No "closed" }
$kinds = @{ Button = "button"; SplitButton = "button"; MenuItem = "menu"; Hyperlink = "link"; CheckBox = "tick"; RadioButton = "tick"; Edit = "field"; Document = "field"; ComboBox = "button"; ListItem = "button"; TabItem = "button"; TreeItem = "button" }
$items = @()
if ($Do -in "list", "press", "focus") {
  foreach ($e in $win.FindAll($all::Descendants, $any)) {
    $c = $e.Current; $t = $c.ControlType.ProgrammaticName -replace '^ControlType\.', ''
    if (-not $kinds.ContainsKey($t) -and $raw.ContainsKey("$($c.ClassName)")) { $t = $raw["$($c.ClassName)"] }
    if ($kinds.ContainsKey($t) -and $c.IsEnabled) {
      $hint = if (Secret $e) { "password" } elseif ("$($c.Name) $($c.AutomationId)" -match 'search') { "search" } else { $t.ToLower() }
      $items += [pscustomobject]@{ E = $e; Kind = $kinds[$t]; Hint = $hint; Label = (Flat $c.Name) }
    }
  }
}
function Front {
  $h = [IntPtr]$win.Current.NativeWindowHandle
  [void][W.U]::ShowWindow($h, 9); [void][W.U]::SetForegroundWindow($h); Start-Sleep -Milliseconds 200
  if ([W.U]::GetForegroundWindow() -ne $h) { try { $win.SetFocus() } catch {}; Start-Sleep -Milliseconds 200 }
  if ([W.U]::GetForegroundWindow() -ne $h) { No "front" }   # never type into someone else's window
}
switch ($Do) {
  "list" { "HANDS"; $n = 0; foreach ($i in $items) { "$n`t$($i.Kind)`t$($i.Hint)`t$($i.Label)"; $n++ } }
  "text" {
    "HANDS"
    foreach ($e in $win.FindAll($all::Descendants, $any)) {
      $t = $e.Current.ControlType.ProgrammaticName; $p = $null
      if (Secret $e) { continue }
      if ($e.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern, [ref]$p)) { $p.DocumentRange.GetText(4000) }
      elseif ($raw["$($e.Current.ClassName)"] -eq "Edit") { $said = New-Object Text.StringBuilder 4001; [void][W.U]::SendMessage([IntPtr]$e.Current.NativeWindowHandle, 13, [IntPtr]4000, $said); "$said" }   # never $b: PowerShell reads it as the -B above
      elseif ($t -eq "ControlType.Text" -and $e.Current.Name) { $e.Current.Name }
    }
  }
  { $_ -in "press", "focus" } {
    $n = [int]$A; $hit = $null
    if ($n -lt $items.Count -and $items[$n].Label -eq $B) { $hit = $items[$n] } else { $hit = $items | Where-Object Label -eq $B | Select-Object -First 1 }
    if (-not $hit) { No "gone" }
    $p = $null
    if ($Do -eq "focus") { Front; try { $hit.E.SetFocus() } catch {} }   # a classic app gives its text box the keyboard by itself
    elseif ($hit.E.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern, [ref]$p)) { $p.Invoke() }
    elseif ($hit.E.TryGetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$p)) { $p.Expand() }
    elseif ($hit.E.TryGetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern, [ref]$p)) { $p.Select() }
    elseif ($hit.E.TryGetCurrentPattern([Windows.Automation.TogglePattern]::Pattern, [ref]$p)) { $p.Toggle() }
    else { No "press" }
    "OK"
  }
  "type" {
    Front
    $f = [Windows.Automation.AutomationElement]::FocusedElement
    if ($f -and (Secret $f)) { No "password" }
    [Windows.Forms.SendKeys]::SendWait(($A -replace '([+^%~(){}\[\]])', '{$1}'))
    "OK"
  }
  "key" {
    $codes = @{ return = "{ENTER}"; enter = "{ENTER}"; tab = "{TAB}"; escape = "{ESC}"; esc = "{ESC}"; space = " "; delete = "{BACKSPACE}"; backspace = "{BACKSPACE}"; up = "{UP}"; down = "{DOWN}"; left = "{LEFT}"; right = "{RIGHT}"; pageup = "{PGUP}"; pagedown = "{PGDN}"; home = "{HOME}"; end = "{END}" }
    if (-not $codes.ContainsKey($A)) { No "usage" }
    Front; [Windows.Forms.SendKeys]::SendWait($codes[$A]); "OK"
  }
  default { No "usage" }
}
