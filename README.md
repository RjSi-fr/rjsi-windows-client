# rjsi-windows-client
Application Windows pour se connecter automatiquement au site RJSI et gérer les identifiants.

## Fonctionnalités

- Application WPF pour Windows 10/11
- Affichage du site `https://rjsi.fr` avec WebView2
- Enregistrement et modification de l'identifiant et du mot de passe
- Option de connexion automatique
- Chiffrement des identifiants avec DPAPI Windows
- Suppression des identifiants enregistrés
- Restriction de la navigation automatique au domaine `rjsi.fr`

## Prérequis Windows

- Windows 10 version 1809 ou ultérieure
- WebView2 Runtime
- .NET 8 Desktop Runtime

## Compilation

```powershell
dotnet restore RjSiWindowsClient.csproj
dotnet build RjSiWindowsClient.csproj -c Release
dotnet publish RjSiWindowsClient.csproj -c Release -r win-x64 --self-contained false
```

Le `dotnet publish` prend les fichiers distribuables dans
`bin/Release/net8.0-windows10.0.17763.0/win-x64/publish/`.

Les identifiants sont stockés dans
`%LOCALAPPDATA%\RjSi\credentials.dat` et chiffrés pour l'utilisateur Windows
actuel.
