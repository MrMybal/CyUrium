# Distribution et migration vers CyInstaller

[README anglais](../README.md) · [README français](../README.fr.md)

CyUrium **0.5.0** utilise CyInstaller **0.1.0**, révision
`410d520f2f7298f61f8046b27d1e7ce0f338a37a`. Les moteurs Windows x64 et Linux x64
proviennent de cette release. Leurs archives et exécutables sont verrouillés par
SHA-256 dans `.cyinstaller/engine.lock.json` et vérifiés avant exécution.

## Contrat et données conservées

- Identité permanente : `mrmybal.cyurium`.
- Dépôt de distribution public : `MrMybal/CyUrium`, sans changement de visibilité.
- Installation Windows utilisateur : `{programs}/CyUrium-CyInstaller`.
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
2. Pour une installation, exécuter manuellement le nouveau setup connu dans la
   destination distincte et vide `CyUrium-CyInstaller`. L'ancien updater ne peut
   authentifier automatiquement cette transition.
3. Pour un ancien ZIP, extraire le nouveau portable dans un dossier distinct.
   L'ancien ZIP utilisait le profil système : copier explicitement le profil
   sauvegardé dans `UserData/profile` si l'on veut reprendre ses données.
4. Vérifier favoris, sessions, conversations et droits SDK. Ne pas ouvrir deux
   éditions simultanément sur le même profil.
5. Garder l'ancien programme et la sauvegarde jusqu'à validation. Aucun ancien
   désinstalleur, déplacement ou nettoyage destructif n'est exécuté automatiquement.

Une édition déjà gérée utilise son moteur. Une édition gérée incomplète demande
une réparation ou un setup/archive de confiance ; une copie brute de l'exécutable
CyInstaller ne constitue pas une installation.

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
