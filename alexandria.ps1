$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:PYTHONPATH = "$root\src;$env:PYTHONPATH"
python -m alexandria_harness @args
