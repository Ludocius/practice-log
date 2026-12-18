# Registers (or updates) the Windows task that runs trigger_sync.py every 15 minutes while you are signed in.
# Remove it with: Unregister-ScheduledTask -TaskName practice-log-sync
$ErrorActionPreference = 'Stop'
$python = (Get-Command pythonw.exe).Source
$action = New-ScheduledTaskAction -Execute $python -Argument 'trigger_sync.py' -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 15)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName 'practice-log-sync' -Action $action -Trigger $trigger -Settings $settings `
    -Description 'Runs the practice-log sync and profile cards workflows when there is new practice' -Force
