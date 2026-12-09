# rjsi-windows-client
Application Windows moderne en Python/PySide6 pour accéder à l'application web RJSI et gérer les identifiants.

## Fonctionnalités

- Application native Python/PySide6 pour Windows 10/11
- Affichage du site `https://rjsi.fr` avec Qt WebEngine/Chromium
- Enregistrement et modification de l'identifiant et du mot de passe
- Option de connexion automatique
- Chiffrement des identifiants avec DPAPI Windows
- Suppression des identifiants enregistrés
- Restriction de navigation au domaine RjSi et aux fournisseurs Google/Microsoft

## Prérequis Windows

- Windows 10 version 1809 ou ultérieure
- Aucun runtime tiers requis avec le paquet PyInstaller

## Compilation

```powershell
python -m pip install -r requirements.txt
pyinstaller app.py --name RjSiClient --noconsole --onedir --icon assets/RjSi.ico --add-data "assets;assets"
```

Le paquet prend les fichiers distribuables dans `dist/RjSiClient/`.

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
- `RjSiClient-Setup-1.20.0.exe` : installateur personnalisé RjSi en bleu nuit

Les identifiants sont automatiquement chiffrés avec DPAPI Windows
(`DataProtectionScope.CurrentUser`) dès leur enregistrement. Ils ne sont jamais
stockés en clair sur disque. Cette protection ne remplace pas la signature
authenticode de l'exécutable : celle-ci nécessite un certificat de signature
commercial ou organisationnel.
