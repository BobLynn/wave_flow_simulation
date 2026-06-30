@echo off

set /p source_id="Enter Source Name: "
set /p copy_id="Enter Copy Mask Name: "
set /p range="Enter Maximum Range (<99): "

for /l %%i in (0, 1, 9) do (
   copy %source_id% %copy_id%_000%%i.png
)

for /l %%i in (10, 1, %range%) do (
   copy %source_id% %copy_id%_00%%i.png
)

pause