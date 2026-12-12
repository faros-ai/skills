[CmdletBinding(DefaultParameterSetName="Pair")]
param(
    [Parameter(Mandatory=$true, ParameterSetName="Pair")] [ValidateSet("codex", "claude-code", "cursor", "copilot", "gemini", "antigravity")] [string]$Agent,
    [Parameter(ParameterSetName="Pair")] [ValidateNotNullOrEmpty()] [string]$Project,
    [Parameter(ParameterSetName="Pair")] [switch]$Uninstall,
    [Parameter(Mandatory=$true, ParameterSetName="FirstUse")] [string]$CoreFor,
    [Parameter(ParameterSetName="FirstUse")] [ValidatePattern("^[0-9a-f]{32}$")] [string]$RunNonce,
    [Parameter(Mandatory=$true, ParameterSetName="Update")] [ValidateNotNullOrEmpty()] [string]$UpdateFor,
    [Parameter(Mandatory=$true, ParameterSetName="Update")] [ValidateNotNullOrEmpty()] [string]$ToRelease,
    [string]$From = $env:FAROS_YEAR_REVIEW_RELEASE_DIR
)
$ErrorActionPreference = "Stop"
# Windows PowerShell draws a progress bar that slows a large download many times over, and older systems do not offer
# TLS 1.2 unless asked. GitHub accepts nothing older.
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
$cpu = $env:PROCESSOR_ARCHITEW6432
if (-not $cpu) { $cpu = $env:PROCESSOR_ARCHITECTURE }
switch ($cpu) {
    "AMD64" { $target = "windows-x64" }
    "ARM64" { $target = "windows-arm64" }
    default { throw "Unsupported Windows CPU: $cpu" }
}
$file = "faros-year-in-review-$target.zip"
$version = $null
$expected = $null
# Release builder embeds the version and checksums here for the standalone installer.
if ($UpdateFor) {
    if ($version) { throw "Only the installed launcher supports updates." }
    $version = $ToRelease
}
if (-not $version) {
    $version = (Get-Content -LiteralPath (Join-Path $PSScriptRoot "../assets/core-release.txt") -Raw).Trim()
}
if ($version -notmatch '^[a-zA-Z0-9][a-zA-Z0-9._-]*$') { throw "Invalid Year in Review release." }
$cacheRoot = Join-Path $env:USERPROFILE ".faros-year-review-cache"
if ($env:USERPROFILE -notmatch '^[A-Za-z]:[\\/]') { throw 'Faros requires an absolute local user profile.' }
$sid = [System.Security.Principal.SecurityIdentifier]
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
$trusted = @($user.Value, 'S-1-5-18', 'S-1-5-32-544', 'S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464')
function Test-Access([string]$Path, [bool]$Private, [bool]$ProfileDir) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Linked Faros cache path: $Path" }
    if ($PSVersionTable.PSEdition -eq 'Core') {
        $acl = [IO.FileSystemAclExtensions]::GetAccessControl($item)
    } elseif ($item -is [IO.DirectoryInfo]) {
        $acl = [IO.Directory]::GetAccessControl($item.FullName)
    } else {
        $acl = [IO.File]::GetAccessControl($item.FullName)
    }
    $rules = @($acl.GetAccessRules($true, $true, $sid))
    if ($acl.GetOwner($sid).Value -notin $trusted -or -not $rules.Count) { throw "Untrusted cache path owner or ACL at $Path." }
    if ($Private -and $item.PSIsContainer) {
        $inherit = [Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit'
        if (!($rules | Where-Object {
            $_.AccessControlType -eq 'Allow' -and $_.IdentityReference.Value -in ($trusted + 'S-1-3-4') -and
            ($_.InheritanceFlags -band $inherit) -eq $inherit -and -not ($_.PropagationFlags -band 1)
        })) { throw "The private cache must pass its access rules to child files and directories." }
    }
    $replace = [Security.AccessControl.FileSystemRights]'Delete,DeleteSubdirectoriesAndFiles,ChangePermissions,TakeOwnership'
    if ($ProfileDir) { $replace = $replace -bor [Security.AccessControl.FileSystemRights]::Write }
    foreach ($rule in $rules) {
        if ($rule.AccessControlType -ne 'Allow' -or ((-not $Private) -and ($rule.PropagationFlags -band 2)) -or $rule.IdentityReference.Value -in ($trusted + 'S-1-3-4')) { continue }
        if ($Private -or ($rule.FileSystemRights -band $replace)) { throw "Untrusted permissions on Faros cache path at $Path." }
    }
}
$profileDir = [IO.DirectoryInfo]::new($env:USERPROFILE)
for ($ancestor = $profileDir; $null -ne $ancestor; $ancestor = $ancestor.Parent) {
    Test-Access $ancestor.FullName $false ($ancestor.FullName -eq $profileDir.FullName)
}
$trustRoot = Join-Path $env:USERPROFILE ".faros-year-review-authorizations"
function Initialize-PrivateDirectory([string]$Directory) {
  if (-not [IO.Directory]::Exists($Directory)) {
    $acl = New-Object Security.AccessControl.DirectorySecurity
    $acl.SetAccessRuleProtection($true, $false)
    $acl.SetOwner($user)
    foreach ($id in @($user.Value, 'S-1-5-18', 'S-1-5-32-544')) {
        $rule = New-Object Security.AccessControl.FileSystemAccessRule(
            (New-Object Security.Principal.SecurityIdentifier($id)), 'FullControl', 'ContainerInherit, ObjectInherit', 'None', 'Allow')
        $acl.AddAccessRule($rule)
    }
    if ($PSVersionTable.PSEdition -eq 'Core') { [IO.FileSystemAclExtensions]::Create([IO.DirectoryInfo]::new($Directory), $acl) }
    else { [void][IO.Directory]::CreateDirectory($Directory, $acl) }
  }
  Test-Access $Directory $true $false
}
Initialize-PrivateDirectory $cacheRoot
Initialize-PrivateDirectory $trustRoot
$channel = 'skills'
if ($From) {
    $From = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($From)
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $channel = 'local-' + [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($From))).Replace('-', '') }
    finally { $sha.Dispose() }
}
$pin = Join-Path $trustRoot "$version-$target-$channel.sha256"
$base = "https://github.com/faros-ai/skills/releases/download/$version"
function Get-ReleaseFile([string]$Name, [string]$Destination) {
    if ($From) {
        [IO.File]::Copy((Join-Path $From $Name), $Destination, $true)
        [IO.File]::SetAttributes($Destination, [IO.FileAttributes]::Normal)
    }
    else {
        try { Invoke-WebRequest -UseBasicParsing -Uri "$base/$Name" -OutFile $Destination }
        catch {
            $downloaded = $false
            if (Get-Command gh -ErrorAction SilentlyContinue) {
                $oldPrompt = $env:GH_PROMPT_DISABLED
                try {
                    $env:GH_PROMPT_DISABLED = '1'
                    & gh release download $version --repo faros-ai/skills --pattern $Name --output $Destination --clobber 2>$null
                    $downloaded = $LASTEXITCODE -eq 0
                }
                finally { $env:GH_PROMPT_DISABLED = $oldPrompt }
            }
            if (-not $downloaded) {
                throw "Could not download $Name for Year in Review $version from $base. Check your connection and whether this release is available. Nothing was installed."
            }
        }
    }
}

function Get-ScopePath([string]$Path) {
    if (-not ('FarosSetupPath' -as [type])) {
        Add-Type @'
using System;
using System.Runtime.InteropServices;
using System.Text;
using Microsoft.Win32.SafeHandles;
public static class FarosSetupPath {
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    public static extern SafeFileHandle CreateFileW(string path, uint access, uint share, IntPtr security, uint mode, uint flags, IntPtr template);
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    public static extern uint GetFinalPathNameByHandleW(SafeFileHandle handle, StringBuilder buffer, uint size, uint flags);
}
'@
    }
    $full = (Get-Item -LiteralPath $Path -Force).FullName
    $handle = [FarosSetupPath]::CreateFileW($full, 0, 7, [IntPtr]::Zero, 3, 0x02000000, [IntPtr]::Zero)
    try {
        if ($handle.IsInvalid) { throw 'Cannot identify the installed skill directory.' }
        $buf = New-Object Text.StringBuilder 32768
        $n = [FarosSetupPath]::GetFinalPathNameByHandleW($handle, $buf, $buf.Capacity, 0)
        if ($n -eq 0 -or $n -ge $buf.Capacity) { throw 'Cannot resolve the installed skill directory.' }
        $name = $buf.ToString()
        if ($name.StartsWith('\\?\UNC\', [StringComparison]::OrdinalIgnoreCase)) { return '\\' + $name.Substring(8) }
        if ($name.StartsWith('\\?\', [StringComparison]::Ordinal)) { return $name.Substring(4) }
        return $name
    } finally { $handle.Dispose() }
}

if (-not $RunNonce) { $nonce = [Guid]::NewGuid().ToString('N') } else { $nonce = $RunNonce }
$stage = Join-Path $cacheRoot ('.run-' + $nonce)
if (Test-Path -LiteralPath $stage) { throw 'Temporary release directory already exists.' }
[void][IO.Directory]::CreateDirectory($stage)
$keep = $false
function Save-File([string]$Temp, [string]$Dest) {
    if ([IO.File]::Exists($Dest)) { [IO.File]::Replace($Temp, $Dest, [System.Management.Automation.Language.NullString]::Value) }
    else {
        try { [IO.File]::Move($Temp, $Dest) }
        catch [IO.IOException] {
            if (-not [IO.File]::Exists($Dest)) { throw }
            [IO.File]::Replace($Temp, $Dest, [System.Management.Automation.Language.NullString]::Value)
        }
    }
}
try {
    $bound = [bool]($expected -and -not $From)
    $liveSource = $false
    if ($From -and [IO.Directory]::Exists($From)) {
        foreach ($asset in @('SHA256SUMS', $file)) {
            if (Get-Item -LiteralPath (Join-Path $From $asset) -Force -ErrorAction SilentlyContinue) { $liveSource = $true }
        }
    }
    if (Test-Path -LiteralPath $pin) {
        Test-Access $pin $true $false
        if (-not [IO.File]::Exists($pin)) { throw 'Invalid release pin.' }
    }
    $entryDigest = $null
    if ($CoreFor) {
        $origin = Join-Path $CoreFor 'assets/core-archive.sha256'
        $marker = Join-Path $CoreFor '.faros-year-review.json'
        if (Test-Path -LiteralPath $marker) {
            $receipt = Get-Item -LiteralPath $marker -Force
            if ($receipt.PSIsContainer -or ($receipt.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Invalid managed skill receipt.' }
            if (-not [IO.File]::Exists($origin)) { throw 'Missing archive binding for the installed Year in Review skill.' }
            $item = Get-Item -LiteralPath $origin -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Invalid archive binding.' }
            $entryDigest = [IO.File]::ReadAllText($origin).Trim()
            if ($entryDigest -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid archive binding.' }
            $scopePath = Get-ScopePath $CoreFor
            $sha = [Security.Cryptography.SHA256]::Create()
            try { $scopeId = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($scopePath))).Replace('-', '').ToLowerInvariant() }
            finally { $sha.Dispose() }
            $scopePin = Join-Path $trustRoot "$version-$target-scope-$scopeId.sha256"
            if (Test-Path -LiteralPath $scopePin) {
                Test-Access $scopePin $true $false
                $approved = [IO.File]::ReadAllText($scopePin).Trim()
                if ($approved -cne $entryDigest -or ($expected -and $expected -cne $approved)) { throw 'Archive binding differs from private installation authorization.' }
                $expected = $approved
            }
            $bound = $true
        } elseif (Test-Path -LiteralPath $origin) { throw 'Unexpected archive binding in an unmanaged Year in Review skill.' }
    }
    if (-not $expected -and -not $liveSource -and [IO.File]::Exists($pin)) {
        $expected = [IO.File]::ReadAllText($pin).Trim()
        if ($expected -cnotmatch '^[0-9a-f]{64}$') { throw "Invalid cached release pin." }
    }
    if (-not $expected) {
        $sums = Join-Path $stage "sums"
        Get-ReleaseFile "SHA256SUMS" $sums
        $pattern = '^([a-f0-9]{64})  ' + [regex]::Escape($file) + '$'
        $matchesForFile = @(Select-String -LiteralPath $sums -Pattern $pattern -CaseSensitive)
        if ($matchesForFile.Count -ne 1) { throw "Missing or duplicate checksum for $file." }
        $expected = $matchesForFile[0].Matches[0].Groups[1].Value
    }
    if ($entryDigest -and $entryDigest -cne $expected) { throw 'Archive binding differs from the selected release.' }
    $zip = Join-Path $stage "bundle.zip"
    if ($expected -cnotmatch '^[0-9a-f]{64}$') { throw "Invalid checksum for $file." }
    $archive = Join-Path $cacheRoot "$expected.archive"
    if (Test-Path -LiteralPath $archive) { Test-Access $archive $true $false }
    if (-not $liveSource -and [IO.File]::Exists($archive)) { [IO.File]::Copy($archive, $zip) }
    else {
        [Console]::Error.WriteLine("Preparing Year in Review.")
        Get-ReleaseFile $file $zip
    }
    # Hash with .NET. The built-in file-hash command is a script function that Windows PowerShell cannot load when
    # PowerShell 7 started it.
    $sha256 = [Security.Cryptography.SHA256]::Create()
    $bundle = [IO.File]::OpenRead($zip)
    try { $actual = [BitConverter]::ToString($sha256.ComputeHash($bundle)).Replace("-", "") }
    finally { $bundle.Dispose(); $sha256.Dispose() }
    if ($actual -ne $expected) { throw "Bundle checksum mismatch for $file." }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($zip, $stage)
    if ($liveSource -or -not [IO.File]::Exists($archive)) { Save-File $zip $archive }
    $arguments = @("-IB", "-X", "utf8", (Join-Path $stage "manage.py"), "--record-scope", "--archive-digest", $expected, "--expect-release", $version, "--expect-platform", $target)
    if ($UpdateFor) { $arguments += @("--update-for", $UpdateFor, "--previous", (Split-Path -Parent $PSScriptRoot)) }
    elseif ($CoreFor) { $arguments += @("--core-for", $CoreFor) }
    else {
        $arguments += @("--agent", $Agent)
        if ($Project) { $arguments += @("--project", $Project) }
        if ($Uninstall) { $arguments += "--uninstall" }
    }
    & (Join-Path $stage "faros\runtime\python.exe") @arguments
    if ($LASTEXITCODE -ne 0) { throw "Faros installer exited with code $LASTEXITCODE." }
    if (-not $Uninstall -and (-not $CoreFor -or $entryDigest)) {
        $scopeId = [IO.File]::ReadAllText((Join-Path $stage '.verified-scope'))
        if ($scopeId -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid installation scope.' }
        $scopePin = Join-Path $trustRoot "$version-$target-scope-$scopeId.sha256"
        if (Test-Path -LiteralPath $scopePin) { Test-Access $scopePin $true $false }
        $tempPin = Join-Path $stage 'scope-pin'
        [IO.File]::WriteAllText($tempPin, $expected)
        Save-File $tempPin $scopePin
    }
    $newPin = Join-Path $stage 'release-pin'
    if (-not $bound -and (-not [IO.File]::Exists($pin) -or [IO.File]::ReadAllText($pin).Trim() -cne $expected)) {
        [IO.File]::WriteAllText($newPin, $expected)
        Save-File $newPin $pin
    }
    $keep = [bool]$RunNonce
} finally {
    if (-not $keep) { Remove-Item -LiteralPath $stage -Recurse -Force }
}
