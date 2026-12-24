$lines = @(
    "11:2|sim_region_11_2.json|8500|out_region_11_2",
    "11:2_v2|sim_region_11_2.json|8500|out_region_11_2_v2",
    "11:51|sim_region_11_51.json|74000|out_region_11_51",
    "11:55|sim_region_11_55.json|79000|out_region_11_55",
    "11:59|sim_region_11_59.json|86000|out_region_11_59",
    "11:59_v2|sim_region_11_59.json|86000|out_region_11_59_v2",
    "11:60|sim_region_11_60.json|70000|out_region_11_60",
    "11:62|sim_region_11_62.json|91000|out_region_11_62",
    "11:63|sim_region_11_63.json|96500|out_region_11_63",
    "11:64|sim_region_11_64.json|102000|out_region_11_64",
    "11:69|sim_region_11_69.json|77000|out_region_11_69",
    "11:70|sim_region_11_70.json|291500|out_region_11_70",
    "11:75|sim_region_11_75.json|79000|out_region_11_75",
    "12:5|sim_region_12_5.json|93500|out_region_12_5",
    "12:6|sim_region_12_6.json|97000|out_region_12_6",
    "12:8|sim_region_12_8.json|114000|out_region_12_8",
    "12:9|sim_region_12_9.json|102500|out_region_12_9",
    "12:10|sim_region_12_10.json|106500|out_region_12_10",
    "12:11|sim_region_12_11.json|120000|out_region_12_11",
    "12:12|sim_region_12_12.json|107000|out_region_12_12"
)

foreach ($line in $lines) {
    $parts = $line -split '\|'
    $r = $parts[0]; $sim = $parts[1]; $cr = $parts[2]; $dir = $parts[3]
    New-Item -ItemType Directory -Path "sim_port/rules/$dir" -Force | Out-Null
    Write-Output "=== Running $r ($sim, CR=$cr) -> $dir ==="
    node sim_port/rules/tier_list.mjs --classes Fashi,Doushi,Shushi --simdata $sim --quick --out $dir --cr $cr --level 45 2>&1 | Select-Object -Last 1
    Write-Output "Done: $r"
}

Write-Output "ALL REGIONS DONE"
