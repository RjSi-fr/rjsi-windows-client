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

L’installateur demande les droits administrateur et installe l’application dans
`C:\Program Files\RjSi\RjSiClient`.

Les identifiants sont stockés dans
`%LOCALAPPDATA%\RjSi\credentials.dat` et chiffrés pour l'utilisateur Windows
actuel.

## Signature du code

La CI peut signer `RjSiClient.exe` et l'installateur avec un certificat
Authenticode/PFX. Ajouter ces secrets dans le dépôt GitHub :

- `SIGNING_CERTIFICATE_PFX` : contenu du fichier PFX encodé en base64
- `SIGNING_CERTIFICATE_PASSWORD` : mot de passe du PFX

Un certificat auto-signé ne supprime pas automatiquement l'avertissement
SmartScreen sur les autres ordinateurs. La suppression fiable nécessite un
certificat de signature de code approuvé ou un certificat EV auprès d'une
autorité reconnue.

## Distribution

La CI produit deux formats :

- `RjSiClient-Portable-win-x64.zip` : application portable, à extraire puis lancer
  `RjSiClient.exe`
- `RjSiClient-Setup-1.1.2.exe` : installateur Windows créé avec Inno Setup

Les identifiants sont automatiquement chiffrés avec DPAPI Windows
(`DataProtectionScope.CurrentUser`) dès leur enregistrement. Ils ne sont jamais
stockés en clair sur disque. Cette protection ne remplace pas la signature
authenticode de l'exécutable : celle-ci nécessite un certificat de signature
commercial ou organisationnel.
