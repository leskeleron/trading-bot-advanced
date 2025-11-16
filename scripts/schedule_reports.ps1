# schedule_reports.ps1
# Crea tareas programadas para generar reportes automáticamente.
# Uso: Ejecutar este script en PowerShell con permisos de administrador para crear la tarea.

$python = "C:\\Users\\JHONS\\AppData\\Local\\Programs\\Python\\Python311\\python.exe"
$script = Join-Path $PSScriptRoot '..\\scripts\\generate_daily_reports.py'

# Nombre de la tarea: se ejecutará cada hora
$taskNameHourly = 'PnlReportsHourly'
$taskAction = "`"$python`" `"$script`""

Write-Host "Creando tarea programada '$taskNameHourly' que ejecuta: $taskAction"
# Crea/actualiza la tarea para que corra cada hora
schtasks /Create /SC HOURLY /MO 1 /TN $taskNameHourly /TR $taskAction /F

Write-Host "Tarea creada/actualizada. Para ver la tarea use: schtasks /Query /TN $taskNameHourly"

# Opción alternativa: tarea diaria a las 00:05
$taskNameDaily = 'PnlReportsDaily'
$time = '00:05'
Write-Host "También puede crear una tarea diaria a las $time con nombre '$taskNameDaily' usando:
  schtasks /Create /SC DAILY /ST $time /TN $taskNameDaily /TR $taskAction /F"

Write-Host "Hecho. Si deseas que la tarea se registre ahora, ejecuta este script con PowerShell como Administrador."