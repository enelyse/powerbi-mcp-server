@echo off
echo ============================================
echo Power BI MCP Server - Connection Test
echo ============================================
echo.
echo This will test your Power BI MCP server setup
echo Make sure Power BI Desktop is running with a file open!
echo.
pause

python test_connection.py

echo.
echo ============================================
echo Test Complete
echo ============================================
echo.
pause
