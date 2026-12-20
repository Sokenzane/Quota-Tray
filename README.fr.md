<p align="center">
  <img src="https://raw.githubusercontent.com/Sokenzane/Quota-Tray/main/assets/logo.png" width="96" alt="Logo de Quota-Tray">
</p>

<h1 align="center">Quota-Tray</h1>

<p align="center">
  Vois ce qu'il te reste de <b>Claude</b>, de <b>ChatGPT</b> et de <b>Gemini</b>, juste à côté de l'horloge Windows.<br>
  Une petite icône avec le logo et le quota restant de chaque service, les heures de reset, une prévision, et un son discret quand ton quota revient. Windows 10 et 11.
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
  <img src="https://raw.githubusercontent.com/Sokenzane/Quota-Tray/main/docs/icon-styles.png" width="720" alt="Les styles de l'icône : le logo de chaque service avec son pourcentage restant en badge, l'un après l'autre, ou la double barre">
</p>

## Sommaire

- [Pourquoi Quota-Tray ?](#pourquoi-quota-tray-)
- [Téléchargement](#téléchargement)
- [Premier lancement](#premier-lancement)
- [Lire l'icône](#lire-licône)
- [Personnaliser l'icône](#personnaliser-licône)
- [Suivre l'outil actif](#suivre-loutil-actif)
- [Connecter Claude Code](#connecter-claude-code)
- [Gemini](#gemini)
- [Origine des chiffres](#origine-des-chiffres)
- [Sécurité et confidentialité](#sécurité-et-confidentialité)
- [Langue](#langue)
- [Réglages et fichiers](#réglages-et-fichiers)
- [Ligne de commande](#ligne-de-commande)
- [Lancer ou compiler depuis les sources](#lancer-ou-compiler-depuis-les-sources)
- [Dépannage](#dépannage)
- [Contribuer](#contribuer)
- [Crédits](#crédits)
- [Licence](#licence)

## Pourquoi Quota-Tray ?

Ces services limitent ton usage sur une fenêtre de 5 heures et une fenêtre de 7 jours, et tu ne le découvres qu'en butant dessus. Quota-Tray garde la réponse à portée de regard :

- **Une icône pour tous tes services** : le logo de chacun avec son quota restant, l'un après l'autre, ou deux à la fois avec la double barre.
- **Au survol** : les chiffres exacts et les heures de reset.
- **Au clic** : une petite fenêtre avec les deux fenêtres de chaque service et une **prévision** : *« À ce rythme, épuisé vers 15:20 »*.
- **Son discret, notification et icône qui clignote** à l'instant où une fenêtre se renouvelle, et une alerte plus douce quand tu passes sous 10 %.
- **Léger et privé** : Quota-Tray ne se connecte jamais lui-même à Internet, ne demande aucun compte et ne lit jamais tes mots de passe ni tes jetons de connexion.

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
| Services | Affiche ou masque chaque service dans l'icône ; **Mettre en premier** change leur ordre |
| Icône | Logo et pourcentage, ou double barre, une icône par service, et la vitesse de rotation, voir [Personnaliser l'icône](#personnaliser-licône) |
| Son | Active ou coupe les sons |
| Notifications | Active ou coupe les notifications de Windows |
| Alerte quota bas | Quand viennent le son et la notification de quota bas : sous 5, 10 (par défaut) ou 20 % |
| Suivre l'outil actif | L'icône reste sur le service dont tu utilises l'appli ou le terminal, voir [Suivre l'outil actif](#suivre-loutil-actif) |
| Garder un historique | Garde les relevés pour la courbe de la fenêtre de détail (le désactiver demande leur suppression) |
| Lancer au démarrage de Windows | Lance Quota-Tray à chaque ouverture de session |
| Connecter Claude Code... | Réglage unique pour obtenir les chiffres de Claude, voir [plus bas](#connecter-claude-code) |
| Langue | Automatique, English ou Français |
| Ouvrir le dossier des réglages | Ouvre le dossier où Quota-Tray garde ses fichiers |
| Quitter | Ferme l'application |

Chaque service apparaît tout seul dès que son outil est sur ton PC : ChatGPT dès que tu as utilisé Codex, Gemini dès que la CLI Antigravity est installée (voir [Gemini](#gemini)). Pour Claude, fais la [connexion](#connecter-claude-code) une fois.

## Lire l'icône

Par défaut, l'icône montre **un service à la fois** : son logo en grand, avec le quota qu'il te reste dans un petit badge dans le coin. Elle passe au service suivant toutes les 5 secondes.

- **Couleur du chiffre (ou de la barre)** : vert au-dessus de 50 % restant, ambre de 50 % à 20 %, rouge en dessous de 20 %.
- **Quelle fenêtre ?** Le chiffre est celui de la fenêtre qui te limitera en premier : la plus basse entre les 5 heures et les 7 jours.
- **`--`** ou une barre grise veut dire pas encore de donnée.
- **Reset** : quand une fenêtre se renouvelle, l'icône passe à ce service et clignote en jaune pendant 10 secondes, un petit « tu-tut » montant retentit et Windows affiche une notification.
- **Quota bas** : quand une fenêtre passe sous 10 % (ou le seuil que tu as choisi), un « tut-tu » descendant plus doux retentit et une notification le signale, une seule fois par fenêtre.
- **⚠ dans l'infobulle** : à ton rythme actuel, ce service sera épuisé avant son prochain reset.
- **Infobulle** : une ligne par service, par exemple `Claude 5h 72 % (21:40) · 7j 61 % (lun. 08:00)` : quota restant et heure de reset de chaque fenêtre, et l'âge d'une donnée de plus de 6 heures. Windows limite les infobulles à 127 caractères : si les lignes sont plus longues, l'âge disparaît d'abord, puis chaque service n'affiche plus que sa fenêtre limitante. Un `~` devant un chiffre (`~100 %`) signifie que l'heure de reset est passée : le quota est supposé de nouveau plein, mais rien n'a été mesuré depuis (tu as peut-être déjà consommé, par exemple depuis l'appli Claude).
- **Fenêtre de détail** (clic gauche) : toutes les fenêtres de tous les services, le temps restant avant chaque reset, une prévision à ton rythme actuel, une petite courbe des dernières 24 heures (les chiffres supposés n'y entrent pas) et l'âge de la donnée. Pour Claude, elle indique *Dernier relevé du terminal* avec son heure ; une fenêtre absente de ce relevé affiche l'âge de son propre chiffre. Sur un petit écran, elle passe en version compacte (sans prévisions ni courbes) et défile à la molette si besoin. Clique sur le nom d'un service (↗) pour ouvrir sa page d'usage officielle dans ton navigateur (Claude et ChatGPT ; Gemini n'a pas de telle page).

Une fenêtre dont l'heure de reset est passée compte de nouveau pour 100 %.

## Personnaliser l'icône

Clic droit > **Icône** :

| Style | Ce que tu vois |
|---|---|
| **Logo et pourcentage** (par défaut) | Un service à la fois : son logo en grand et son quota restant dans un badge. Fonctionne aussi avec un seul service |
| **Double barre** | Deux services à la fois, chacun avec un point de couleur (orange Claude, vert ChatGPT, bleu Gemini) et une barre qui se vide quand le quota baisse. Avec trois services, l'icône en montre deux, puis le suivant. Avec un seul service, sa fenêtre de 5 heures est en haut et celle de 7 jours en bas |

**Une icône par service** met une icône séparée dans la zone de notification pour chaque service affiché, sans rotation : chacune garde son chiffre et son infobulle, dans le style choisi (avec la double barre, chaque icône montre les fenêtres de 5 heures et de 7 jours de son service). Windows peut ranger les nouvelles icônes dans la zone masquée (^) : fais-les glisser près de l'horloge pour les garder visibles.

La **vitesse de rotation** (3, 5 ou 10 secondes) règle combien de temps chaque service, ou chaque paire, reste affiché quand ils partagent une icône. **Services** masque ceux que tu ne veux pas voir, et **Services > Mettre en premier** change leur ordre.

Les couleurs changent à 50 % et 20 % restant. Pour déplacer ces seuils, règle `warn_threshold` et `critical_threshold` dans `config.json` quand Quota-Tray est fermé. Les chiffres du badge deviennent plus grands et plus gras quand Windows agrandit les icônes (mise à l'échelle de 125 % et plus).

## Suivre l'outil actif

Quand **Suivre l'outil actif** est coché (par défaut), l'icône arrête de tourner et montre le service que tu utilises : l'appli Claude, ChatGPT ou Antigravity, ou un terminal ou un éditeur de code qui fait tourner Claude Code, Codex ou la CLI Antigravity. Elle continue de l'afficher 15 secondes après que tu es passé à autre chose, puis reprend la rotation. Un reset reste prioritaire.

Pour savoir quel outil est devant, Quota-Tray regarde toutes les 2 secondes le nom du programme de la fenêtre au premier plan. Pour un terminal seulement, il lit aussi le titre de la fenêtre ; pour un terminal ou un éditeur de code, il regarde le nom des programmes en cours pour trouver un agent qu'il a lancé (et quand ces agents ont démarré). Tout reste en mémoire : rien n'est enregistré ni envoyé. Une CLI lancée par Node.js n'est reconnue que grâce au titre du terminal (par exemple *Claude Code*).

## Connecter Claude Code

Claude Code transmet le quota à sa *barre d’état*. Voici comment la connecter à Quota-Tray.

1. Clic droit sur l'icône, puis **Connecter Claude Code...**
2. Confirme la modification de `settings.json`. Si tu as déjà une commande de barre d’état, tu peux la garder à côté de celle de Quota-Tray ou annuler. Si tu remplaces une ancienne barre de Quota-Tray, choisis si tu veux garder la commande qu’elle avait enregistrée.
3. Relance Claude Code. Le chiffre de Claude apparaît après la première réponse de Claude Code dans une session.

Claude Code ne fournit ces chiffres que pour les abonnements Claude.ai, et seulement après sa première réponse d'une session : Claude affiche donc `--` tant que tu n'as pas utilisé Claude Code. Ils passent par la barre d'état, qui n'existe que dans Claude Code en terminal (Windows Terminal, PowerShell ou le terminal de VS Code) : l'appli Claude et l'extension VS Code ne la lancent pas, donc les utiliser ne met pas les chiffres à jour.

Pour un profil personnalisé, lance Quota-Tray avec le même `CLAUDE_CONFIG_DIR` que Claude Code. Reconnecte-le après un déplacement de Quota-Tray ou la mise à jour d’une ancienne barre sans identifiant de profil. Si le profil ne correspond pas, la barre peut encore enregistrer le quota mais ignore l’ancienne commande. Pour le terminal, voir [Ligne de commande](#ligne-de-commande).

## Gemini

Le quota de Gemini vient de la **CLI Antigravity** officielle de Google (`agy`), version **1.5.22 ou plus récente** :

1. Installe la CLI Antigravity et connecte-toi une fois avec `agy` (avec le même compte Google que dans tes autres outils Gemini).
2. C'est tout : Quota-Tray trouve `agy` (dans ton `PATH` ou dans `%LOCALAPPDATA%\agy\bin`) et lance `agy usage --json` au plus toutes les deux minutes. Il affiche les fenêtres de 5 heures et de la semaine de Gemini.

Quota-Tray ne lit jamais ta connexion Google : `agy` utilise sa propre session enregistrée. Une version d'`agy` trop ancienne n'est jamais interrogée (avant la 1.5.22, le mot « usage » pouvait être pris pour une question). Si `agy` n'est pas installé, Gemini n'est simplement pas affiché.

## Origine des chiffres

- **ChatGPT** utilise les sessions locales de Codex dans `%USERPROFILE%\.codex\sessions`. Quota-Tray examine jusqu’à 20 des fichiers les plus récents, dans la limite des 8 derniers Mio de chacun. Du texte de conversation peut passer brièvement en mémoire. Seuls le quota général et ses dates servent au calcul. Actualise après avoir utilisé Codex si une mise à jour manque.
- **Claude** utilise `%LOCALAPPDATA%\QuotaTray\claude.json` pour le profil par défaut et `claude-<id>.json` pour chaque dossier de réglages personnalisé. Les chiffres, les alertes et la courbe suivent le dernier profil valide mis à jour. Les anciens caches sans identifiant concordant sont ignorés. Après la mise à jour, réutilise Claude Code pour alimenter le nouveau cache. Changer de compte dans le même dossier ne crée pas de profil distinct.
- **Gemini** : la commande officielle `agy usage --json`, au plus toutes les deux minutes (voir [Gemini](#gemini)). Cette commande contacte Google avec la session qu'`agy` possède déjà.
- **Rien d'autre** : Quota-Tray n'ouvre jamais tes fichiers d'identifiants (`auth.json`, `.credentials.json`) et ne garde rien de tes conversations. Lire les chiffres ne consomme aucun quota.

L’application relit normalement les données toutes les 20 secondes et à la prochaine échéance connue. Une lecture locale lente peut retarder le relevé. Gemini s’actualise en arrière-plan au plus une fois toutes les deux minutes.

## Sécurité et confidentialité

- **Confidentialité**. Quota-Tray ne fait aucune requête réseau. La commande `agy` de Google utilise sa propre session. Une ancienne barre conservée reçoit toute l’entrée de Claude Code, y compris les détails de session. Garde uniquement les commandes de confiance. Windows exécute chaque commande dans un groupe qui arrête aussi ses descendants. Le délai de collecte est de 15 secondes par commande `agy` (version et usage séparément) et de 10 secondes pour une commande chaînée. Le démarrage et le nettoyage peuvent prendre plus de temps. Aucun appel à `taskkill`.
- **Réglages Claude Code**. Avant de modifier un `settings.json` existant, Quota-Tray enregistre la première copie sous `settings.json.bak-quota-tray`. Il ne remplace ni ne valide une sauvegarde déjà présente. Il vérifie de nouveau les octets approuvés avant d’installer le fichier complet. Sous Windows, il vérifie aussi le fichier écarté par le remplacement. S’il détecte une autre édition, il s’arrête et tente de la restaurer si sa propre version est encore en place.
- **Récupération**. Après un conflit ou une interruption, ferme les deux applications et compare `settings.json`, la sauvegarde et les éventuelles copies `settings.json.quota-tray-old*` dans le dossier du profil. Conserve chaque version, fusionne tes modifications puis déplace les copies vérifiées. Si seul le nettoyage a échoué, la commande approuvée reste active. Un fichier `chain*.pending` dans le dossier de Quota-Tray suspend le chaînage du profil concerné. Vérifie le `chain*.txt` correspondant et la barre installée avant de déplacer le marqueur. En cas de doute, déplace d’abord le fichier de commande. La connexion est bloquée tant que ces fichiers de récupération restent en place. Voir [SECURITY.md](SECURITY.md#what-the-app-reads-and-writes).
- **Accès locaux**. Les noms de programmes, titres de terminaux et heures de démarrage utilisés pour suivre l’outil actif restent en mémoire. Les pages d’usage s’ouvrent dans ton navigateur à ta demande.
- **Compilation transparente** : le zip de chaque version est compilé par GitHub Actions à partir du code source tagué, avec des versions de dépendances fixes, et son SHA-256 est indiqué sur chaque release. L'exe n'est pas signé, voir [Téléchargement](#téléchargement).
- **Un problème ?** Signale-le en privé, voir [SECURITY.md](SECURITY.md).

## Langue

Quota-Tray suit la langue d'affichage de Windows : **français** si Windows est en français, **anglais** sinon. Pour choisir, clic droit sur l'icône > **Langue** ; ton choix est retenu. Tu peux aussi la forcer pour un lancement avec `QuotaTray.exe --lang=en` ou `--lang=fr`.

Envie d'ajouter ta langue ? C'est un seul bloc de texte à traduire, voir [CONTRIBUTING.md](CONTRIBUTING.md#add-a-language).

## Réglages et fichiers

Tout est gardé dans `%LOCALAPPDATA%\QuotaTray` (menu > **Ouvrir le dossier des réglages**) :

| Fichier | Contenu |
|---|---|
| `config.json` | Tes réglages : son, notifications, langue, style de l'icône, services masqués, ordre des services, seuils d'alerte et de couleur |
| `history.jsonl` | Environ huit jours de relevés pour la courbe (heure, service avec identifiant du profil Claude, pourcentage restant). Désactiver **Garder un historique** demande la suppression et signale tout échec |
| `claude.json` ou `claude-<id>.json` | Dernier quota, dates et identifiant de profil. Les identifiants personnalisés comptent 12 caractères hexadécimaux dérivés du chemin des réglages |
| `chain.txt` | Ton ancienne barre d'état Claude Code, si tu as choisi de la garder (`chain-<id>.txt` pour un profil Claude Code défini avec `CLAUDE_CONFIG_DIR`) |
| `error.log` | Écrit seulement si l'application rencontre une erreur inattendue |
| `connect.lock` | Sérialise les connexions et lectures de commandes enregistrées dans ce dossier de données |
| `chain.pending` ou `chain-<id>.pending` | Suspend le chaînage pendant la connexion ou après une interruption |

Tout ce qui est dans `config.json` se règle depuis le menu, sauf les seuils de couleur (`warn_threshold`, `critical_threshold`) : modifie-les quand Quota-Tray est fermé.

En dehors de ce dossier, la connexion à Claude Code peut créer des réglages, sauvegardes, fichiers temporaires et copies de récupération dans son profil. **Lancer au démarrage de Windows** crée `Quota-Tray.vbs` dans ton dossier Démarrage. Pour désinstaller, désactive le démarrage et restaure uniquement l’ancienne entrée `statusLine` si nécessaire. Vérifie les fichiers de récupération avant de supprimer les dossiers de l’application et de ses données.

Variables d'environnement facultatives : `QUOTA_TRAY_DATA_DIR` (dossier des réglages), `QUOTA_TRAY_CODEX_DIR` (dossier des sessions Codex).

## Ligne de commande

| Option | Effet |
|---|---|
| `--demo` | Données fictives pour trois services, un faux historique de 24 heures et un menu **Démo : tester** pour déclencher à volonté un reset, un quota bas, la prévision ⚠, un quota plein, une absence de donnée ou un outil au premier plan. Rien de réel n'est lu ni écrit |
| `--lang=en` ou `--lang=fr` | Force la langue pour ce lancement |
| `--test-sound reset` ou `low` | Joue un son puis quitte |
| `--install-statusline` | Montre comment Claude Code serait connecté, ne change rien |
| `--install-statusline --apply` | Installe la barre si aucune commande existante ou enregistrée ne demande un choix |
| `--install-statusline --apply --chain` | Garde la commande existante ou celle enregistrée par une ancienne barre |
| `--install-statusline --apply --drop-chain` | Remplace une ancienne barre sans garder sa commande enregistrée. Choisis une seule des options `--chain` et `--drop-chain` |
| `--statusline` | Le point d'accroche appelé par Claude Code, pas fait pour être lancé à la main |
| `--version` | Affiche la version |

L'application empaquetée n'a pas de fenêtre de console : lance les options qui affichent quelque chose (`--install-statusline`, `--version`) depuis les sources, ou utilise le menu de l'icône.

## Lancer ou compiler depuis les sources

Il faut Python 3 pour Windows (le lanceur `py`).

- **Lancer** : double-clique sur `run.bat`. Il installe les deux dépendances (`pystray`, `Pillow`) au premier lancement, puis démarre l'application sans console. Les options sont transmises, par exemple `run.bat --demo`.
- **Tester** : `py -3 -m pip install -r requirements-dev.txt`, puis `py -3 -m pytest`.
- **Compiler l'exe** : double-clique sur `build.bat`. Il utilise PyInstaller et produit `dist\QuotaTray\QuotaTray.exe` et `dist\QuotaTray.zip`.
- **Images** : `py -3 tools/make_assets.py` redessine l'icône de l'application, le logo et l'aperçu ci-dessus ; `tools/make_provider_masks.py` transforme les logos des services de `assets/providers` en masques utilisés par l'application.

## Dépannage

| Problème | À essayer |
|---|---|
| Je ne vois pas l'icône | Clique sur la flèche **^** près de l'horloge et glisse l'icône sur la barre des tâches |
| ChatGPT n'apparaît pas | Utilise Codex une fois : ses fichiers de session contiennent le quota. Vérifie qu'il est coché dans **Services** |
| Claude affiche `--` | Utilise Claude Code dans un terminal (`claude`), pas l'appli ni l'extension VS Code : seule la version terminal lance la barre d'état. Sinon, reconnecte le bon dossier de réglages, relance Claude Code et envoie un message avec un abonnement. Vérifie la mise à jour de `claude.json` ou `claude-<id>.json`. En cas d’interruption, suis les étapes de [récupération](#sécurité-et-confidentialité) |
| Gemini n'apparaît pas ou affiche `--` | Installe la CLI Antigravity 1.5.22 ou plus récente et connecte-toi avec `agy` ; `agy usage` dans un terminal doit afficher ton quota. **Services** indique « introuvable » quand `agy` n'est pas trouvé |
| Les chiffres se lisent mal | Essaie **Icône > Double barre**. Avec une mise à l'échelle Windows de 125 % ou 150 %, les chiffres du badge sont plus grands |
| L’application ne démarre pas ou disparaît | Une instance normale par session Windows et chemin du dossier de données. Si Windows ne peut pas créer le verrou, le lancement s’arrête et affiche le code d’erreur. Sinon, consulte `error.log` s’il existe. Retire les détails personnels avant d’ouvrir une [issue](https://github.com/Sokenzane/Quota-Tray/issues/new/choose) |
| Pas de son ni de notification | Vérifie **Son** et **Notifications** dans le menu, le volume et les réglages de notification de Windows. `QuotaTray.exe --test-sound reset` teste le son |
| Les chiffres semblent anciens | La fenêtre de détail indique l'âge de la donnée, et l'infobulle aussi au-delà de 6 heures (s'il y a la place). Claude se met à jour quand tu utilises Claude Code, ChatGPT quand tu utilises Codex |

## Contribuer

Les rapports de bug, idées et pull requests sont les bienvenus. Voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Crédits

- Logos des services : [Simple Icons](https://github.com/simple-icons/simple-icons) (CC0) et [lobe-icons](https://github.com/lobehub/lobe-icons) (MIT), tels que rassemblés par [ai-usagebar](https://github.com/akitaonrails/ai-usagebar). Voir [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- Des idées comme la prévision et la rotation sont inspirées d'[ai-usagebar](https://github.com/akitaonrails/ai-usagebar) et de [TaskbarQuota](https://github.com/zioder/TaskbarQuota). Aucun code n'a été copié.

## Licence

Quota-Tray est un logiciel libre, publié sous [licence publique générale GNU v3.0](LICENSE).
Tu peux l'utiliser, l'étudier, le partager et le modifier ; les versions modifiées que tu distribues doivent rester open source sous la même licence et citer le projet d'origine.

Copyright © 2026 [Sokenzane](https://github.com/Sokenzane).

Quota-Tray est un projet indépendant. Il n'est ni affilié, ni approuvé, ni sponsorisé par Anthropic, OpenAI ou Google. Claude, ChatGPT, Gemini et leurs logos sont des marques de leurs propriétaires respectifs ; ils ne servent ici qu'à montrer de quel service parle un chiffre.
