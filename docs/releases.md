# Distribution et migration vers CyInstaller

[README anglais](../README.md) · [README français](../README.fr.md)

CyUrium **0.5.0** utilise CyInstaller **0.1.0**, révision
`410d520f2f7298f61f8046b27d1e7ce0f338a37a`. Les moteurs Windows x64 et Linux x64
proviennent de cette release. Leurs archives et exécutables sont verrouillés par
SHA-256 dans `.cyinstaller/engine.lock.json` et vérifiés avant exécution.

## Contrat et données conservées

- Identité permanente : `mrmybal.cyurium`.
- Dépôt de distribution public : `MrMybal/CyUrium`, sans changement de visibilité.
- Dossier utilisateur proposé : `{programs}/CyUrium`, soit
  `%LOCALAPPDATA%\Programs\CyUrium` sous Windows et `~/.local/opt/CyUrium`
  sous Linux. Le parent `{programs}` est conservé.
- `install.allow_custom_dir: true` : l'assistant accepte un autre emplacement
  accessible en écriture. Program Files n'est pas imposé.
- Profil Windows existant : `%APPDATA%\CyUrium\CyUrium`, conservé.
- Profil Linux SDL existant : `$XDG_DATA_HOME/CyUrium/CyUrium`, ou
  `~/.local/share/CyUrium/CyUrium`, déclaré parmi les données complémentaires.
- Les chemins `--profile` choisis explicitement restent utilisables. Ils ne sont
  ni déplacés ni ajoutés aux catégories de suppression du programme.
- Aucun fichier du programme n'est déclaré mutable. Les projets et documents
  restent hors du payload géré.

## Mode GitHub sans clé

```json
"signing": { "mode": "github" }
```

Le moteur utilise le dépôt configuré, HTTPS et les empreintes SHA-256 de release.
Il n'y a **aucune signature cryptographique d'éditeur**, aucune clé à générer,
aucun argument `--key`, ni workflow de signature. Ce mode dépend de la confiance
accordée au compte GitHub et à son dépôt ; une empreinte publiée avec un fichier
n'est pas une attestation indépendante de son éditeur. Les exécutables Windows
ne sont pas signés Authenticode.

Les assets publics sont consultables sans compte GitHub. Aucun jeton n'est
embarqué dans CyUrium. L'accès Git du mainteneur sert uniquement à obtenir le
moteur privé et à publier ; il reste sur sa machine.

L'absence de `signing.mode` signifierait encore Ed25519. Une installation ayant
adopté Ed25519 ou une autorité racine refuse la rétrogradation ordinaire vers
GitHub. Les anciennes releases publiques 0.3/0.4 utilisaient Inno et n'avaient
pas établi cette confiance CyInstaller. Les essais locaux Ed25519 de 0.4.1
n'ont pas été distribués ; leurs copies doivent être remplacées explicitement
par un setup/archive GitHub distinct, après sauvegarde des données.

## Adaptateur applicatif

Toutes les commandes passent par `_cyinstall/cyinstall` et `cyinstall-ui` de
l'installation ou de la copie portable courante, avec `.exe` sous Windows.
Le navigateur ne choisit ni ne télécharge ni ne remplace lui-même les payloads.
Les vérifications et le retour arrière appartiennent au moteur.

L'adaptateur lance ses processus dans un travailleur annulable, analyse le
résultat JSON final et conserve les erreurs. Une recherche manuelle omet
`--auto` ; l'automatique respecte les réglages enregistrés du moteur.

`startup` précède `confirm`. Sous Windows, la confirmation attend le profil,
plusieurs frames natives et les services Gecko. La préversion Linux confirme
son interface native ; elle n'annonce pas un Gecko absent comme opérationnel.
Le code `103` ouvre la fenêtre de retour arrière et déclenche une sortie normale
seulement après lancement réussi du relais.

**Ouvrir CyInstaller** lance `update ui --wait-pid PID --relaunch`. Ouvrir cette
fenêtre laisse le navigateur utilisable ; **Plus tard** permet de continuer.
L'acceptation demande une fermeture normale avec sauvegarde des sessions et
réglages. La relance conserve les profils personnalisés et traite
`--cy-updated-from`.

## Copies portables autonomes

Utiliser le véritable `CyUrium-VERSION-PLATEFORME-portable.zip`, jamais le
`-portable-payload.zip` réservé au moteur. Extraire toute l'archive dans un
nouveau dossier accessible en écriture.

- `_cyinstall/portable.json`, le reçu relatif et `app-install.json` sont produits
  par CyInstaller ; l'application n'en fabrique pas.
- Le profil local est `UserData/profile`, incluant réglages, conversations,
  sessions, permissions, données Gecko et options SDK.
- `profiles/` est également conservé pour les profils supplémentaires.
- Les dossiers relatifs sont résolus depuis la vraie racine de cette copie.
  Les traversées et liens sortant de cette racine sont refusés.
- Chaque copie utilise son propre état et son propre updater, même après
  déplacement du dossier. Aucune installation globale n'est sélectionnée.

Les données DPAPI Windows restent liées au compte Windows : déplacer le dossier
sur la même machine fonctionne ; changer de machine ou de compte ne garantit
pas le déchiffrement des anciennes conversations et sessions. Linux utilise les
protections de fichiers de son compte utilisateur.

## Première migration depuis Inno ou une copie portable

1. Fermer l'ancienne édition et sauvegarder son profil hors des dossiers du
   programme. Vérifier la sauvegarde avant toute migration.
2. Pour une installation, vérifier la procédure de désinstallation de l'ancienne
   édition en conservant son profil. Si elle occupe déjà le dossier normal
   `CyUrium`, la désinstaller avant de lancer le nouveau setup connu et vérifier
   que la cible est disponible. Un dossier occupé est refusé : ne pas le
   contourner avec un suffixe ou en supprimant des fichiers non identifiés.
   L'ancien updater ne peut authentifier automatiquement cette transition.
3. Pour un ancien ZIP, extraire le nouveau portable dans un dossier distinct.
   L'ancien ZIP utilisait le profil système : copier explicitement le profil
   sauvegardé dans `UserData/profile` si l'on veut reprendre ses données.
4. Vérifier favoris, sessions, conversations et droits SDK. Ne pas ouvrir deux
   éditions simultanément sur le même profil.
5. Garder l'ancien installateur et la sauvegarde jusqu'à validation. Si l'ancienne
   édition reste dans un autre dossier, vérifier que son désinstalleur ne peut
   retirer la nouvelle installation ni ses données partagées. Aucun ancien
   désinstalleur ou nettoyage destructif n'est exécuté automatiquement.

Une édition déjà gérée utilise son moteur. Une édition gérée incomplète demande
une réparation ou un setup/archive de confiance ; une copie brute de l'exécutable
CyInstaller ne constitue pas une installation.

## Corriger une installation existante avec suffixe

La correction du paquetage 0.5.0 remplace seulement la valeur proposée aux
**nouvelles** installations : `CyUrium`, avec choix d'un autre dossier possible.
Elle réutilise les exécutables et bibliothèques déjà validés, sans changer la
version, l'identité, la confiance GitHub, les données ni les droits SDK.
Les moteurs conservent leurs noms techniques et le dossier `_cyinstall/`.

Une installation déjà gérée dans `CyUrium-CyInstaller` ou dans un emplacement
personnalisé continue de fonctionner à cette adresse. Une réparation ou une mise
à jour ne la déplace pas. La recherche ordinaire compare les versions : elle ne
propose donc pas automatiquement ces nouveaux paquets de même version.

Pour adopter volontairement un autre emplacement :

1. Fermer CyUrium, son compagnon et son updater. Sauvegarder et vérifier le profil
   et les éventuels profils personnalisés **hors** des deux dossiers programme.
2. Désinstaller l'édition gérée avec son désinstalleur enregistré en conservant
   les catégories **configuration et données**. Ne pas renommer son dossier,
   modifier le registre ou fabriquer/réécrire un reçu CyInstaller.
3. Vérifier que la cible `CyUrium` (ou le dossier choisi) est disponible, puis
   lancer le setup corrigé pour le même compte et le même périmètre utilisateur.
   Si elle contient des fichiers inconnus, identifier leur propriétaire avant
   de poursuivre ; aucun nouveau suffixe n'est ajouté pour contourner ce refus.
4. Ouvrir le même profil et vérifier favoris, sessions, conversations, permissions
   et réglages SDK. Conserver la sauvegarde et l'ancien installateur jusqu'à
   validation. Les profils externes explicitement choisis ne sont pas déplacés.

Les portables gardent leur parcours distinct : extraction dans un nouveau
dossier et transfert explicite du profil local, ou déplacement de la copie
complète avec son moteur. Ne pas utiliser la désinstallation d'une édition
installée pour déplacer une copie portable.

## Compiler et configurer

```powershell
python tools/fetch_cyinstaller.py
python tools/build.py
```

`fetch_cyinstaller.py --archive CHEMIN` vérifie aussi une archive déjà téléchargée.
Le mainteneur peut sinon compiler le commit verrouillé avec
`python tools/build_cyinstaller.py --source D:\_Project\CyInstaller` et fournir
explicitement son moteur local au paquetage.

La CLI et le SDK CyUrium sont compilés depuis leurs sources. Le SDK reste en
0.7.5 (`35d2d4f`), avec son verrou de provenance. Le profil Free reste désactivé
et les choix lecture/contrôle enregistrés sont préservés.

Pour Linux, compiler dans un WSL existant ou une machine Ubuntu 24.04+ avec
CMake, Ninja/Make, g++, libcurl et les dépendances X11/Vulkan. Cette édition est
une **préversion d'interface sans rendu Gecko**, pas un navigateur Linux complet.

## Produire les releases localement

```powershell
python tools/release.py configure --version 0.5.0 --signing-mode github
python tools/build.py
python tools/release.py package --output dist/releases/0.5.0-win --platform win-x64
```

Sous Linux, utiliser le moteur Linux vérifié et `--source dist/linux/CyUrium`
avec `--platform linux-x64`. La recette produit `.run`, `.deb`, ZIP portable et
payload portable. Le `.deb` est installé/mis à jour par APT à partir du fichier
local GitHub vérifié ; aucun dépôt APT éditeur n'est ajouté.

Publier tous les assets générés : setups hors ligne et websetups, ZIP complets,
payloads installés et portables, moteurs par plateforme, `cyinstaller.json`,
`update.json`, `SHA256SUMS.txt`, sources et export HTML hors ligne.

Les sorties Windows/Linux sont préparées séparément, puis rassemblées après
comparaison de leur manifeste. `cyinstall release-manifest` génère le
`update.json` commun depuis ces assets. Les empreintes sont recalculées sur
l'ensemble final. Aucun `.sig` n'est annoncé en mode GitHub.

Pour une correction de paquetage seule, **ne pas relancer `configure --version`
ni `build.py`** : réutiliser `dist/windows/CyUrium` et `dist/linux/CyUrium`
validés. Exécuter seulement `release.py package` par plateforme dans de nouveaux
dossiers, puis `assemble_release.py`. Sous WSL, produire le `.deb` sur le système
de fichiers Linux natif pour préserver les permissions de son dossier `DEBIAN`.
Comparer les fichiers des payloads aux archives publiées avant tout remplacement.
Régénérer aussi les portables, qui embarquent le manifeste, les sources et l'export
HTML de la documentation, puis recalculer `SHA256SUMS.txt` sur l'ensemble final.
En mode GitHub, aucun fichier de signature n'est créé. Conserver le tag applicatif
publié et indiquer la révision de correction du paquetage dans les notes de release.

Le test `tools/test_install_locations.py --release DOSSIER_CORRIGE
--baseline DOSSIER_ORIGINAL --work-dir NOUVEAU_DOSSIER` exerce les vrais setups
dans le bac à sable officiel : valeur par défaut sans `--dir`, destination
personnalisée, démarrage, raccourcis/désinstallation, réparation de même version,
ancien emplacement suffixé et réinstallation contrôlée avec profil conservé.
Sous Linux, utiliser une session X11 ou `xvfb-run` pour le démarrage natif.
Le `.deb` conserve sa disposition native gérée par APT ; ses recherches et
réparations en ligne se vérifient séparément dans un environnement APT isolé.

Pour une version suivante, synchroniser CMake, métadonnées, changelog, tag et
paquets. Fournir le précédent **update.json CyInstaller** via `--previous` ; un
manifeste de l'ancien updater n'est pas compatible.

## Vérification et limites

Les tests utilisent le bac à sable officiel et de vrais builds 0.4.1/0.5.0 avec
la politique GitHub, sans génération de clé. Ils couvrent les setups, refus d'un
payload altéré, recherches natives, relance, confirmation, données conservées,
retour arrière et deux copies portables déplacées à côté d'une installation.
Le pilote est `tools/test_cyinstaller.py` ; les tests SDK/chat sont séparés.

Linux/macOS n'ont pas d'intégration Gecko native. Seule l'interface Linux x64 est
conditionnée pour cette release ; aucun binaire macOS n'est annoncé. Sous Windows,
CyInstaller peut laisser des dossiers d'installation vides à la désinstallation.

## Publication sans GitHub Actions

Toutes les compilations et vérifications sont locales. Les trois workflows du
dépôt n'écoutent que `workflow_dispatch` ; l'ancien workflow de release est en
outre désactivé dans sa définition. Aucun n'est appelé lors de la publication.
Les commits de release portent `[skip ci]`.
