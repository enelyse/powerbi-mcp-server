# Installation Guide for Power BI MCP Server

This guide will walk you through setting up the Power BI MCP server to work with Claude Desktop.

## Prerequisites

Before you begin, ensure you have:

1. **Windows OS** (Power BI Desktop only runs on Windows)
2. **Power BI Desktop** installed and running
3. **Python 3.8 or higher**
4. **.NET 6.0 SDK or higher**
5. **Claude Desktop** installed

## Step-by-Step Installation

### Step 1: Install .NET SDK

If you don't have .NET installed:

1. Download from: https://dotnet.microsoft.com/download
2. Install .NET 6.0 SDK or later
3. Verify installation:
   ```bash
   dotnet --version
   ```

### Step 2: Install Analysis Services Libraries

You need the Microsoft Analysis Services libraries. There are two options:

#### Option A: Install via NuGet (Recommended)

1. Create a temporary directory and navigate to it
2. Run:
   ```bash
   dotnet new console
   dotnet add package Microsoft.AnalysisServices.NetCore.retail.amd64
   ```
3. The DLLs will be in the `bin` folder
4. Note the path to these DLLs - you'll need it later

#### Option B: Install SQL Server Management Studio (SSMS)

SSMS includes the Analysis Services libraries:
1. Download SSMS from: https://aka.ms/ssmsfullsetup
2. Install SSMS
3. The libraries will typically be at:
   `C:\Program Files (x86)\Microsoft SQL Server\160\SDK\Assemblies`

### Step 3: Set Environment Variable

Set the path to your TOM libraries:

**PowerShell:**
```powershell
[System.Environment]::SetEnvironmentVariable('TOM_DLL_PATH', 'C:\path\to\your\dlls', 'User')
```

**Command Prompt:**
```cmd
setx TOM_DLL_PATH "C:\path\to\your\dlls"
```

### Step 4: Install Python Dependencies

Navigate to the powerbi-mcp-server directory and run:

```bash
pip install -r requirements.txt
```

If you use environment variables, copy `.env.example` to `.env` and edit values such as `TOM_DLL_PATH` so the connector can locate the Analysis Services DLLs. Tools like `python-dotenv` can load these automatically when launching the server.

### Step 5: Configure Power BI Desktop

1. Open Power BI Desktop
2. Go to **File → Options and Settings → Options**
3. Under **Preview Features**, enable:
   - "Store datasets using enhanced metadata format"
4. Restart Power BI Desktop
5. Open a Power BI file (.pbix)

### Step 6: Test the Connection

Run a quick test to ensure everything works:

```bash
python test_connection.py
```

This script will attempt to connect to your running Power BI Desktop instance.

### Step 7: Configure Claude Desktop

1. Locate your Claude Desktop configuration file:
   
   **Windows:**
   ```
   %APPDATA%\Claude\claude_desktop_config.json
   ```

2. Add the Power BI MCP server to the configuration:

   ```json
   {
     "mcpServers": {
       "powerbi": {
         "command": "python",
         "args": [
          "-m",
          "powerbi_mcp.server"
          ]
       }
     }
   }
   ```

   **Important:** Ensure the `powerbi_mcp` package is on your `PYTHONPATH` (install with `pip install -e .` during development).

3. Save the file and restart Claude Desktop

### Step 8: Verify Installation

1. Open Claude Desktop
2. Start a new conversation
3. Type: "Connect to my Power BI Desktop"
4. Claude should be able to connect and show you model information

## Troubleshooting

### Issue: "Failed to load Analysis Services assemblies"

**Solution:**
- Verify the TOM_DLL_PATH environment variable is set correctly
- Ensure the path contains `Microsoft.AnalysisServices.Tabular.dll`
- Try restarting your terminal/IDE after setting the environment variable

### Issue: "No Power BI Desktop instance found"

**Solution:**
- Ensure Power BI Desktop is running
- Open a .pbix file in Power BI Desktop
- Check if the workspace folder exists at:
  ```
  %LOCALAPPDATA%\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces
  ```

### Issue: "pythonnet import error"

**Solution:**
- Reinstall pythonnet: `pip install --force-reinstall pythonnet`
- Ensure you're using Python 3.8 or higher
- On some systems, you may need: `pip install pythonnet[dotnet]`

### Issue: "Connection denied" or "Access denied"

**Solution:**
- Run Power BI Desktop as Administrator
- Check Windows Firewall settings
- Ensure no antivirus is blocking local connections

### Issue: Claude Desktop doesn't show the Power BI tools

**Solution:**
- Check Claude Desktop logs at:
  ```
  %APPDATA%\Claude\logs
  ```
- Verify the path in `claude_desktop_config.json` is correct
- Ensure the server runs: `powerbi-mcp-server` (or `python -m powerbi_mcp.server`)
- Restart Claude Desktop completely

## Testing the Installation

Here's a simple test script to verify everything works:

**test_connection.py:**
```python
from powerbi_mcp.powerbi_connector import PowerBIConnector

def test_connection():
    print("Testing Power BI connection...")
    
    connector = PowerBIConnector()
    result = connector.connect()
    
    if result["success"]:
        print("✅ Successfully connected to Power BI!")
        print(f"Model: {result['model_name']}")
        print(f"Tables: {result['tables_count']}")
        print(f"Measures: {result['measures_count']}")
        
        # Test listing tables
        tables = connector.list_tables()
        print(f"\nFound {len(tables)} tables:")
        for table in tables[:5]:  # Show first 5
            print(f"  - {table['name']}")
        
        connector.disconnect()
    else:
        print(f"❌ Connection failed: {result['error']}")
        print("\nTroubleshooting:")
        print("1. Is Power BI Desktop running?")
        print("2. Do you have a .pbix file open?")
        print("3. Are the Analysis Services libraries installed?")

if __name__ == "__main__":
    test_connection()
```

Run this with: `python test_connection.py`

## Usage Examples

Once installed, you can interact with Power BI through Claude Desktop using natural language:

### Exploring Your Model
```
"What tables are in my Power BI model?"
"Show me all the measures in the Sales table"
"What relationships exist in my model?"
```

### Creating DAX
```
"Create a measure called 'Total Revenue' that sums the Amount column in the Sales table"
"Add a calculated column to the Products table that categorizes products by price range"
```

### Optimizing DAX
```
"Optimize this DAX expression: [paste your DAX]"
"Why is my Total Sales measure slow?"
```

### Working with TMDL
```
"Export my model as TMDL"
"Show me the schema of the Date table"
```

## Next Steps

- Explore the available tools by asking Claude "What can you do with Power BI?"
- Try creating some measures with natural language
- Use the DAX optimizer to improve existing measures
- Export your model structure to documentation

## Getting Help

If you encounter issues:

1. Check the troubleshooting section above
2. Review the Claude Desktop logs
3. Ensure all prerequisites are installed
4. Test the connection directly with `test_connection.py`

## Security Notes

- The MCP server runs locally on your machine
- It only connects to your local Power BI Desktop instance
- No data is sent to external servers
- All operations require Power BI Desktop to be running

## Performance Tips

- Keep Power BI Desktop files under 1GB for best performance
- Close other Power BI Desktop instances when working
- The server caches model metadata for faster responses
- Large models may take a few seconds to connect initially

---

**Need more help?** Check the main README.md or create an issue in the repository.
