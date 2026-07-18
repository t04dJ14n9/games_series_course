$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Path "copied" -Force | Out-Null
0..99 | ForEach-Object {
    $name = "file{0:D2}.txt" -f $_
    Set-Content -Path $name -Value $name -Encoding utf8
    Copy-Item -Path $name -Destination "copied/$name" -Force
}
