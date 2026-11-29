<table width="100%">
  <tr>
    <td width="300" align="left" valign="top">
      <a href="https://github.com/MrMybal/CyUrium">Dépôt</a><br>
      <a href="https://mrmybal.github.io/CyUrium/?lang=fr">Site de présentation</a><br>
      <a href="docs/architecture.md">Architecture</a><br>
      <a href="docs/sdk.md">Guide SDK / MCP</a><br><br>
      <sub>README</sub><br>
      <a href="README.md">English</a> · <a href="README.fr.md">Français</a>
    </td>
    <td width="400" align="center" valign="middle">
      <img src="assets/branding/urium-logo.png" alt="Logo CyUrium" width="128">
    </td>
    <td width="300" align="right" valign="top">
      <p><sub>Licence de l’application</sub><br><a href="LICENSE"><strong>GPL-3.0-only</strong></a></p>
      <p><sub>Version</sub><br><a href="VERSION.fr.md"><strong>0.5.0 · Alpha 2</strong></a><br><strong>ALPHA</strong></p>
      <p><a href="https://github.com/MrMybal/CyUrium/releases/download/v0.5.0/CyUrium-0.5.0-win-x64-setup.exe"><strong>Télécharger pour Windows x64</strong></a><br><a href="https://github.com/MrMybal/CyUrium/releases/tag/v0.5.0">ZIP portable · sources</a></p>
    </td>
  </tr>
</table>

<h1 align="center">CyUrium</h1>

Un navigateur de bureau natif avec une interface inspirée de Chrome, le rendu
web Gecko, des onglets déplaçables et un panneau de conversation IA intégré.
Son interface C++20 utilise Dear ImGui et SDL3 GPU, avec le logo original de
CyVR_Urium et un thème brun et ambre.

> **ALPHA · 0.5.0 Alpha 2**
>
> Un navigateur Windows expérimental pour les essais et les retours utilisateurs.
> Certaines fonctions restent incomplètes. macOS et Linux disposent actuellement
> de l’interface de bureau uniquement. Consulter les
> [notes de version et limites connues](VERSION.fr.md).

[![Interface sombre de CyUrium avec son logo ambré, la barre d’adresse, les favoris et la recherche du nouvel onglet](docs/screenshots/dark.png)](docs/screenshots/dark.png)

Découvrez le [showcase anglais/français](https://mrmybal.github.io/CyUrium/?lang=fr)
avec ses captures de l’application, sa galerie interactive et ses guides HTML.
Le [guide de compilation et d’aperçu (anglais)](website/README.md) explique aussi
comment l’ouvrir localement.

**0.5.0 Alpha 2** intègre **CyMCPSDK natif**, le compagnon console `CyUriumCLI.exe` et un registre partagé pour le chat, les scripts et les clients MCP. Voir le [guide CLI/MCP et migration](docs/sdk.md).

**CyMCPSDK 0.7.5** (`35d2d4f`) fournit la découverte MCP locale protégée. Les choix lecture/contrôle enregistrés sont conservés ; Free reste désactivé.

**CyInstaller 0.1.0** (`410d520`) gère les mises à jour installées et portables, la confirmation du démarrage et le retour arrière. Cette release utilise explicitement le **mode GitHub** : HTTPS et empreintes SHA-256 du dépôt configuré, sans signature d'éditeur ni clé de signature. Voir le [guide de release et migration](docs/releases.md).

Windows inclut Gecko. Linux x64 fournit une **préversion d'interface exécutable**, avec SDK/chat natifs mais sans rendu Web Gecko. Les formats `.run`, `.deb` et portable sont fournis pour les essais.

## À propos de CyUrium

Chaque page possède son onglet. Faites glisser un onglet dans sa barre, vers une
autre fenêtre ou hors des barres pour créer une fenêtre. Le document, l’état du
formulaire et l’historique de navigation suivent l’onglet. Échap annule le
déplacement ; fermer le dernier onglet d’une fenêtre ferme cette fenêtre.
Les favoris et préférences sont partagés entre les fenêtres.

Les paramètres, favoris, historique, téléchargements et extensions s’ouvrent
chacun dans un nouvel onglet. La page d’origine conserve son onglet et son état
de lecture. Les paramètres permettent de choisir un thème clair ou sombre et
une taille d’interface de 85 à 150 %.

Le bouton **Conversation** ouvre un panneau latéral natif redimensionnable avec
des brouillons, historiques et sessions fournisseur distincts. Choisissez Codex
App Server / CLI JSONL, Claude CLI, Antigravity, OpenCode, Ollama, Claude API ou
OpenRouter. Les fournisseurs CLI utilisent leur propre authentification ; la
configuration API demande le nom d’une variable d’environnement. Les pages sont
jointes explicitement, les outils du navigateur sont en lecture seule par défaut,
et le contrôle des pages et l’accès MCP externe s’activent séparément.
Consulter le [guide SDK / MCP](docs/sdk.md).

<details>
<summary>Raccourcis clavier</summary>

Sur macOS, utiliser Cmd à la place de Ctrl.

| Raccourci | Action |
| --- | --- |
| Ctrl+T / Ctrl+W | Ouvrir / fermer un onglet |
| Ctrl+N / Ctrl+Maj+W | Ouvrir / fermer une fenêtre |
| Ctrl+Q | Quitter toutes les fenêtres |
| Ctrl+L ou F6 | Activer la barre d’adresse |
| Ctrl+Tab / Ctrl+Maj+Tab | Changer d’onglet |
| Ctrl+1–9 | Sélectionner un onglet |
| Alt+Gauche / Alt+Droite | Précédent / suivant |
| Ctrl+D / Ctrl+Maj+B | Ajouter ou retirer un favori / afficher la barre de favoris |
| Ctrl+H / Ctrl+J | Historique des adresses saisies / téléchargements |
| Ctrl+, | Paramètres |
| Ctrl++ / Ctrl+- / Ctrl+0 | Taille de l’interface |
| F11 | Plein écran |

</details>

## Fonctionnalités

- **Navigation Gecko** : HTML/JavaScript, accès réseau, historique précédent/suivant,
  processus de contenu séparés, état TLS et informations du certificat.
- **Téléchargements et extensions** : progression persistante, pause/reprise,
  annulation et nouvelle tentative ; installation de `.xpi` signés par Mozilla
  avec confirmation des permissions, activation, retrait, mises à jour, options
  et panneaux HTML.
- **Blocage des publicités intégré** : **uBlock Origin 1.75.0**, signé par Mozilla,
  est embarqué. Sa première installation ne nécessite aucun téléchargement et
  la navigation attend le chargement des filtres. Les installations existantes
  et les choix de désactivation ou de suppression sont conservés.
- **Permissions des sites** : décisions ponctuelles ou mémorisées par origine,
  règles modifiables et gestionnaires pour la localisation, les notifications,
  la caméra/le microphone, la capture d’écran, le presse-papiers, le stockage,
  MIDI, XR et le réseau local. Les demandes inconnues sont refusées.
- **Sessions et récupération** : restauration des fenêtres, onglets sélectionnés
  et historique ; relance de Gecko après un plantage. La restauration des champs
  est optionnelle et désactivée par défaut sous Windows. Les sessions et leur
  secours utilisent Windows DPAPI pour le compte courant.
- **Rendu GPU** : SDL_GPU pour l’interface et Gecko/WebRender pour les pages sous
  Windows, avec un réglage d’accélération persistant et le respect de la
  compatibilité des pilotes.

---

## Installation

**[Télécharger l’installateur Windows x64](https://github.com/MrMybal/CyUrium/releases/download/v0.5.0/CyUrium-0.5.0-win-x64-setup.exe)** ·
[Windows portable](https://github.com/MrMybal/CyUrium/releases/download/v0.5.0/CyUrium-0.5.0-win-x64-portable.zip) · [Linux .run](https://github.com/MrMybal/CyUrium/releases/download/v0.5.0/CyUrium-0.5.0-linux-x64-setup.run) · [Linux .deb](https://github.com/MrMybal/CyUrium/releases/download/v0.5.0/CyUrium-0.5.0-linux-x64.deb) · [Linux portable](https://github.com/MrMybal/CyUrium/releases/download/v0.5.0/CyUrium-0.5.0-linux-x64-portable.zip) · [Sources](https://github.com/MrMybal/CyUrium/releases/tag/v0.5.0).
Il s’agit de la préversion **0.5.0 Alpha 2**. État actuel des plateformes :

| Plateforme | Disponibilité actuelle |
| --- | --- |
| Windows x64 | Navigateur avec Gecko, compagnon natif conversation/SDK et implémentation des mises à jour. |
| macOS | Cible de compilation de l’interface de bureau ; intégration native Gecko/SDK à porter. |
| Linux x64 | Préversion d’interface `.run`, `.deb` et ZIP portable pour Ubuntu 24.04+. SDK/chat natifs, sans rendu Web Gecko. X11/XWayland et Vulkan nécessaires. |

1. Lancez l’installateur, choisissez français ou anglais, puis ouvrez CyUrium depuis le menu Démarrer.
   Le dossier proposé pour le compte courant est `%LOCALAPPDATA%\Programs\CyUrium`. L’assistant permet de choisir un autre dossier accessible en écriture ; Program Files n’est pas imposé.
2. Pour l’édition portable, extrayez tout le `-portable.zip` dans un dossier accessible en écriture et lancez `CyUrium.exe`. Le profil local est `UserData/profile` ; gardez aussi `_cyinstall/` lors des déplacements.
   Conservez `engine/`, `sdk/`, les ressources et les notices à côté de l’exécutable.
3. Désinstallez l’édition installée depuis les paramètres Windows. Le profil du navigateur est conservé.

Les paquets 0.5.0 corrigés réutilisent les binaires applicatifs d’origine. Les installations existantes gardent leur emplacement, y compris l’ancien dossier `CyUrium-CyInstaller`. Pour le changer, suivez la [migration avec conservation des données](docs/releases.md#corriger-une-installation-existante-avec-suffixe), sans renommer le dossier. La version applicative restant identique, une recherche de mise à jour ordinaire ne propose pas cette correction de paquetage.

L’installateur Windows n’est pas signé Authenticode. Les mises à jour utilisent le mode GitHub de CyInstaller (HTTPS/SHA-256), sans signature d’éditeur.

Le paquet Windows embarque Gecko et le compagnon CyMCPSDK natif, sans runtime
Python ni Firefox installé. Un pilote GPU compatible est nécessaire.
Android et Meta Quest restent dans le projet distinct
CyVR_Urium.

## Sources, compilation et bibliothèques nécessaires

<details>
<summary>Prérequis et commandes de compilation</summary>

Utiliser **Python 3**, **CMake 3.24+** et un compilateur C++20. Sous Windows,
installer les **outils C++ de Visual Studio 2022**, le **Windows SDK**,
**CMake/Ninja** et **7-Zip**. macOS demande les outils en ligne de commande Xcode ;
Linux demande les bibliothèques de développement X11/Wayland. Le module HTTP
du SDK natif demande aussi les fichiers de développement libcurl sous Linux/macOS.
Sous Windows, le script compile les sources épinglées de libcurl avec TLS Schannel
et le runtime C++ statique.

```sh
git clone https://github.com/MrMybal/CyUrium.git
cd CyUrium
python tools/build.py
python tools/build.py --run
```

Utiliser `python tools/build.py --configuration Debug` pour compiler en mode
Debug, ou `python tools/build.py --core-only` pour le modèle et les tests du cœur.
Le runtime C++ Windows est lié statiquement. Les scripts téléchargent les archives
officielles, vérifient les empreintes verrouillées et préparent les runtimes et licences.

| Plateforme | Sortie | Rendu d’interface préféré |
| --- | --- | --- |
| Windows x64 | `dist/windows/CyUrium/` | Direct3D 12 |
| macOS | `dist/macos/CyUrium.app` | Metal |
| Linux | `dist/linux/CyUrium/` | Vulkan |

macOS dispose d’une cible CMake et d’une matrice CI, mais son exécution
n’a pas été validée localement. Wayland natif ne fournit pas les coordonnées
globales nécessaires au déplacement des onglets ; X11 est préféré lorsqu’il
est disponible, sauf choix explicite d’un pilote SDL.

Dépendances Debian/Ubuntu :

```sh
sudo apt install build-essential cmake ninja-build pkg-config libcurl4-openssl-dev libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev libxi-dev libxss-dev libxkbcommon-dev libwayland-dev wayland-protocols libegl1-mesa-dev libdrm-dev libgbm-dev libdecor-0-dev
```

Le moteur Windows provient de la distribution officielle Firefox ESR verrouillée.
Le lanceur Mozilla démarre l’application XUL et le profil propres à CyUrium ;
l’interface visible appartient à CyUrium. Déplacer un onglet web change le parent
de sa surface native et conserve le document, sans recopier le rendu web par la mémoire CPU.

La compilation exécute les tests natifs. Les vérifications supplémentaires incluent
`python tools/test_web.py`, `python tools/test_services.py`,
`python tools/test_adblock.py`, `python tools/test_sdk.py` et
`python tools/test_assistant.py`. Les scénarios avec le moteur réel demandent
un bureau, un GPU et le réseau. `--metrics` mesure uniquement le processus
d’interface, sans les processus Gecko ni la mémoire GPU.

Les mises à jour utilisent le dépôt public `MrMybal/CyUrium` en mode GitHub explicite : HTTPS et SHA-256, sans signature d’éditeur. Chaque installation ou copie portable utilise son moteur `_cyinstall/`, sans compte ni jeton GitHub. La migration depuis Inno passe par le premier nouveau setup exécuté manuellement. Les anciens ZIP utilisaient le profil système : son transfert vers `UserData/profile` reste explicite.
Consulter le [guide de publication](docs/releases.md) avant de préparer des
paquets de release ou de distribuer les sources correspondantes.

</details>

### CLI natif et MCP

Activez le service local dans **Paramètres > Système** avant de connecter des
clients externes. La lecture est autorisée par défaut ; le contrôle du navigateur
a son propre réglage. Le panneau Conversation fonctionne sans accès externe.

```powershell
.\dist\windows\CyUrium\CyUriumCLI.exe --help
.\dist\windows\CyUrium\CyUriumCLI.exe list
.\dist\windows\CyUrium\CyUriumCLI.exe describe bookmarks_add
.\dist\windows\CyUrium\CyUriumCLI.exe invoke browser_state
.\dist\windows\CyUrium\CyUriumCLI.exe mcp
```

Utilisez `--profile DIR` pour choisir une instance, `--client NOM` pour une
identité de script persistante et `--args-file FICHIER` pour les arguments JSON.
Les lectures compatibles du profil enregistré acceptent `--offline`. Le
[guide SDK](docs/sdk.md) décrit les jobs durables, l’annulation, les outils distants
autorisés et l’entrée existante `CyUrium.exe --mcp`.

### Présentation locale

Le showcase est [disponible sur GitHub Pages](https://mrmybal.github.io/CyUrium/?lang=fr)
et peut aussi être généré localement comme un dossier statique complet. Sa
publication sur GitHub Pages est une opération distincte, déclenchée manuellement.

Compiler la présentation complète anglais/français, avec captures locales et guides HTML :

```sh
python -m pip install -r tools/requirements-showcase.txt
python tools/build_showcase.py
python -m http.server 8767 --bind 127.0.0.1 --directory dist
```

Ouvrir `http://127.0.0.1:8767/website/index.html?lang=fr`. Consulter le
[guide de compilation et d’aperçu du showcase (anglais)](website/README.md).
Le site généré se copie aussi comme un dossier complet, sans service d’hébergement.


---

## Licence

Le code original de CyUrium, sa documentation et les visuels du propriétaire
utilisent la [GNU GPL version 3 uniquement](LICENSE), selon le périmètre de
[NOTICE](NOTICE). Les composants tiers conservent leurs conditions.

### Bibliothèques tierces

| Bibliothèque · sources | Licence · texte | Utilisation / périmètre |
| --- | --- | --- |
| [Dear ImGui 1.92.5-docking](https://github.com/ocornut/imgui/tree/v1.92.5-docking) | [MIT](https://github.com/ocornut/imgui/blob/v1.92.5-docking/LICENSE.txt) | Interface native, saisie et rendu multifenêtre. |
| [SDL 3.2.28](https://github.com/libsdl-org/SDL/tree/release-3.2.28) | [zlib](https://github.com/libsdl-org/SDL/blob/release-3.2.28/LICENSE.txt) | Fenêtres, événements et abstraction GPU. |
| [Snapshot CyUI](third_party/cyui/README.md) | [MIT](third_party/cyui/LICENSE) | Thèmes, DPI et contrôles de réglages embarqués ; pas toute la bibliothèque applicative. |
| [nlohmann JSON 3.12.0](https://github.com/nlohmann/json/tree/v3.12.0) | [MIT](third_party/json/LICENSE.MIT) | Données JSON et protocoles natifs. |
| [Gecko ESR 153.7.0](engine/runtime.lock.json) | [MPL-2.0](engine/MPL-2.0.txt) et notices des composants embarqués | Moteur web Windows, distribué avec les notices tierces Mozilla. |
| [uBlock Origin 1.75.0](https://github.com/gorhill/uBlock/tree/1.75.0) | [GPL-3.0-only et notices des composants](engine/BUNDLED_EXTENSIONS.md) | Extension distincte signée par Mozilla, avec ses sources lisibles et notices des listes de filtres. |
| [CyMCPSDK 0.7.5](https://github.com/MrMybal/CyMCPSDK) | [MIT](third_party/cymcpsdk/LICENSE) | Registre natif, CLI/MCP, ressources et fournisseurs de conversation. |
| [libcurl 8.23.0](https://curl.se/libcurl/) | [Licence curl](LICENCES/curl.txt) | HTTP(S) du SDK ; sources épinglées compilées avec TLS Schannel sous Windows. |
| [cpp-httplib / PicoSHA2](third_party/cymcpsdk/THIRD_PARTY_NOTICES.md) | MIT | Transport HTTP local et empreintes, embarqués dans CyMCPSDK. |
| [markdown-it-py 4.2.0](https://github.com/executablebooks/markdown-it-py) / [mdurl 0.1.2](https://github.com/executablebooks/mdurl) | [MIT](https://github.com/executablebooks/markdown-it-py/blob/master/LICENSE) / [MIT](https://github.com/executablebooks/mdurl/blob/master/LICENSE) | Export des guides lors de la compilation du showcase uniquement ; aucun des deux ne s’exécute dans le site statique ou le navigateur. |
| [CyInstaller 0.1.0](https://github.com/MrMybal/CyInstaller) | MIT | Release officielle ; empreintes et révision source dans `.cyinstaller/engine.lock.json`. |
| [Inno Setup 7.1.1](https://github.com/jrsoftware/issrc/tree/is-7_1_1) | [Licence Inno Setup](LICENCES/Inno-Setup.txt) | Ancien installateur 0.4.0 publié uniquement. |
| [Roboto Medium](https://github.com/ocornut/imgui/tree/v1.92.5-docking/misc/fonts) | [Apache-2.0](assets/Roboto-LICENSE.txt) | Police d’interface embarquée. |

Ce tableau est un index des composants principaux. Conserver les
[notices tierces complètes](THIRD_PARTY_NOTICES.md), `licenses/`, `LICENCES/`,
les notices Gecko et les sources/notices de l’extension livrées dans le paquet.
Le [verrou du SDK](sdk/cymcpsdk.lock.json) conserve la révision native et ses empreintes. Les outils de release utilisent la bibliothèque standard Python et le moteur CyInstaller vérifié.

## Références et liens

- [Dépôt des sources](https://github.com/MrMybal/CyUrium) · [Suivi des problèmes](https://github.com/MrMybal/CyUrium/issues).
- [Notes de version](VERSION.fr.md) · [Releases](https://github.com/MrMybal/CyUrium/releases).
- [Showcase en ligne](https://mrmybal.github.io/CyUrium/?lang=fr) · [Compilation et aperçu local (anglais)](website/README.md).
- [Architecture](docs/architecture.md), [SDK / MCP](docs/sdk.md) et [préparation des versions](docs/releases.md) — guides techniques en français.
