$env:NODE_PATH = "C:\Users\arahe\AppData\Roaming\npm\node_modules;$env:NODE_PATH"
$env:ALEXANDRIA_DAEMON_URL = "http://127.0.0.1:8795"
$env:ALEXANDRIA_CORE_URL = "http://127.0.0.1:8767"

node $PSScriptRoot/src/index.js @args
