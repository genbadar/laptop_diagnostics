# Laptop Diagnostics Tool

A lightweight Windows laptop hardware and system diagnostics application built with **Python**.

The tool collects hardware and operating-system information through Windows PowerShell and CIM (Common Information Model), processes the collected data using Python, and generates a standalone HTML report with organized data tables.

## Features

Collects information about:

- Laptop manufacturer and model
- System identity and UUID
- Processor / CPU information
- Installed physical RAM modules
- Memory usage summary
- Motherboard information
- BIOS information
- Graphics and display adapters
- Windows version and architecture
- Physical disks
- Storage partitions and free space
- Battery information
- Physical network adapters
- System architecture and environment

## Report Output

The application generates:

`laptop_diagnostics.html`

The HTML report includes:

- Organized hardware information tables
- Separate sections for each hardware category
- Responsive table layouts
- Professional navy and green styling
- Report generation timestamp
- Browser-compatible standalone HTML

No external web connection is required to view the generated report.

## Requirements

- Windows 10 or Windows 11
- Python 3.9 or later
- Windows PowerShell
- Windows CIM / WMI support

### Python Dependencies

This application uses Python's standard library.

No third-party Python packages are required.

## Installation

Clone the repository:

```bash
git clone https://github.com/genbadar/laptop_diagnostics.git
cd laptop-diagnostics
```

No additional package installation is necessary.

## Usage

Run the application:

```bash
python laptop_diagnostics.py
```

The application will:

1. Check the operating system.
2. Execute PowerShell hardware queries.
3. Collect system information through CIM.
4. Convert the collected information into structured JSON.
5. Process the data using Python.
6. Generate an HTML diagnostics report.
7. Automatically open the report in your default browser.

## Project Structure

```text
laptop-diagnostics/
│
├── laptop_diagnostics.py
├── README.md
├── .gitignore
│
└── laptop_diagnostics.html
    (Generated automatically)
```

## How It Works

The application combines Python and Windows PowerShell.

```text
Python Application
        |
        v
subprocess
        |
        v
PowerShell
        |
        v
Get-CimInstance
        |
        v
Windows CIM / WMI
        |
        v
Hardware Information
        |
        v
JSON Output
        |
        v
Python Data Processing
        |
        v
HTML Report Generator
        |
        v
laptop_diagnostics.html
```

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main application |
| PowerShell | Hardware information collection |
| Windows CIM / WMI | Hardware and system queries |
| JSON | Structured data exchange |
| HTML5 | Report generation |
| CSS3 | Report styling |
| Python subprocess | PowerShell execution |
| Python pathlib | File management |
| Python webbrowser | Automatic report opening |

## Security and Privacy

The generated report may contain sensitive system information, including:

- Computer name
- System UUID
- BIOS serial number
- Disk serial numbers
- Network adapter MAC addresses

Review the report before sharing it publicly.

The application collects information locally and does not upload diagnostic information to an external server.

## Limitations

This version is Windows-specific.

It does not currently support:

- Linux hardware detection
- macOS hardware detection
- Remote computer diagnostics
- Continuous hardware monitoring
- Automated hardware health assessment
- JSON or CSV report exports as separate files
- GUI-based data collection

## Future Improvements

Potential enhancements:

- Interactive HTML dashboard
- CPU and RAM usage monitoring
- Battery health analysis
- Disk health and SMART information
- Hardware temperature monitoring
- JSON and CSV exports
- PDF report generation
- Searchable and sortable HTML tables
- Cross-platform hardware detection
- Hardware alerts and health indicators
- Command-line arguments
- Historical diagnostics comparison

## License

MIT License
