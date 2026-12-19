<p align="center">
  <img src="assets/logo.png" width="96" alt="Logo de Quota-Tray">
</p>

<h1 align="center">Quota-Tray</h1>

<p align="center">
  Vois ce qu'il te reste de <b>Claude</b> et de <b>ChatGPT</b>, juste à côté de l'horloge Windows.<br>
  Une petite icône à deux barres, les heures de reset, et un son discret quand ton quota revient. Windows 10 et 11.
</p>

<p align="center">
  <a href="https://github.com/Sokenzane/Quota-Tray/releases/latest"><img src="https://img.shields.io/github/v/release/Sokenzane/Quota-Tray?label=t%C3%A9l%C3%A9charger" alt="Dernière version"></a>
  <a href="https://github.com/Sokenzane/Quota-Tray/actions/workflows/build.yml"><img src="https://github.com/Sokenzane/Quota-Tray/actions/workflows/build.yml/badge.svg" alt="Compilation"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-GPL--3.0-blue" alt="Licence : GPL-3.0"></a>
</p>

<p align="center">
  <a href="https://github.com/Sokenzane/Quota-Tray/releases/latest/download/QuotaTray.zip"><b>Télécharger QuotaTray.zip</b></a>
  &nbsp;·&nbsp; <a href="README.md">Read in English</a>
</p>

<p align="center">
  <img src="docs/icon-states.png" width="640" alt="L'icône dans ses différents états, sur une barre des tâches sombre et claire">
</p>

## Sommaire

- [Pourquoi Quota-Tray ?](#pourquoi-quota-tray-)
- [Téléchargement](#téléchargement)
- [Premier lancement](#premier-lancement)
- [Lire l'icône](#lire-licône)
- [Connecter Claude Code](#connecter-claude-code)
- [Origine des chiffres](#origine-des-chiffres)
- [Sécurité et confidentialité](#sécurité-et-confidentialité)
- [Langue](#langue)
- [Réglages et fichiers](#réglages-et-fichiers)
- [Ligne de commande](#ligne-de-commande)
- [Logos](#logos)
- [Lancer ou compiler depuis les sources](#lancer-ou-compiler-depuis-les-sources)
- [Dépannage](#dépannage)
- [Contribuer](#contribuer)
- [Licence](#licence)

## Pourquoi Quota-Tray ?

Les deux services limitent ton usage sur une fenêtre de 5 heures et une fenêtre de 7 jours, et tu ne le découvres qu'en butant dessus. Quota-Tray garde la réponse à portée de regard :

- **Deux barres dans une icône** : celle du haut est Claude (point orange), celle du bas est ChatGPT (point vert). Elles se vident quand ton quota baisse.
- **Au survol** : les chiffres exacts et les heures de reset.
- **Au clic** : une petite fenêtre avec les deux fenêtres de chaque service.
- **Son discret et icône qui clignote** à l'instant où une fenêtre se renouvelle, et un son plus doux quand tu passes sous 10 %.
- **Léger et privé** : aucun accès réseau, aucun compte, aucun mot de passe. Il ne lit que deux petits fichiers locaux.

## Téléchargement

**[Télécharger QuotaTray.zip](https://github.com/Sokenzane/Quota-Tray/releases/latest/download/QuotaTray.zip)**, décompresse-le où tu veux (par exemple `C:\Tools\QuotaTray`) et lance `QuotaTray.exe`. Pas d'installateur, pas de droits administrateur, rien d'autre à installer. Les notes de version et les versions précédentes sont sur la page [Releases](https://github.com/Sokenzane/Quota-Tray/releases), avec le SHA-256 de chaque zip (voir [SECURITY.md](SECURITY.md#verifying-a-download)).

> L'exe n'est pas signé : Windows SmartScreen peut afficher *« Windows a protégé votre ordinateur »*. Clique sur **Informations complémentaires**, puis **Exécuter quand même**. Certains antivirus se méfient aussi des applications empaquetées de cette façon. Dans le doute, [compile-le toi-même](#lancer-ou-compiler-depuis-les-sources) : tout le code source est ici.

## Premier lancement

1. Lance `QuotaTray.exe`. L'icône apparaît près de l'horloge. Si tu ne la vois pas, Windows l'a peut-être rangée sous la flèche **^** : glisse-la sur la barre des tâches pour qu'elle reste visible.
2. **Survole** l'icône pour les chiffres, **clique** dessus pour la fenêtre de détail.
3. **Clic droit** pour le menu :

| Entrée du menu | Effet |
|---|---|
| Détails | Ouvre la fenêtre de détail (comme un clic gauche) |
| Actualiser | Relit les données tout de suite |
| Son | Active ou coupe les sons |
| Lancer au démarrage de Windows | Lance Quota-Tray à chaque ouverture de session |
| Connecter Claude Code... | Réglage unique pour obtenir les chiffres de Claude, voir [plus bas](#connecter-claude-code) |
| Langue | Automatique, English ou Français |
| Ouvrir le dossier des réglages | Ouvre le dossier où Quota-Tray garde ses fichiers |
| Quitter | Ferme l'application |

Les chiffres de ChatGPT apparaissent tout seuls dès que tu as utilisé Codex. Pour Claude, fais la [connexion](#connecter-claude-code) une fois.

## Lire l'icône

- **Couleur d'une barre** : verte au-dessus de 50 % restant, ambre de 50 % à 20 %, rouge en dessous de 20 %.
- **Quelle fenêtre ?** Chaque barre montre la fenêtre qui te limitera en premier : la plus basse entre les 5 heures et les 7 jours.
- **Barre grise** : pas encore de donnée pour ce service.
- **Reset** : quand une fenêtre se renouvelle, l'icône clignote en blanc et jaune pendant 10 secondes et un petit « tu-tut » montant retentit.
- **Quota bas** : quand une fenêtre passe sous 10 %, un « tut-tu » descendant plus doux retentit, une seule fois par fenêtre.
- **Infobulle** : deux lignes, une par service, par exemple `Claude 5h 72 % (21:40) · 7j 61 % (lun. 08:00)` : quota restant et heure de reset de chaque fenêtre. Si la donnée a plus de 6 heures, l'infobulle le signale.

Une fenêtre dont l'heure de reset est passée compte de nouveau pour 100 %.

## Connecter Claude Code

Claude ne donne son quota qu'à Claude Code, par sa *barre d'état*. Quota-Tray s'y branche en un clic :

1. Clic droit sur l'icône, puis **Connecter Claude Code...**
2. Confirme. Quota-Tray ajoute une barre d'état dans le `settings.json` de Claude Code (une sauvegarde est faite avant). Si tu as déjà une barre d'état, elle est conservée et affichée à côté de celle de Quota-Tray.
3. Relance Claude Code. La barre de Claude se remplit après la première réponse de Claude Code dans une session.

Claude Code ne fournit ces chiffres que pour les abonnements Claude.ai, et seulement après sa première réponse d'une session : la barre de Claude reste donc grise tant que tu n'as pas utilisé Claude Code.

Tu peux aussi le faire depuis un terminal (voir [Ligne de commande](#ligne-de-commande)) : `QuotaTray.exe --install-statusline --apply`.

## Origine des chiffres

- **ChatGPT** : Codex écrit ton usage et les heures de reset dans ses fichiers de session locaux (`%USERPROFILE%\.codex\sessions`). Quota-Tray lit la fin du plus récent. Les chiffres se mettent à jour quand tu utilises Codex.
- **Claude** : Claude Code transmet son usage et les heures de reset à la commande de la barre d'état, qui les enregistre dans `%LOCALAPPDATA%\QuotaTray\claude.json`. Les chiffres se mettent à jour quand tu utilises Claude Code.
- **Rien d'autre** : aucun accès réseau, et Quota-Tray n'ouvre jamais tes fichiers d'identifiants (`auth.json`, `.credentials.json`) ni tes conversations. L'utiliser ne consomme aucun quota.

L'application relit les données toutes les 20 secondes, et pile à la prochaine heure de reset connue.

## Sécurité et confidentialité

- **Pas de réseau, pas de compte** : Quota-Tray ne se connecte jamais à Internet et ne demande aucune connexion. Il n'ouvre pas tes fichiers d'identifiants (`auth.json`, `.credentials.json`) et ne garde rien de tes conversations : seulement des pourcentages et des heures de reset.
- **Tes réglages Claude Code sont protégés** : avant la première modification, `settings.json` est copié dans `settings.json.bak-quota-tray`, et cette sauvegarde d'origine n'est jamais écrasée. Le nouveau fichier est écrit d'un seul coup, il ne peut donc jamais rester à moitié écrit. Une barre d'état existante n'est remplacée qu'avec ton accord, et tu peux la garder.
- **Compilation transparente** : le zip de chaque version est compilé par GitHub Actions à partir du code source tagué, avec des versions de dépendances fixes, et son SHA-256 est indiqué sur chaque release. L'exe n'est pas signé, voir [Téléchargement](#téléchargement).
- **Un problème ?** Signale-le en privé, voir [SECURITY.md](SECURITY.md).

## Langue

Quota-Tray suit la langue d'affichage de Windows : **français** si Windows est en français, **anglais** sinon. Pour choisir, clic droit sur l'icône > **Langue** ; ton choix est retenu. Tu peux aussi la forcer pour un lancement avec `QuotaTray.exe --lang=en` ou `--lang=fr`.

Envie d'ajouter ta langue ? C'est un seul bloc de texte à traduire, voir [CONTRIBUTING.md](CONTRIBUTING.md#add-a-language).

## Réglages et fichiers

Tout est gardé dans `%LOCALAPPDATA%\QuotaTray` (menu > **Ouvrir le dossier des réglages**) :

| Fichier | Contenu |
|---|---|
| `config.json` | Tes réglages : son activé ou non, langue |
| `claude.json` | Le dernier quota Claude reçu de Claude Code |
| `chain.txt` | Ton ancienne barre d'état Claude Code, si tu as choisi de la garder |
| `logos\` | Images de logos facultatives, voir [Logos](#logos) |
| `error.log` | Écrit seulement si l'application plante |

En dehors de ce dossier, Quota-Tray n'écrit que là où tu le lui demandes : le `settings.json` de Claude Code quand tu le connectes (sauvegarde : `settings.json.bak-quota-tray`) et un petit `Quota-Tray.vbs` dans ton dossier Démarrage de Windows si tu actives **Lancer au démarrage de Windows**. Supprime le dossier pour tout réinitialiser ; pour désinstaller, désactive *Lancer au démarrage de Windows*, supprime le dossier de l'application et, si tu as connecté Claude Code, remets la barre d'état depuis la sauvegarde.

Variables d'environnement facultatives : `QUOTA_TRAY_DATA_DIR` (dossier des réglages), `QUOTA_TRAY_CODEX_DIR` (dossier des sessions Codex).

## Ligne de commande

| Option | Effet |
|---|---|
| `--demo` | Données fictives, avec un reset de Claude 8 secondes après le lancement : pratique pour voir et entendre un reset |
| `--lang=en` ou `--lang=fr` | Force la langue pour ce lancement |
| `--test-sound reset` ou `low` | Joue un son puis quitte |
| `--install-statusline` | Montre comment Claude Code serait connecté, ne change rien |
| `--install-statusline --apply` | Connecte Claude Code (refuse si une barre d'état existe déjà) |
| `--install-statusline --apply --chain` | Connecte Claude Code et conserve ta barre d'état existante |
| `--statusline` | Le point d'accroche appelé par Claude Code, pas fait pour être lancé à la main |
| `--version` | Affiche la version |

L'application empaquetée n'a pas de fenêtre de console : lance les options qui affichent quelque chose (`--install-statusline`, `--version`) depuis les sources, ou utilise le menu de l'icône.

## Logos

Le projet ne fournit pas les logos de Claude et de ChatGPT, qui appartiennent à leurs propriétaires. Pour les voir dans la fenêtre de détail, crée un dossier `logos` dans le dossier des réglages et ajoute deux images PNG à fond transparent, nommées exactement `claude.png` et `chatgpt.png`. Les deux doivent être présentes. Elles s'affichent en silhouette claire (les couleurs d'origine ne sont pas conservées). L'icône de la barre des tâches utilise toujours les points colorés : à 16 ou 24 pixels, un logo serait illisible.

## Lancer ou compiler depuis les sources

Il faut Python 3 pour Windows (le lanceur `py`).

- **Lancer** : double-clique sur `run.bat`. Il installe les deux dépendances (`pystray`, `Pillow`) au premier lancement, puis démarre l'application sans console. Les options sont transmises, par exemple `run.bat --demo`.
- **Tester** : `py -3 -m pip install -r requirements-dev.txt`, puis `py -3 -m pytest`.
- **Compiler l'exe** : double-clique sur `build.bat`. Il utilise PyInstaller et produit `dist\QuotaTray\QuotaTray.exe` et `dist\QuotaTray.zip`.
- **Images** : `py -3 tools/make_assets.py` redessine l'icône de l'application, le logo et l'aperçu ci-dessus à partir du code de l'icône.

## Dépannage

| Problème | À essayer |
|---|---|
| Je ne vois pas l'icône | Clique sur la flèche **^** près de l'horloge et glisse l'icône sur la barre des tâches |
| La barre de ChatGPT est grise | Utilise Codex une fois : le quota est écrit dans ses fichiers de session |
| La barre de Claude est grise | Utilise **Connecter Claude Code...**, relance Claude Code, envoie un message. `claude.json` doit apparaître dans le dossier des réglages. Claude Code ne fournit les chiffres que pour les abonnements |
| L'application ne démarre pas ou disparaît | Ouvre le dossier des réglages et lis `error.log` ; ouvre une [issue](https://github.com/Sokenzane/Quota-Tray/issues/new/choose) avec son contenu (retire ce qui est personnel) |
| Pas de son | Vérifie **Son** dans le menu et le volume de Windows. `QuotaTray.exe --test-sound reset` le teste |
| Les chiffres semblent anciens | L'infobulle indique l'âge de la donnée. Claude se met à jour quand tu utilises Claude Code, ChatGPT quand tu utilises Codex |

## Contribuer

Les rapports de bug, idées et pull requests sont les bienvenus. Voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Quota-Tray est un logiciel libre, publié sous [licence publique générale GNU v3.0](LICENSE).
Tu peux l'utiliser, l'étudier, le partager et le modifier ; les versions modifiées que tu distribues doivent rester open source sous la même licence et citer le projet d'origine.

Copyright © 2026 [Sokenzane](https://github.com/Sokenzane).

Composants tiers : voir [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Quota-Tray est un projet indépendant. Il n'est ni affilié, ni approuvé, ni sponsorisé par Anthropic ou OpenAI. Claude et ChatGPT sont des marques de leurs propriétaires respectifs ; elles ne servent ici qu'à dire de quel service parle un chiffre.
