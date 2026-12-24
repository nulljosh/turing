# Samantha on Windows: one command in PowerShell.
#   irm https://raw.githubusercontent.com/nulljosh/turing/main/install/install.ps1 | iex
# Puts her in ~\samantha, builds a Python env, downloads her tool picker (the size that fits this computer) and starts chat.
# The parts that drive your screen and apps stay on the Mac; chat, her tool picker and the portable tools run here.
$ErrorActionPreference = "Stop"
$Dir = if ($env:SAMANTHA_DIR) { $env:SAMANTHA_DIR } else { Join-Path $HOME "samantha" }
# her picker comes in three sizes, chosen by this computer's memory like install.sh does
$Mem = if ($env:SAMANTHA_MEMORY_MB) { [int]$env:SAMANTHA_MEMORY_MB } else { [int]((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1MB) }
$Size = if ($Mem -lt 1800) { "-small" } elseif ($Mem -lt 3500) { "" } else { "-1.5b" }
$Gguf = "https://github.com/nulljosh/turing/releases/download/portable/samantha-hands$Size.gguf"
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Write-Host "Samantha needs Python. Install it from python.org, then run this again."; exit 1 }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Write-Host "Samantha needs git. Install it from git-scm.com, then run this again."; exit 1 }
if (Test-Path (Join-Path $Dir ".git")) { git -C $Dir pull -q } else { git clone -q --depth 1 https://github.com/nulljosh/turing $Dir }
Set-Location $Dir
python -m venv .venv
$Py = Join-Path $Dir ".venv\Scripts\python.exe"
& $Py -m pip install -q --upgrade pip
& $Py -m pip install -q llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
New-Item -ItemType Directory -Force models | Out-Null
$Model = Join-Path $Dir "models\samantha-hands.gguf"
$From = Join-Path $Dir "models\hands.from"
$Have = if ((Test-Path $Model) -and (Test-Path $From)) { (Get-Content $From -Raw).Trim() } else { "" }
if ($Have -ne $Gguf) {
  # a download that breaks off never counts as the model, and one from before is kept until the right size is here
  $ProgressPreference = "SilentlyContinue"   # the progress bar makes a big download many times slower
  Write-Host "Downloading her model, up to 860 MB."
  try { Invoke-WebRequest $Gguf -OutFile "$Model.part" -UseBasicParsing; Move-Item -Force "$Model.part" $Model; Set-Content $From $Gguf }
  catch { if (-not (Test-Path $Model)) { throw } }
}
Write-Host "Ready. Starting Samantha. Run it again any time: $Py app\chat.py"
& $Py app\chat.py
