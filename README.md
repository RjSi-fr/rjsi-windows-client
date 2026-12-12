# <img src="assets/RjSi-Logo-Sombre.png" width="54" align="absmiddle"> RjSi Windows Client

<div align="center">

**Le portail RjSi, pensé pour Windows.**

[![Version](https://img.shields.io/badge/version-1.44.0-4d63ff?style=for-the-badge)](https://github.com/RjSi-fr/rjsi-windows-client/releases/latest)
[![Plateforme](https://img.shields.io/badge/Windows-10%20%7C%2011-1b2a4e?style=for-the-badge&logo=windows&logoColor=white)](https://rjsi.fr)
[![Python](https://img.shields.io/badge/Python-3.12-2f4f91?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/PySide6-Qt%20WebEngine-405279?style=for-the-badge)](https://doc.qt.io/qtforpython/)

<br>

<a href="https://github.com/RjSi-fr/rjsi-windows-client/releases/latest">
  <img src="https://img.shields.io/badge/TELECHARGER-LA_DERNIERE_VERSION-4d63ff?style=for-the-badge&logo=github&logoColor=white" alt="Télécharger RjSi Windows Client">
</a>

</div>

---

## Présentation

**RjSi Windows Client** est une application native Windows qui embarque le site
[rjsi.fr](https://rjsi.fr) dans une interface moderne basée sur Qt WebEngine
(Chromium). Elle conserve une expérience proche du web tout en ajoutant une
barre de titre RjSi, des réglages locaux, des identifiants sécurisés et un
gestionnaire de mises à jour intégré.

## Fonctionnalités

| | Fonctionnalité | Description |
|---|---|---|
| 🌐 | **Portail RjSi intégré** | Chargement de `https://rjsi.fr/` dans Qt WebEngine. |
| 🔐 | **Connexion mémorisée** | Identifiant, mot de passe et mode de connexion enregistrés localement. |
| 🔒 | **Protection DPAPI** | Les données sont chiffrées pour l'utilisateur Windows courant. |
| ⚡ | **Connexion automatique** | Option pour relancer automatiquement la méthode de connexion choisie. |
| 🧭 | **Navigation limitée** | Accès autorisé à RjSi, Google et Microsoft pour l'authentification. |
| 🎨 | **Interface française/anglaise** | Langue de l'application mémorisée entre les sessions. |
| 🖥️ | **Fenêtre native** | Réduction, plein écran, redimensionnement, déplacements et fermeture personnalisés. |
| 🔄 | **Mises à jour automatiques** | Vérification des releases GitHub et installation guidée depuis l'application. |
| 📦 | **Distribution Windows** | Paquet portable ZIP et installateur personnalisé. |
| 🗑️ | **Nettoyage du navigateur** | Suppression du cache HTTP, des cookies et des liens visités après confirmation. |

## Évolution depuis l'origine

Le projet a été construit progressivement depuis son premier commit, avec de
nombreux cycles de stabilisation sur l'interface, le navigateur embarqué, les
mises à jour et l'installation Windows.

### 1. Démarrage du client

- Création du dépôt et de la première version Windows.
- Ajout de l'identité RjSi : logo, couleurs sombres, titre et icône.
- Publication initiale en portable et en installateur.
- Ajout de la signature Authenticode/PFX et des options d'administration.

### 2. Passage à l'expérience native

- Remplacement des anciennes sources WPF par une application Python/PySide6.
- Intégration de Qt WebEngine pour afficher le portail RjSi.
- Utilisation de `https://rjsi.fr/` comme vue principale.
- Restriction de la navigation aux domaines RjSi, Google et Microsoft.
- Correction du chargement du site et des appels de navigation.

### 3. Interface RjSi

- Ajout d'une barre de titre personnalisée avec logo et actions.
- Ajout des commandes accueil, réglages, à propos, réduction, plein écran et fermeture.
- Ajout des zones de redimensionnement et du déplacement de fenêtre.
- Stabilisation de la maximisation et restauration, puis retrait du contrôle redondant.
- Suppression des barres natives des fenêtres de réglages, d'information et de confirmation.
- Harmonisation des modales dans les couleurs `#1b2a4e`, `#26365e`, `#405279` et `#4d63ff`.

### 4. Connexion et confidentialité

- Ajout de la mémorisation de l'identifiant, du mot de passe et du choix de connexion.
- Chiffrement des préférences et identifiants avec DPAPI Windows.
- Ajout d'une option de connexion automatique.
- Ajout de la réinitialisation complète des données locales.
- Ajout du choix Français/English avec persistance de la langue.
- Nettoyage complet des données et raccourcis lors de la désinstallation.

### 5. Mises à jour

- Ajout d'une vérification opt-in depuis la fenêtre « À propos ».
- Consultation des releases GitHub avec secours sur la liste des releases.
- Affichage des notes de version dans une modale stylée.
- Téléchargement du programme d'installation, fermeture propre du client et mise à jour.
- Ajouts de délais réseau, journal `update.log`, protections contre les vérifications simultanées
  et mécanisme daemon pour éviter les blocages.

### 6. Installateur Windows

- Remplacement de l'ancien flux par un installateur PySide6 modal.
- Ajout d'une élévation administrateur et d'une détection des mises à jour existantes.
- Installation asynchrone avec barre de progression.
- Ajout de raccourcis Bureau/Applications RjSi et de l'entrée Ajout/Suppression de programmes.
- Ajout des écrans de chargement, écrans finaux, confirmation de fermeture et désinstallation.
- Ajout de visuels personnalisés bleu nuit cohérents avec l'application.

### Historique des releases

| Période des versions | Principaux jalons |
|---|---|
| `v1.0.0` → `v1.1.3` | Fondation du produit : branding, première interface, titre personnalisé, installateur et PySide6. |
| `v1.2.0` → `v1.13.0` | Migration complète vers le Qt WebEngine sécurisé, stabilisation du titre, du plein écran et du redimensionnement. |
| `v1.14.0` → `v1.19.0` | Mise à jour GitHub, raccourcis Windows, langue FR/EN, préférences locales et fiabilisation de l'uninstaller. |
| `v1.20.0` → `v1.44.0` | Session serveur sécurisée, cache navigateur supprimable, installateur personnalisé et finitions visuelles. |

> L'application est actuellement livrée en **version 1.44.0**.

## Téléchargement

Depuis la [dernière release](https://github.com/RjSi-fr/rjsi-windows-client/releases/latest),
choisissez :

- **`RjSiClient-Portable-win-x64.zip`** : extrait le dossier puis lance
  `RjSiClient.exe`.
- **`RjSiClient-Setup-1.44.0.exe`** : installe l'application dans
  `C:\Program Files\RjSi\RjSiClient`.

## Utilisation

1. Installe ou lance la version portable.
2. Ouvre les **Réglages** depuis la barre supérieure.
3. Renseigne l'identifiant et le mot de passe.
4. Active éventuellement **Se connecter automatiquement**.
5. Enregistre les informations.
6. Utilise les boutons du titre pour revenir au portail, changer de langue ou quitter.

Les identifiants sont conservés dans :

```text
%LOCALAPPDATA%\RjSi\credentials.bin
%LOCALAPPDATA%\RjSi\login-preference.bin
%LOCALAPPDATA%\RjSi\language.txt
```

La désinstallation supprimera les données locales RjSi si elle est exécutée
avec l'uninstaller fourni.

## Navigation autorisée

La page principale est limitée aux domaines suivants :

- `rjsi.fr` et tous ses sous-domaines.
- Google OAuth : `accounts.google.com`, sous-domaines Google et domaines liés.
- Microsoft OAuth : `login.microsoftonline.com`, `login.live.com` et domaines Microsoft liés.

Les autres domaines sont bloqués.

## Compilation

Prérequis : Windows 10 1809+ et Python 3.12.

```powershell
python -m pip install -r requirements.txt
```

Compiler l'application :

```powershell
pyinstaller app.py --name RjSiClient --noconsole --onedir --icon assets/RjSi.ico --add-data "assets;assets"
```

Compiler l'uninstaller :

```powershell
pyinstaller uninstaller_app.py --name Uninstall --noconsole --onefile --icon assets/RjSi.ico --manifest installer.manifest
```

Compiler l'installateur :

```powershell
pyinstaller installer_app.py --name RjSiClient-Setup --noconsole --onefile --icon assets/RjSi.ico --manifest installer.manifest --add-data "dist/RjSiClient;RjSiClient" --add-data "dist-installer/Uninstall.exe;uninstaller"
```

Les fichiers prêts à distribuer sont produits sous `dist/`, `dist-installer/`
et `installer-output/`.

## Signature Authenticode

La CI GitHub Actions peut signer l'application, l'uninstaller et l'installateur.
Configurez deux secrets de dépôt :

| Secret | Contenu |
|---|---|
| `SIGNING_CERTIFICATE_PFX` | Certificat PFX encodé en base64 |
| `SIGNING_CERTIFICATE_PASSWORD` | Mot de passe du certificat PFX |

Une signature est automatiquement recherchée lors du build. Sans certificat,
les paquets restent produits mais Windows peut afficher un avertissement
SmartScreen. Seul un certificat Authenticode de confiance garantit une
réputation de signature adaptée.

## Structure du projet

```text
.
├── app.py                  # Application principale RjSi / Qt WebEngine
├── installer_app.py        # Installateur Windows personnalisé
├── uninstaller_app.py      # Désinstallation et nettoyage local
├── assets/                 # Icônes, logos et visuels d'installation
├── installer/
│   └── RjSiClient.iss      # Script Inno Setup conservé comme référence
├── .github/workflows/
│   └── build.yml           # Build, signature, ZIP et Release GitHub
├── requirements.txt        # Dépendances Python
└── README.md
```

---

<div align="center">

**RjSi · Windows Client**

`Bleu nuit · Bleu vif · Interface native`

</div>
