
import os
import sys
import json
import base64
import html
import subprocess
import webbrowser
from datetime import datetime
from pathlib import Path


# ==================================================
# POWERSHELL HARDWARE COLLECTION
# ==================================================

POWERSHELL_SCRIPT = r'''
$ErrorActionPreference = "Stop"

$Sections = @()

function Add-Section {
    param(
        [string]$Title,
        [scriptblock]$Query
    )

    try {
        $Items = @(& $Query)

        if ($Items.Count -eq 0) {
            $Items = @(
                [PSCustomObject]@{
                    Information = "Information unavailable."
                }
            )
        }

        $script:Sections += [PSCustomObject]@{
            Title = $Title
            Rows  = $Items
        }
    }
    catch {
        $script:Sections += [PSCustomObject]@{
            Title = $Title
            Rows  = @(
                [PSCustomObject]@{
                    Error = $_.Exception.Message
                }
            )
        }
    }
}


# 1. LAPTOP MANUFACTURER AND MODEL

Add-Section "LAPTOP MANUFACTURER AND MODEL" {
    Get-CimInstance Win32_ComputerSystem |
    Select-Object Manufacturer, Model, Name, SystemType,
        SystemFamily, SystemSKUNumber, PCSystemType,
        NumberOfProcessors, NumberOfLogicalProcessors,
        TotalPhysicalMemory
}


# 2. SYSTEM IDENTITY

Add-Section "SYSTEM IDENTITY" {
    Get-CimInstance Win32_ComputerSystemProduct |
    Select-Object Vendor, Name, Version,
        IdentifyingNumber, UUID
}


# 3. PROCESSOR INFORMATION

Add-Section "PROCESSOR INFORMATION" {
    Get-CimInstance Win32_Processor |
    Select-Object Name, Manufacturer, ProcessorId,
        NumberOfCores, NumberOfLogicalProcessors,
        MaxClockSpeed, CurrentClockSpeed, L2CacheSize,
        L3CacheSize, AddressWidth, DataWidth
}


# 4. PHYSICAL MEMORY MODULES

Add-Section "INSTALLED PHYSICAL MEMORY MODULES" {
    Get-CimInstance Win32_PhysicalMemory |
    Select-Object DeviceLocator, BankLabel,
        Manufacturer, PartNumber, Capacity,
        Speed, ConfiguredClockSpeed, MemoryType,
        SMBIOSMemoryType, FormFactor
}


# 5. MEMORY SUMMARY

Add-Section "MEMORY SUMMARY" {
    $OS = Get-CimInstance Win32_OperatingSystem
    $CS = Get-CimInstance Win32_ComputerSystem

    [PSCustomObject]@{
        InstalledRAM_GB = [math]::Round(
            $CS.TotalPhysicalMemory / 1GB, 2
        )

        TotalVisibleRAM_GB = [math]::Round(
            $OS.TotalVisibleMemorySize / 1MB, 2
        )

        AvailableRAM_GB = [math]::Round(
            $OS.FreePhysicalMemory / 1MB, 2
        )

        UsedRAM_GB = [math]::Round(
            ($OS.TotalVisibleMemorySize -
            $OS.FreePhysicalMemory) / 1MB, 2
        )
    }
}


# 6. MOTHERBOARD

Add-Section "MOTHERBOARD INFORMATION" {
    Get-CimInstance Win32_BaseBoard |
    Select-Object Manufacturer, Product,
        Version, SerialNumber
}


# 7. BIOS

Add-Section "BIOS INFORMATION" {
    Get-CimInstance Win32_BIOS |
    Select-Object Manufacturer, Name,
        SMBIOSBIOSVersion, Version, ReleaseDate,
        SerialNumber
}


# 8. GRAPHICS

Add-Section "GRAPHICS AND DISPLAY ADAPTERS" {
    Get-CimInstance Win32_VideoController |
    Select-Object Name, VideoProcessor,
        DriverVersion, VideoModeDescription,
        CurrentHorizontalResolution,
        CurrentVerticalResolution,
        CurrentRefreshRate, AdapterRAM
}


# 9. WINDOWS

Add-Section "WINDOWS INFORMATION" {
    Get-CimInstance Win32_OperatingSystem |
    Select-Object Caption, Version, BuildNumber,
        OSArchitecture, InstallDate, LastBootUpTime,
        WindowsDirectory, SystemDrive
}


# 10. PHYSICAL DISKS

Add-Section "PHYSICAL DISKS" {
    Get-CimInstance Win32_DiskDrive |
    Select-Object Model, Manufacturer, InterfaceType,
        MediaType, Size, SerialNumber, Status
}


# 11. STORAGE PARTITIONS

Add-Section "STORAGE PARTITIONS AND FREE SPACE" {
    Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" |
    Select-Object DeviceID, VolumeName, FileSystem,
        @{N="TotalGB";E={
            [math]::Round($_.Size / 1GB, 2)
        }},
        @{N="FreeGB";E={
            [math]::Round($_.FreeSpace / 1GB, 2)
        }}
}


# 12. BATTERY

Add-Section "BATTERY INFORMATION" {
    Get-CimInstance Win32_Battery |
    Select-Object Name, Manufacturer,
        BatteryStatus, EstimatedChargeRemaining,
        DesignVoltage, Status
}


# 13. NETWORK ADAPTERS

Add-Section "NETWORK ADAPTERS" {
    Get-CimInstance Win32_NetworkAdapter |
    Where-Object {$_.PhysicalAdapter -eq $true} |
    Select-Object Name, Manufacturer,
        MACAddress, Speed, NetEnabled
}


# 14. SYSTEM ENVIRONMENT

Add-Section "SYSTEM ARCHITECTURE AND ENVIRONMENT" {
    [PSCustomObject]@{
        ComputerName = $env:COMPUTERNAME
        ProcessorArchitecture = $env:PROCESSOR_ARCHITECTURE
        ProcessorIdentifier = $env:PROCESSOR_IDENTIFIER
        NumberOfProcessors = $env:NUMBER_OF_PROCESSORS
        PowerShellVersion = $PSVersionTable.PSVersion.ToString()
    }
}


# OUTPUT JSON FOR PYTHON

ConvertTo-Json -InputObject $Sections -Depth 8 -Compress
'''


# ==================================================
# EXECUTE POWERSHELL
# ==================================================

def collect_system_information():

    if sys.platform != "win32":
        raise RuntimeError("This application requires Windows.")

    encoded_script = base64.b64encode(
        POWERSHELL_SCRIPT.encode("utf-16le")
    ).decode("ascii")

    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-EncodedCommand",
            encoded_script
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr or "PowerShell execution failed."
        )

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"Unable to parse PowerShell JSON output: {error}"
        ) from error


# ==================================================
# HTML TABLE GENERATOR
# ==================================================

def format_value(value):

    if value is None:
        return "N/A"

    if isinstance(value, bool):
        return "Yes" if value else "No"

    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)

    return str(value)


def generate_table(rows):

    if not rows:
        return "<p>Information unavailable.</p>"

    # Collect all available property names.
    columns = []

    for row in rows:
        if isinstance(row, dict):
            for key in row:
                if key not in columns:
                    columns.append(key)

    if not columns:
        return "<p>No information available.</p>"

    table = ['<div class="table-container">']
    table.append('<table>')
    table.append('<thead><tr>')

    for column in columns:
        table.append(
            f"<th>{html.escape(str(column))}</th>"
        )

    table.append("</tr></thead>")
    table.append("<tbody>")

    for row in rows:
        table.append("<tr>")

        for column in columns:
            value = format_value(row.get(column, "N/A"))

            table.append(
                f"<td>{html.escape(value)}</td>"
            )

        table.append("</tr>")

    table.append("</tbody></table></div>")

    return "".join(table)


# ==================================================
# GENERATE HTML REPORT
# ==================================================

def generate_html_report(sections):

    generated = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    sections_html = ""

    for index, section in enumerate(sections, start=1):

        title = html.escape(section.get("Title", "SYSTEM INFORMATION"))

        rows = section.get("Rows", [])

        sections_html += f"""
        <section class="report-section">
            <div class="section-heading">
                <span class="section-number">{index:02}</span>
                <h2>{title}</h2>
            </div>

            {generate_table(rows)}
        </section>
        """

    return f"""<!DOCTYPE html>
<html lang="en">

<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>Laptop Diagnostics Report</title>

<style>

:root {{
    --background: #f3f6fa;
    --surface: #ffffff;
    --primary: #142d4e;
    --accent: #16a085;
    --text: #263445;
    --muted: #718096;
    --border: #e2e8f0;
}}

* {{
    box-sizing: border-box;
}}

body {{
    margin: 0;
    padding: 30px 20px;
    font-family: Arial, Helvetica, sans-serif;
    background: var(--background);
    color: var(--text);
}}

.container {{
    max-width: 1200px;
    margin: auto;
}}

.header {{
    background: var(--primary);
    color: white;
    padding: 35px;
    border-radius: 12px;
    margin-bottom: 25px;
}}

.header h1 {{
    margin: 0 0 12px;
    font-size: 27px;
}}

.header p {{
    margin: 5px 0;
    color: #d1dce9;
    font-size: 14px;
}}

.report-section {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 22px;
    margin-bottom: 20px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.03);
}}

.section-heading {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 18px;
}}

.section-number {{
    background: #e6f5f1;
    color: #117b65;
    padding: 8px 11px;
    border-radius: 6px;
    font-size: 13px;
    font-weight: bold;
}}

.section-heading h2 {{
    color: var(--primary);
    font-size: 17px;
    margin: 0;
}}

.table-container {{
    overflow-x: auto;
}}

table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}}

th {{
    background: #edf2f7;
    color: var(--primary);
    text-align: left;
    padding: 13px;
    border: 1px solid var(--border);
    white-space: nowrap;
}}

td {{
    padding: 12px 13px;
    border: 1px solid var(--border);
    overflow-wrap: anywhere;
}}

tbody tr:nth-child(even) {{
    background: #f8fafc;
}}

tbody tr:hover {{
    background: #edf8f5;
}}

.footer {{
    text-align: center;
    color: var(--muted);
    font-size: 12px;
    padding: 25px;
}}

@media print {{
    body {{
        background: white;
        padding: 0;
    }}

    .report-section {{
        box-shadow: none;
        break-inside: avoid;
    }}

    .header {{
        background: var(--primary) !important;
        print-color-adjust: exact;
    }}
}}

</style>

</head>

<body>

<div class="container">

    <header class="header">

        <h1>Laptop Diagnostics Report</h1>

        <p>Hardware and System Information</p>

        <p>Generated: {html.escape(generated)}</p>

        <p>Report Sections: {len(sections)}</p>

    </header>

    {sections_html}

    <footer class="footer">
        Laptop Diagnostics Tool |
        Generated using Python and Windows CIM
    </footer>

</div>

</body>
</html>
"""


# ==================================================
# MAIN APPLICATION
# ==================================================

def main():

    print("=" * 48)
    print("       LAPTOP DIAGNOSTICS TOOL")
    print("=" * 48)

    print("Collecting hardware and system information...")
    print("Please wait...\n")

    try:

        sections = collect_system_information()

        report = generate_html_report(sections)

        output_file = Path.cwd() / "laptop_diagnostics.html"

        output_file.write_text(
            report,
            encoding="utf-8"
        )

        print("Diagnostics completed!")
        print(f"Report saved: {output_file}")

        print("\nOpening report in browser...")

        webbrowser.open(output_file.resolve().as_uri())

        print("\nAll operations completed successfully.")

    except subprocess.TimeoutExpired:
        print("Error: Hardware collection timed out.")

    except Exception as error:
        print(f"\nDiagnostics failed: {error}")

    input("\nPress Enter to exit...")


if __name__ == "__main__":
    main()
