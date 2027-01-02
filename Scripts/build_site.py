#!/usr/bin/env python3
"""Generate the CoreTend website: bilingual, static, no script.

Pages: index, features, download, privacy, support, developer, press (EN and FR) and a language chooser.
Release facts (version, date, download URL, SHA-256) come from Website/release.json; while it
says the release is not published, every page says so and no download link is shown.
Its "appStore" field is null, "review" (the privacy and support pages describe that edition, as App
Review needs) or the store's address (the store is also offered as a download).
"""

from html import escape
import json
from pathlib import Path
import re
import shutil

from export_design_tokens import export_tokens

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "Website"
LANGUAGES = ("en", "fr")
ROUTES = ("index", "features", "download", "privacy", "support", "developer", "press")
# The press kit is linked from the footer only.
HEADER_ROUTES = ("features", "download", "privacy", "support", "developer")
REPO = "https://github.com/ahmetbsbnr/coretend"
NPM = "https://www.npmjs.com/package/coretend"
TAP = "https://github.com/ahmetbsbnr/homebrew-coretend"
SITE_ORIGIN = "https://coretend.ahmetbsbnr.com"
PORTFOLIO = "https://ahmetbsbnr.com"
# IndexNow key (Bing, Yandex, Seznam, Naver): public by design, served at /<key>.txt.
INDEXNOW_KEY = "5f91602dd568b07d398aa2b512becf92"


def channels(lang: str) -> str:
    """Where else CoreTend is published: Homebrew, npm (command line and MCP), GitHub."""
    homebrew, npm, github = (f'<a href="{url}">{name}</a>' for name, url in (("Homebrew", TAP), ("npm", NPM), ("GitHub", REPO)))
    text = f"Aussi sur {homebrew}, {npm} et {github}." if lang == "fr" else f"Also on {homebrew}, {npm} and {github}."
    return f'<p class="channels">{text}</p>'


def release() -> dict:
    return json.loads((SITE / "release.json").read_text())


def in_store(rel: dict) -> bool:
    return str(rel.get("appStore") or "").startswith("https://apps.apple.com/")


# ---------------------------------------------------------------------------------------------
# Copy

# The Mac App Store edition (decision 0012), shown only as release.json allows.
APP_STORE = {
    "en": {
        "button": "Mac App Store",
        "title": "Which one should I take?",
        "lead": "The same app, free either way. What changes is what macOS lets it do.",
        "editions": [
            ("Mac App Store", "You open your home folder to CoreTend once and it remembers. Updated by the App Store. It has no network access at all."),
            ("Direct download", "Everything in the App Store edition, plus the command line and MCP server, optional system features (/Library/Caches, system services, Time Machine snapshots) and update checks for your other apps."),
            ("Changing edition", "They share one name and one place in Applications, so keep one. The folders you excluded are copied when you open your home folder to the App Store edition; History starts fresh."),
        ],
        "privacy": [
            ("The Mac App Store edition", "It reads your files only in the folders you open to it in the macOS window, and remembers them until you take that back in Settings › Access. macOS also lets it list the apps in Applications. It makes no network request. It collects no data, and neither do we."),
        ],
        "support": [
            ("App Store edition: your home folder", "CoreTend asks for it once. In the window that opens your home folder is already selected: click Allow. To take it back: Settings › Access › Take back access."),
            ("App Store edition: uninstalling an app", "macOS also asks for the Applications folder the first time. Apps installed by an administrator or by the App Store may stay in place; CoreTend says so."),
            ("App Store edition: removing CoreTend", "Move it to the Trash. Its data are in ~/Library/Containers/com.ahmetbsbnr.coretend."),
        ],
    },
    "fr": {
        "button": "Mac App Store",
        "title": "Laquelle prendre ?",
        "lead": "La même app, gratuite dans les deux cas. Ce qui change, c’est ce que macOS lui permet.",
        "editions": [
            ("Mac App Store", "Vous ouvrez votre dossier personnel à CoreTend une fois, il s’en souvient. Mise à jour par l’App Store. Elle n’a aucun accès au réseau."),
            ("Téléchargement direct", "Tout ce que fait l’édition App Store, plus la ligne de commande et le serveur MCP, les fonctions système facultatives (/Library/Caches, services, instantanés Time Machine) et la recherche de mises à jour de vos autres apps."),
            ("Changer d’édition", "Elles partagent le même nom et la même place dans Applications : gardez-en une. Vos dossiers exclus sont copiés quand vous ouvrez votre dossier personnel à l’édition App Store ; l’Historique repart de zéro."),
        ],
        "privacy": [
            ("L’édition Mac App Store", "Elle ne lit vos fichiers que dans les dossiers que vous lui ouvrez dans la fenêtre de macOS, et s’en souvient jusqu’à ce que vous repreniez l’accès dans Réglages › Accès. macOS lui laisse aussi lister les apps du dossier Applications. Elle ne fait aucune requête réseau. Elle ne collecte aucune donnée, et nous non plus."),
        ],
        "support": [
            ("Édition App Store : votre dossier personnel", "CoreTend le demande une fois. Dans la fenêtre qui s’ouvre, il est déjà sélectionné : cliquez sur Autoriser. Pour reprendre l’accès : Réglages › Accès › Reprendre l’accès."),
            ("Édition App Store : désinstaller une app", "macOS demande aussi le dossier Applications la première fois. Les apps installées par un administrateur ou par l’App Store peuvent rester en place ; CoreTend le dit."),
            ("Édition App Store : retirer CoreTend", "Placez-la dans la Corbeille. Ses données sont dans ~/Library/Containers/com.ahmetbsbnr.coretend."),
        ],
    },
}

DESTINATIONS = {
    "en": [
        ("home", "Home", "What would you like to drop off?",
         "Your Mac on one ticket: the free space macOS measures, what CoreTend found, and one button that leads to it. Say you need 20 GB and it picks safe items only, then tells you plainly if that is not enough."),
        ("space", "Space", "What is taking up space?",
         "Every folder is a locker as large as what it holds. Step inside, search, sort, preview. Exact duplicates are here too, and so are the large files macOS has not seen opened for a year. Tick a few and see the map as it would be after."),
        ("clean", "Clean", "What can go?",
         "Caches, logs, Xcode and simulator files, npm, pnpm, Gradle and Cargo caches, Mail attachments, AI models. Everything is read at once and each item says its risk. Only safe items are ticked for you."),
        ("apps", "Apps", "Which app do you want to remove?",
         "Each app fills its locker according to its size. Uninstalling takes the app and the files it left in your Library to the Trash, once you have seen the list."),
        ("record", "History", "What do you want to take back?",
         "CoreTend keeps the stub of everything it moves. Find a file by name or date and put it back, as long as the Trash still holds it."),
    ],
    "fr": [
        ("home", "Accueil", "Que voulez-vous laisser à la consigne ?",
         "Votre Mac sur un ticket : l’espace libre mesuré par macOS, ce que CoreTend a trouvé, et un bouton qui y mène. Dites qu’il vous faut 20 Go : CoreTend ne choisit que des éléments sûrs, et vous dit franchement si cela ne suffit pas."),
        ("space", "Espace", "Qu’est-ce qui prend de la place ?",
         "Chaque dossier est un casier aussi grand que ce qu’il contient. Entrez, cherchez, triez, prévisualisez. Les doublons exacts sont là aussi, comme les gros fichiers que macOS n’a pas vus ouverts depuis un an. Cochez-en quelques-uns et voyez la carte telle qu’elle serait après."),
        ("clean", "Nettoyer", "Qu’est-ce qui peut partir ?",
         "Caches, journaux, fichiers Xcode et des simulateurs, caches npm, pnpm, Gradle et Cargo, pièces jointes de Mail, modèles d’IA. Tout est lu d’un coup et chaque élément dit son risque. Seuls les éléments sûrs sont cochés pour vous."),
        ("apps", "Apps", "Quelle app voulez-vous retirer ?",
         "Chaque app remplit son casier selon son poids. La désinstaller met à la Corbeille l’app et les fichiers qu’elle a laissés dans votre Bibliothèque, une fois que vous avez vu la liste."),
        ("record", "Historique", "Que voulez-vous reprendre ?",
         "CoreTend garde la souche de tout ce qu’il déplace. Retrouvez un fichier par son nom ou sa date et remettez-le en place, tant qu’il est encore dans la Corbeille."),
    ],
}

COPY = {
    "en": {
        "press": {
            "title": "Press kit",
            "description": "CoreTend press kit: overview, verifiable facts, logos and screenshots, contact.",
            "lead": "The facts, the visuals and a contact. Free to reuse.",
            "sections": [
                ("In one sentence", "CoreTend is a free, open-source Mac app that shows what fills the disk and moves what you choose to the Trash, with a way back."),
                ("The facts", "Free, Apache 2.0, signed with Developer ID and notarized by Apple. Universal (Apple silicon and Intel), macOS 14 or later. No telemetry, no account. English, French, German, Spanish, Italian and Japanese."),
                ("New in 3.0", "A new identity and interface built on one idea, the luggage check: every folder has a locker, everything you hand over gets a ticket, and the stub is your way back. One review for the whole app, a goal in gigabytes, large files left alone, and the map before and after."),
                ("What it never does", "It never erases your files for good, shows no score or alarm, and invents no figure. The one permanent deletion is a local Time Machine snapshot you choose and confirm."),
                ("Logos and screenshots", "App icon, symbol and logotype in SVG and PNG, light and dark screenshots: in the GitHub repository, folders Resources/Brand and Website/screenshots."),
                ("Contact", "Ahmet Basbunar, contact@ahmetbsbnr.com. Demos and questions welcome."),
            ],
        },
        "skip": "Skip to content", "nav_label": "Main navigation", "other": "Français",
        "nav": {"index": "Home", "features": "Features", "download": "Download", "privacy": "Privacy",
                "support": "Support", "developer": "Developers", "press": "Press"},
        "slogan": ("Check it in.", "Take it back."),
        "footer": "Free and open source, under the Apache 2.0 license.",
        "footer_links": "Site pages", "maker": "Designed and built by",
        "unpublished": "CoreTend 3.0 is almost ready. The download appears here on release day.",
        "cta_download": "Download for Mac", "free": "Free",
        "requirements": "macOS 14 or later, Apple silicon or Intel",
        "home": {
            "title": "Check it in. Take it back.",
            "description": "CoreTend for macOS, on Apple silicon and Intel: see what takes space, clean caches and developer files, uninstall apps with the files they left. Everything goes to the Trash. Free, open source, no telemetry.",
            "lead": "CoreTend shows what fills your Mac and takes what you no longer need to the Trash. You keep the stub, so you can change your mind.",
            "doors": "Five doors, one question each",
            "capture": "The Home screen: free space, what can go, and one button",
            "steps_title": "How a file leaves, and comes back",
            "try": "Try it on these examples. Punch one: it leaves. Take the punch back: it returns.",
            "tally": "on the ticket",
            "unit": "GB",
            "examples": [("App caches", "Rebuilt by the apps", 4), ("Xcode build files", "Rebuilt at the next build", 6),
                         ("Old iPhone backup", "Your call", 12), ("Unused app and its files", "Your call", 3)],
            "end": "Your Mac has things to check in.",
            "steps": [
                ("You punch a ticket", "Every file, cache or app has one, with its size, where it is and its risk. Nothing is punched for you unless it is safe."),
                ("You tear it off", "One last look at the full list, then CoreTend checks each item again and moves it to the macOS Trash."),
                ("You keep the stub", "Take everything back, now or later from History, returns the items to where they were. macOS frees the space only when you empty the Trash."),
            ],
            "never_title": "What CoreTend will never do",
            "never": [
                ("Erase your files for good", "Every move goes to the Trash after your review. The one exception is a local Time Machine snapshot that you pick and confirm."),
                ("Scare you", "No health score, no alarm, no invented figure. Only what macOS measures, in plain words."),
                ("Watch you", "No account, no telemetry. CoreTend asks this site whether an update exists, and you can turn that off. It reads your apps’ own update feeds only when you click."),
            ],
        },
        "features": {
            "title": "Everything CoreTend does",
            "description": "The five screens of CoreTend: Home, Space, Clean, Apps and History, plus the widget, Shortcuts, the Finder menu, the command line and the MCP server for AI assistants.",
            "lead": "Each screen reads first and says what it found. Nothing moves without your review.",
            "jump": "Jump to a screen",
            "also_title": "Around the app",
            "also": [
                ("Menu bar", "Optional: free space, memory and load at a glance."),
                ("Widget", "Free space and what the last cleaning found, on the desktop or in Notification Center."),
                ("Finder and Dock", "Right-click a folder and choose Analyze with CoreTend, or drop it on the Dock icon, to see its map."),
                ("Shortcuts and Siri", "Get Free Space, Get Space to Clear, Open CoreTend. They read and open; none moves a file."),
                ("Command line", "coretend clean lists what can go; --confirm sends the safe items to the Trash."),
                ("AI assistants", "coretend mcp lets Claude, Cursor and others ask what fills your disk. Read-only."),
                ("Signed updates", "CoreTend looks for a new version only if you allow it, and installs it when you accept."),
                ("System features", "Optional: a small signed helper, installed from Settings, tidies /Library/Caches and turns third-party system services on or off."),
            ],
        },
        "download": {
            "title": "Get CoreTend",
            "description": "Download CoreTend for macOS 14 or later on Apple silicon or Intel: signed and notarized by Apple, free and open source. Also on Homebrew and npm.",
            "lead": "Free, signed with a Developer ID and notarized by Apple. It updates itself when you allow it.",
            "install_title": "Install",
            "install": [
                ("Direct download", "Open the disk image and move CoreTend into Applications. On first launch, allow Full Disk Access when CoreTend asks."),
                ("Homebrew", "It also adds the coretend command.", ["brew install --cask ahmetbsbnr/coretend/coretend"]),
                ("Terminal and AI assistants", "The command line and the MCP server, without the app.", ["npx coretend mcp"]),
            ],
            "npm_link": "The coretend package on npm",
            "first_launch": "The first launch: the first of four tickets, with its three promises",
            "new_title": "New in 3.0",
            "new": [
                ("One idea, everywhere", "Lockers, tickets and stubs: the interface, the icon and this site were redrawn from scratch."),
                ("One review", "Whatever screen you start from, what you ticked waits in the same place, with its size and where it goes."),
                ("I need 20 GB", "Give a goal and CoreTend picks safe items until it is reached, or says how much is missing."),
                ("Large files left alone", "Files over 100 MB that macOS has not seen opened or changed for a year. You decide whether they still matter."),
                ("Before and after", "See the map of a folder as it would be without what you ticked."),
            ],
            "from1": "On 2.1 or later, CoreTend updates itself and keeps your settings, exclusions and history. On 2.0, download it once.",
            "sha": "SHA-256 of the disk image",
            "sha_dmg": "SHA-256 of the ZIP",
            "dmg": "ZIP archive",
            "notarized": "Signed with a Developer ID and notarized by Apple.",
            "released": "Released",
            "files": "Files and checksums",
            "version": "Version",
        },
        "privacy": {
            "title": "What CoreTend sees, and what it does with it",
            "description": "How CoreTend handles your files: read-only scans, every move to the Trash after review, with a way back, Full Disk Access explained, no telemetry.",
            "lead": "CoreTend works on your Mac and nowhere else. It changes nothing until you decide.",
            "sections": [
                ("Why Full Disk Access", "macOS keeps Mail, Safari and app data closed to every app. With Full Disk Access CoreTend can measure them. Without it, CoreTend reads what macOS allows and says which folders stayed closed."),
                ("Reading changes nothing", "Scans read names, sizes and dates. File contents are read only on your Mac: to compare copies and images, show a preview, and read the description of an app, a login agent or an AI model. Nothing is written into what is scanned."),
                ("Every move is yours", "You review, then CoreTend checks each item again just before moving it to the Trash. Take everything back returns it until the Trash is emptied. The one permanent deletion is a local Time Machine snapshot you pick and confirm."),
                ("Nothing leaves your Mac", "No account, no analytics. CoreTend asks coretend.ahmetbsbnr.com whether an update exists, and you can turn that off. In Apps, it reads your apps’ own update feeds only when you click. The code is open, so anyone can check."),
            ],
        },
        "support": {
            "title": "Help",
            "description": "Help for CoreTend: Full Disk Access, getting a file back, uninstalling, updates and reporting a problem.",
            "lead": "The usual questions. For anything else, open an issue on GitHub, without personal paths.",
            "sections": [
                ("Getting a file back", "Click Take everything back right after the move, or find the ticket in History: Take everything back, or Put back for a single item. You can also open the Trash and choose Put Back."),
                ("My disk did not get any freer", "Files in the Trash still take space. macOS frees it when you empty the Trash."),
                ("Allowing Full Disk Access", "System Settings, Privacy & Security, Full Disk Access: turn CoreTend on. macOS may ask to reopen it."),
                ("A folder stays closed", "Without Full Disk Access, macOS keeps some folders closed. CoreTend says so and never shows them as empty."),
                ("An app will not move", "For an app installed for the whole Mac, macOS asks for your password or Touch ID, then it goes to the Trash. Apps that are part of macOS stay in place, and CoreTend says so."),
                ("Removing CoreTend", "Quit it and move it to the Trash. Its data are in ~/Library/Application Support/CoreTend-Reconstruction."),
                ("Reporting a problem", "Open a GitHub issue with your macOS version and what you saw. Leave out personal file names and paths."),
            ],
        },
        "developer": {
            "title": "For developers",
            "description": "CoreTend from the terminal and for AI assistants: coretend clean, the read-only MCP server, npm and Homebrew; building from source.",
            "lead": "Clean from the terminal, let your AI assistant read your disk, or build CoreTend yourself.",
            "sections": [
                ("Clean from the terminal", "A dry run first; --confirm moves the safe items to the Trash.", ["coretend clean", "coretend clean --confirm"]),
                ("MCP server", "Read-only tools: disk_usage, cleanup_candidates, largest_items, app_leftovers.", ["npx -y coretend mcp"]),
                ("Build", "Swift 6 and Swift Package Manager, on macOS 14 or later.", ["swift build --product CoreTendApp", "make check"]),
                ("Safety rules", "One module may move files, only to the Trash, after checking them again. The build verifies that no other code can remove or rename a file."),
                ("Design system", "Palette, type, tickets, lockers and motion live in one module, DesignSystem, covered by tests."),
                ("Contribute", "Read CONTRIBUTING.md, open an issue first for larger changes, and tie every claim to something measured."),
            ],
        },
    },
    "fr": {
        "press": {
            "title": "Kit presse",
            "description": "Kit presse de CoreTend : présentation, faits vérifiables, logos et captures, contact.",
            "lead": "Les faits, les visuels et un contact. Libre de reprise.",
            "sections": [
                ("En une phrase", "CoreTend est une app Mac gratuite et open source qui montre ce qui remplit le disque et met à la Corbeille ce que vous choisissez, avec un moyen de revenir en arrière."),
                ("Les faits", "Gratuite, Apache 2.0, signée Developer ID et notarisée par Apple. Universelle (Apple silicon et Intel), macOS 14 ou plus récent. Aucune télémétrie, aucun compte. Français, anglais, allemand, espagnol, italien et japonais."),
                ("Nouveautés de la 3.0", "Une identité et une interface neuves, bâties sur une idée, la consigne : chaque dossier a son casier, tout ce que vous déposez reçoit un ticket, et la souche permet de revenir en arrière. Une seule revue pour toute l’app, un objectif en gigaoctets, les gros fichiers oubliés, la carte avant et après."),
                ("Ce qu’elle ne fait pas", "Elle n’efface jamais vos fichiers pour de bon, n’affiche ni score ni alarme, et n’invente aucun chiffre. Seule suppression définitive : un instantané Time Machine local que vous choisissez et confirmez."),
                ("Logos et captures", "Icône, symbole et logotype en SVG et PNG, captures claires et sombres : dans le dépôt GitHub, dossiers Resources/Brand et Website/screenshots."),
                ("Contact", "Ahmet Basbunar, contact@ahmetbsbnr.com. Démo et questions bienvenues."),
            ],
        },
        "skip": "Aller au contenu", "nav_label": "Navigation principale", "other": "English",
        "nav": {"index": "Accueil", "features": "Fonctions", "download": "Télécharger", "privacy": "Confidentialité",
                "support": "Aide", "developer": "Développeurs", "press": "Presse"},
        "slogan": ("Déposez.", "Reprenez."),
        "footer": "Gratuit et open source, sous licence Apache 2.0.",
        "footer_links": "Pages du site", "maker": "Conçu et développé par",
        "unpublished": "CoreTend 3.0 est presque prête. Le téléchargement apparaîtra ici le jour de la sortie.",
        "cta_download": "Télécharger pour Mac", "free": "Gratuit",
        "requirements": "macOS 14 ou plus récent, Apple silicon ou Intel",
        "home": {
            "title": "Déposez. Reprenez.",
            "description": "CoreTend pour macOS, sur Apple silicon et Intel : voyez ce qui prend de la place, nettoyez caches et fichiers de développement, désinstallez une app avec les fichiers qu’elle a laissés. Tout part à la Corbeille. Gratuit, open source, sans télémétrie.",
            "lead": "CoreTend montre ce qui remplit votre Mac et met à la Corbeille ce qui ne vous sert plus. Vous gardez la souche, donc vous pouvez changer d’avis.",
            "doors": "Cinq portes, une question chacune",
            "capture": "L’Accueil : l’espace libre, ce qui peut partir, et un bouton",
            "steps_title": "Comment un fichier part, et revient",
            "try": "Essayez sur ces exemples. Poinçonnez : ça part. Retirez le poinçon : ça revient.",
            "tally": "sur le ticket",
            "unit": "Go",
            "examples": [("Caches des apps", "Recréés par les apps", 4), ("Fichiers de compilation Xcode", "Recréés à la prochaine compilation", 6),
                         ("Ancienne sauvegarde d’iPhone", "À vous de voir", 12), ("App inutilisée et ses fichiers", "À vous de voir", 3)],
            "end": "Votre Mac a des choses à déposer.",
            "steps": [
                ("Vous poinçonnez un ticket", "Chaque fichier, cache ou app a le sien, avec sa taille, son emplacement et son risque. Rien n’est poinçonné pour vous, sauf ce qui est sûr."),
                ("Vous le détachez", "Un dernier regard sur la liste entière, puis CoreTend revérifie chaque élément et le place dans la Corbeille de macOS."),
                ("Vous gardez la souche", "Tout reprendre, tout de suite ou plus tard depuis l’Historique, remet les éléments à leur place. macOS ne libère l’espace que lorsque vous videz la Corbeille."),
            ],
            "never_title": "Ce que CoreTend ne fera jamais",
            "never": [
                ("Effacer vos fichiers pour de bon", "Tout déplacement va à la Corbeille, après votre revue. Seule exception : un instantané Time Machine local que vous choisissez et confirmez."),
                ("Vous faire peur", "Ni score de santé, ni alarme, ni chiffre inventé. Seulement ce que macOS mesure, dit simplement."),
                ("Vous surveiller", "Ni compte, ni télémétrie. CoreTend demande à ce site si une mise à jour existe, et vous pouvez l’en empêcher. Les flux de mise à jour de vos apps ne sont lus que sur un clic."),
            ],
        },
        "features": {
            "title": "Tout ce que fait CoreTend",
            "description": "Les cinq écrans de CoreTend : Accueil, Espace, Nettoyer, Apps et Historique, plus le widget, Raccourcis, le menu du Finder, la ligne de commande et le serveur MCP pour les assistants IA.",
            "lead": "Chaque écran lit d’abord et dit ce qu’il a trouvé. Rien ne bouge sans votre revue.",
            "jump": "Aller à un écran",
            "also_title": "Autour de l’app",
            "also": [
                ("Barre des menus", "En option : l’espace libre, la mémoire et la charge d’un coup d’œil."),
                ("Widget", "L’espace libre et ce que le dernier nettoyage a trouvé, sur le bureau ou dans le centre de notifications."),
                ("Finder et Dock", "Clic droit sur un dossier, Analyser avec CoreTend, ou déposez-le sur l’icône du Dock, pour voir sa carte."),
                ("Raccourcis et Siri", "Obtenir l’espace libre, Obtenir l’espace à libérer, Ouvrir CoreTend. Elles lisent et ouvrent ; aucune ne déplace de fichier."),
                ("Ligne de commande", "coretend clean liste ce qui peut partir ; --confirm envoie les éléments sûrs à la Corbeille."),
                ("Assistants IA", "coretend mcp permet à Claude, Cursor et d’autres de demander ce qui remplit votre disque. En lecture seule."),
                ("Mises à jour signées", "CoreTend ne cherche une nouvelle version que si vous l’autorisez, et l’installe quand vous acceptez."),
                ("Fonctions système", "En option : un petit assistant signé, installé depuis Réglages, range /Library/Caches et active ou désactive les services tiers du système."),
            ],
        },
        "download": {
            "title": "Obtenir CoreTend",
            "description": "Téléchargez CoreTend pour macOS 14 ou plus récent sur Apple silicon ou Intel : signée et notarisée par Apple, gratuite et open source. Aussi sur Homebrew et npm.",
            "lead": "Gratuite, signée avec un Developer ID et notarisée par Apple. Elle se met à jour seule si vous l’autorisez.",
            "install_title": "Installer",
            "install": [
                ("Téléchargement direct", "Ouvrez l’image disque et placez CoreTend dans Applications. Au premier lancement, autorisez l’accès complet au disque quand CoreTend le demande."),
                ("Homebrew", "Ajoute aussi la commande coretend.", ["brew install --cask ahmetbsbnr/coretend/coretend"]),
                ("Terminal et assistants IA", "La ligne de commande et le serveur MCP, sans l’app.", ["npx coretend mcp"]),
            ],
            "npm_link": "Le paquet coretend sur npm",
            "first_launch": "Le premier lancement : le premier des quatre tickets, et ses trois promesses",
            "new_title": "Nouveautés de la 3.0",
            "new": [
                ("Une idée, partout", "Des casiers, des tickets et des souches : l’interface, l’icône et ce site ont été entièrement redessinés."),
                ("Une seule revue", "Quel que soit l’écran de départ, ce que vous cochez attend au même endroit, avec sa taille et sa destination."),
                ("J’ai besoin de 20 Go", "Donnez un objectif : CoreTend choisit des éléments sûrs jusqu’à l’atteindre, ou dit combien il manque."),
                ("Gros fichiers oubliés", "Les fichiers de plus de 100 Mo que macOS n’a vus ni ouverts ni modifiés depuis un an. À vous de dire s’ils comptent encore."),
                ("Avant et après", "Voyez la carte d’un dossier telle qu’elle serait sans ce que vous avez coché."),
            ],
            "from1": "Depuis la 2.1, CoreTend se met à jour seule et garde vos réglages, vos exclusions et votre historique. Depuis la 2.0, téléchargez-la une fois.",
            "sha": "SHA-256 de l’image disque",
            "sha_dmg": "SHA-256 du ZIP",
            "dmg": "Archive ZIP",
            "notarized": "Signée avec un Developer ID et notarisée par Apple.",
            "released": "Publiée le",
            "files": "Fichiers et empreintes",
            "version": "Version",
        },
        "privacy": {
            "title": "Ce que CoreTend voit, et ce qu’elle en fait",
            "description": "Comment CoreTend traite vos fichiers : analyses en lecture seule, déplacements vers la Corbeille après revue, avec retour possible, accès complet au disque expliqué, sans télémétrie.",
            "lead": "CoreTend travaille sur votre Mac et nulle part ailleurs. Elle ne change rien avant votre décision.",
            "sections": [
                ("Pourquoi l’accès complet au disque", "macOS ferme Mail, Safari et les données des apps à toutes les apps. Avec l’accès complet au disque, CoreTend peut les mesurer. Sans lui, elle lit ce que macOS permet et dit quels dossiers sont restés fermés."),
                ("Lire ne change rien", "Les analyses lisent les noms, les tailles et les dates. Le contenu n’est lu que sur votre Mac : pour comparer des copies et des images, montrer un aperçu, et lire la fiche d’une app, d’un agent de connexion ou d’un modèle d’IA. Rien n’est écrit dans ce qui est analysé."),
                ("Chaque déplacement vient de vous", "Vous revoyez, puis CoreTend revérifie chaque élément juste avant de le placer dans la Corbeille. Tout reprendre le remet en place tant que la Corbeille n’est pas vidée. Seule suppression définitive : un instantané Time Machine local que vous choisissez et confirmez."),
                ("Rien ne quitte votre Mac", "Ni compte, ni statistique. CoreTend demande à coretend.ahmetbsbnr.com si une mise à jour existe, et vous pouvez l’en empêcher. Dans Apps, elle ne lit les flux de mise à jour de vos apps que sur un clic. Le code est ouvert : chacun peut vérifier."),
            ],
        },
        "support": {
            "title": "Aide",
            "description": "Aide pour CoreTend : accès complet au disque, récupérer un fichier, désinstaller, mises à jour et signaler un problème.",
            "lead": "Les questions courantes. Pour le reste, ouvrez une issue sur GitHub, sans chemins personnels.",
            "sections": [
                ("Récupérer un fichier", "Cliquez sur Tout reprendre juste après le dépôt, ou retrouvez le ticket dans l’Historique : Tout reprendre, ou Remettre en place pour un seul élément. Vous pouvez aussi ouvrir la Corbeille et choisir Remettre."),
                ("Mon disque n’a pas gagné de place", "Les fichiers dans la Corbeille prennent toujours de la place. macOS la libère quand vous videz la Corbeille."),
                ("Autoriser l’accès complet au disque", "Réglages Système, Confidentialité et sécurité, Accès complet au disque : activez CoreTend. macOS peut demander de la rouvrir."),
                ("Un dossier reste fermé", "Sans l’accès complet au disque, macOS garde certains dossiers fermés. CoreTend le dit et ne les montre jamais comme vides."),
                ("Une app ne se déplace pas", "Pour une app installée pour tout le Mac, macOS demande votre mot de passe ou Touch ID, puis elle va à la Corbeille. Les apps qui font partie de macOS restent en place, et CoreTend le dit."),
                ("Retirer CoreTend", "Quittez-la et placez-la dans la Corbeille. Ses données sont dans ~/Library/Application Support/CoreTend-Reconstruction."),
                ("Signaler un problème", "Ouvrez une issue GitHub avec votre version de macOS et ce que vous avez vu. Laissez de côté les noms de fichiers et les chemins personnels."),
            ],
        },
        "developer": {
            "title": "Pour les développeurs",
            "description": "CoreTend dans le terminal et pour les assistants IA : coretend clean, le serveur MCP en lecture seule, npm et Homebrew ; construire depuis les sources.",
            "lead": "Nettoyez depuis le terminal, laissez votre assistant IA lire votre disque, ou construisez CoreTend vous-même.",
            "sections": [
                ("Nettoyer depuis le terminal", "Une simulation d’abord ; --confirm place les éléments sûrs dans la Corbeille.", ["coretend clean", "coretend clean --confirm"]),
                ("Serveur MCP", "Outils en lecture seule : disk_usage, cleanup_candidates, largest_items, app_leftovers.", ["npx -y coretend mcp"]),
                ("Construire", "Swift 6 et Swift Package Manager, sur macOS 14 ou plus récent.", ["swift build --product CoreTendApp", "make check"]),
                ("Règles de sûreté", "Un seul module peut déplacer des fichiers, seulement vers la Corbeille, après une nouvelle vérification. La construction contrôle qu’aucun autre code ne peut supprimer ou renommer un fichier."),
                ("Système de design", "La palette, les polices, les tickets, les casiers et le mouvement vivent dans un seul module, DesignSystem, couvert par des tests."),
                ("Contribuer", "Lisez CONTRIBUTING.md, ouvrez d’abord une issue pour les changements importants, et reliez chaque affirmation à une mesure."),
            ],
        },
    },
}

# ---------------------------------------------------------------------------------------------
# Drawn pieces

MARK = ('<svg class="mark" viewBox="0 0 48 48" aria-hidden="true" focusable="false">'
        + re.search(r"<path.*?/>", (ROOT / "Resources/Brand/Logo/coretend-mark-light.svg").read_text(), re.S)[0].replace('fill="#081D22"', 'fill="currentColor"')
        + "</svg>")


def ticket(stub: str, slip: str, css: str = "", *, hidden: bool = False) -> str:
    """The signature shape: a stub, the tear line, the slip."""
    return (f'<div class="ticket{" " + css if css else ""}"{" aria-hidden=\"true\"" if hidden else ""}>'
            f'<div class="stub">{stub}</div><div class="slip">{slip}</div></div>')


def doors(lang: str) -> str:
    items = "".join(
        f'<li><a class="door" href="{route_url(lang, "features")}#{key}"><span class="panel"><span class="number" aria-hidden="true">{n}</span>'
        f'<span class="handle" aria-hidden="true"></span><strong>{escape(name)}</strong><span class="question">{escape(question)}</span></span></a></li>'
        for n, (key, name, question, _) in enumerate(DESTINATIONS[lang], 1))
    return f'<ul class="doors" aria-label="{escape(COPY[lang]["home"]["doors"])}">{items}</ul>'


# ---------------------------------------------------------------------------------------------
# Page pieces

def file_name(route: str) -> str:
    return "index.html" if route == "index" else f"{route}.html"


def route_url(lang: str, route: str) -> str:
    return f"/{lang}" + ("" if route == "index" else f"/{route}")


def header(lang: str, route: str) -> str:
    c = COPY[lang]
    links = "".join(f'<a href="{route_url(lang, r)}"{" aria-current=\"page\"" if r == route else ""}>{escape(c["nav"][r])}</a>'
                    for r in HEADER_ROUTES)
    other = "fr" if lang == "en" else "en"
    return f"""<a class="skip-link" href="#main">{escape(c['skip'])}</a>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="{route_url(lang, 'index')}" aria-label="CoreTend, {escape(c['nav']['index'])}">{MARK}<span>CoreTend</span></a>
    <nav class="primary-nav" aria-label="{escape(c['nav_label'])}">{links}</nav>
    <a class="lang" href="{route_url(other, route)}" lang="{other}" hreflang="{other}">{escape(c['other'])}</a>
  </div>
</header>"""


def footer(lang: str) -> str:
    c = COPY[lang]
    links = "".join(f'<a href="{route_url(lang, r)}">{escape(c["nav"][r])}</a>' for r in ROUTES if r != "index")
    return f"""<footer class="site-footer">
  <div class="footer-inner">
    <div><a class="brand" href="{route_url(lang, 'index')}">{MARK}<span>CoreTend</span></a><p>{escape(c['footer'])}<br>{escape(c['maker'])} <a href="{PORTFOLIO}">Ahmet Basbunar</a>. © 2027</p></div>
    <nav aria-label="{escape(c['footer_links'])}">{links}<a href="{REPO}">GitHub</a></nav>
  </div>
</footer>"""


def download_button(lang: str, rel: dict) -> str:
    c = COPY[lang]
    if rel.get("published") and rel.get("url"):
        store = (f'<a class="button button-secondary" href="{escape(rel["appStore"], quote=True)}">{escape(APP_STORE[lang]["button"])}</a>'
                 if in_store(rel) else "")
        return f'<a class="button button-primary" href="{escape(rel["url"], quote=True)}">{escape(c["cta_download"])}</a>{store}'
    return f'<p class="unpublished">{escape(c["unpublished"])}</p>'


def capture(lang: str, surface: str, title: str, *, eager: bool = False) -> str:
    image = f"../screenshots/{surface}-{lang}"
    return (f'<figure class="capture"><picture><source media="(prefers-color-scheme: light)" srcset="{image}-light.png">'
            f'<img src="{image}-dark.png" alt="CoreTend. {escape(title, quote=True)}" width="2880" height="1800" loading="{"eager" if eager else "lazy"}">'
            '</picture></figure>')


def ledger(items) -> str:
    """Name on the left, explanation on the right, one rule between lines."""
    out = []
    for title, body, *extra in items:
        code = "".join(f"<code>{escape(line)}</code>" for line in extra[0]) if extra else ""
        out.append(f'<div class="line"><h3>{escape(title)}</h3><div><p>{escape(body)}</p>{code}</div></div>')
    return f'<div class="ledger">{"".join(out)}</div>'


def section(title: str, body: str, lead: str = "") -> str:
    return (f'<section class="band"><h2>{escape(title)}</h2>' + (f'<p class="lead">{escape(lead)}</p>' if lead else "") + f'{body}</section>')


MONTHS = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
          "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]}


def long_date(lang: str, iso: str) -> str:
    year, month, day = (int(part) for part in iso.split("-"))
    name = MONTHS[lang][month - 1]
    return f"{name} {day}, {year}" if lang == "en" else f"{day} {name} {year}"


def slogan(lang: str) -> str:
    first, second = COPY[lang]["slogan"]
    return f"<span>{escape(first)}</span> <span>{escape(second)}</span>"


def get(lang: str, rel: dict) -> str:
    c = COPY[lang]
    return f'<div class="get"><div class="actions">{download_button(lang, rel)}</div><p>{escape(c["free"])}. {escape(c["requirements"])}.</p>{channels(lang)}</div>'


def trial(lang: str) -> str:
    """Examples to punch: the boxes and the sum are CSS alone, since the site runs no script."""
    p = COPY[lang]["home"]
    rows = "".join(
        f'<li><label class="ticket"><input type="checkbox" class="weigh-{size}"{" checked" if n == 0 else ""}><span class="stub"><i class="punch"></i></span>'
        f'<span class="slip"><strong>{escape(name)}</strong><span>{escape(note)}</span><b>{size} {p["unit"]}</b></span></label></li>'
        for n, (name, note, size) in enumerate(p["examples"]))
    return (f'<div class="trial"><ul>{rows}</ul><p class="tally" aria-hidden="true"><b><i></i> {p["unit"]}</b><span>{escape(p["tally"])}</span></p></div>')


def home(lang: str, rel: dict) -> str:
    p = COPY[lang]["home"]
    steps = "".join(f'<li><h3>{escape(title)}</h3><p>{escape(body)}</p></li>' for title, body in p["steps"])
    return f"""<main id="main">
  <section class="hero">
    <h1 class="pass">{slogan(lang)}</h1>
    <div class="hero-row"><p class="lead">{escape(p['lead'])}</p>{get(lang, rel)}</div>
    {doors(lang)}
  </section>
  <div class="stage">{capture(lang, "home", p["capture"], eager=True)}</div>
  {section(p['steps_title'], trial(lang) + f'<ol class="steps">{steps}</ol>', p['try'])}
  <section class="band never"><h2>{escape(p['never_title'])}</h2>{ledger(p['never'])}</section>
  <section class="end"><h2>{escape(p['end'])}</h2>{get(lang, rel)}</section>
</main>"""


def features(lang: str) -> str:
    p = COPY[lang]["features"]
    jump = "".join(f'<a href="#{key}">{escape(name)}</a>' for key, name, _, _ in DESTINATIONS[lang])
    blocks = "".join(
        f'<section class="feature" id="{key}"><div class="feature-copy"><h2><span class="number" aria-hidden="true">{n}</span>{escape(name)}</h2>'
        f'<p class="question">{escape(question)}</p><p>{escape(body)}</p></div>{capture(lang, key, name)}</section>'
        for n, (key, name, question, body) in enumerate(DESTINATIONS[lang], 1))
    return f"""<main id="main">
  {intro(p, f'<nav class="jump" aria-label="{escape(p["jump"])}">{jump}</nav>')}
  {blocks}
  {section(p['also_title'], ledger(p['also']))}
</main>"""


def download(lang: str, rel: dict) -> str:
    c, p = COPY[lang], COPY[lang]["download"]
    published = bool(rel.get("published") and rel.get("url"))
    dmg = rel.get("dmg") if published else None
    buttons, meta = download_button(lang, rel), ""
    if published:
        if dmg:
            buttons += f'<a class="button button-secondary" href="{escape(dmg["url"], quote=True)}">{escape(p["dmg"])}</a>'
        date = f' {escape(p["released"])} {escape(long_date(lang, rel["date"]))}.' if rel.get("date") else ""
        meta = f'<p>{escape(p["notarized"])}{date}</p>'
    rows = [(p["version"], escape(rel["version"])), ("macOS", escape(c["requirements"]))]
    if published:
        rows.append((p["sha"], f'<code>{escape(rel["sha256"])}</code>'))
        if dmg:
            rows.append((p["sha_dmg"], f'<code>{escape(dmg["sha256"])}</code>'))
    facts = "".join(f'<div><dt>{escape(term)}</dt><dd>{value}</dd></div>' for term, value in rows)
    store = APP_STORE[lang]
    icon = '<img src="../brand/coretend-app-icon-512.png" alt="CoreTend" width="512" height="512">'
    return f"""<main id="main">
  {intro(p, ticket(icon, f'<h2>CoreTend {escape(rel["version"])}</h2>{meta}<div class="actions">{buttons}</div>', "ticket-download"))}
  {section(store["title"], ledger(store["editions"]), store["lead"]) if in_store(rel) else ""}{section(p['install_title'], ledger(p['install']) + f'<p class="more"><a href="{NPM}">{escape(p["npm_link"])}</a></p>' + capture(lang, "onboarding", p["first_launch"]))}
  {section(p['new_title'], ledger(p['new']) + f'<p class="more">{escape(p["from1"])}</p>')}
  {section(p['files'], f'<dl class="facts">{facts}</dl>')}
</main>"""


def intro(p: dict, below: str = "") -> str:
    return (f'<section class="intro"><div class="intro-inner"><h1>{escape(p["title"])}</h1>'
            f'<p class="lead">{escape(p["lead"])}</p>{below}</div></section>')


def simple(lang: str, route: str, rel: dict) -> str:
    p = COPY[lang][route]
    sections = p["sections"] + (APP_STORE[lang].get(route, []) if rel.get("appStore") else [])
    return f"""<main id="main">
  {intro(p)}
  <section class="band">{ledger(sections)}{channels(lang) if route == "developer" else ""}</section>
</main>"""


def structured_data(lang: str, rel: dict) -> str:
    """schema.org SoftwareApplication for search engines; data only, never executed."""
    data = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": "CoreTend",
        "url": f"{SITE_ORIGIN}{route_url(lang, 'index')}",
        "description": COPY[lang]["home"]["description"],
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "macOS 14 or later",
        "softwareVersion": rel["version"],
        "dateModified": rel["date"],
        "downloadUrl": rel["url"],
        "image": f"{SITE_ORIGIN}/brand/coretend-app-icon-1024.png",
        "inLanguage": ["en", "fr"],
        "isAccessibleForFree": True,
        "license": "https://www.apache.org/licenses/LICENSE-2.0",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
        "author": {"@type": "Person", "name": "Ahmet Basbunar"},
        "sameAs": [REPO, NPM],
    }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{payload}</script>'


def tab_title(page: dict, route: str) -> str:
    return f"CoreTend. {page['title']}" if route == "index" else f"{page['title']} — CoreTend"


def document(lang: str, route: str, rel: dict) -> str:
    page = COPY[lang]["home" if route == "index" else route]
    canonical = f"{SITE_ORIGIN}{route_url(lang, route)}"
    alternates = "\n  ".join(
        f'<link rel="alternate" hreflang="{locale}" href="{SITE_ORIGIN}{route_url(locale, route)}">'
        for locale in LANGUAGES
    )
    if route == "index":
        alternates += f'\n  <link rel="alternate" hreflang="x-default" href="{SITE_ORIGIN}/">'
    ld_json = "\n  " + structured_data(lang, rel) if route == "index" else ""
    body = {"index": lambda: home(lang, rel), "features": lambda: features(lang),
            "download": lambda: download(lang, rel)}.get(route, lambda: simple(lang, route, rel))()
    if lang == "fr":  # French spaces before ? ! : ; » and after « never break
        body = re.sub(r" (?=[?!:;»])|(?<=«) ", "\u00a0", body)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(page['description'], quote=True)}">
  <meta name="theme-color" content="#0D4B57">
  <link rel="canonical" href="{canonical}">
  {alternates}
  <link rel="icon" href="../brand/coretend-favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="../brand/coretend-app-icon-1024.png">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(tab_title(page, route), quote=True)}">
  <meta property="og:description" content="{escape(page['description'], quote=True)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{SITE_ORIGIN}/brand/share-{lang}.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; object-src 'none'; form-action 'self'">
  <title>{escape(tab_title(page, route))}</title>{ld_json}
  <link rel="stylesheet" href="../design-tokens.css">
  <link rel="stylesheet" href="../site.css">
</head>
<body class="page-{route}">
  {header(lang, route)}
  {body}
  {footer(lang)}
</body>
</html>
"""


def language_index() -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="CoreTend is a free, open-source macOS app for storage analysis and cleanup. See what's using space, review every action, and send eligible items to the Trash. No account or telemetry.">
  <meta name="theme-color" content="#0D4B57">
  <link rel="canonical" href="https://coretend.ahmetbsbnr.com/">
  <link rel="alternate" hreflang="en" href="https://coretend.ahmetbsbnr.com/en">
  <link rel="alternate" hreflang="fr" href="https://coretend.ahmetbsbnr.com/fr">
  <link rel="alternate" hreflang="x-default" href="https://coretend.ahmetbsbnr.com/">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="CoreTend">
  <meta property="og:title" content="CoreTend for macOS — Safe storage analysis and cleanup">
  <meta property="og:description" content="See what's using space on your Mac, review every action, and send eligible items to the Trash. Free, open source, and private by design.">
  <meta property="og:url" content="https://coretend.ahmetbsbnr.com/">
  <meta property="og:image" content="https://coretend.ahmetbsbnr.com/brand/share-en.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="brand/coretend-favicon.svg" type="image/svg+xml">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; object-src 'none'; form-action 'self'">
  <title>CoreTend for macOS — Safe storage analysis and cleanup</title>
  <link rel="stylesheet" href="design-tokens.css">
  <link rel="stylesheet" href="site.css">
</head>
<body class="page-language">
  <a class="skip-link" href="#main">Skip / Aller au contenu</a>
  <main id="main" class="language">
    <img src="brand/coretend-app-icon-512.png" alt="CoreTend" width="512" height="512">
    <h1><span>{" ".join(COPY["en"]["slogan"])}</span> <span lang="fr">{" ".join(COPY["fr"]["slogan"])}</span></h1>
    <ul class="doors" aria-label="Language / Langue"><li><a class="door" href="/en" lang="en"><span class="panel"><span class="handle" aria-hidden="true"></span><strong>English</strong></span></a></li><li><a class="door" href="/fr" lang="fr"><span class="panel"><span class="handle" aria-hidden="true"></span><strong>Français</strong></span></a></li></ul>
  </main>
</body>
</html>
"""


def search_assets() -> None:
    urls = [f"{SITE_ORIGIN}/"] + [
        f"{SITE_ORIGIN}{route_url(lang, route)}"
        for lang in LANGUAGES
        for route in ROUTES
    ]
    entries = "\n".join(f"  <url><loc>{url}</loc></url>" for url in urls)
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n</urlset>\n",
        encoding="utf-8",
    )
    (SITE / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n"
        f"Sitemap: {SITE_ORIGIN}/sitemap.xml\n",
        encoding="utf-8",
    )
    (SITE / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")


def main() -> None:
    export_tokens()
    rel = release()
    brand = SITE / "brand"
    brand.mkdir(exist_ok=True)
    for name in ("coretend-mark-dark.svg", "coretend-mark-light.svg", "coretend-logotype-dark.svg",
                 "coretend-logotype-light.svg", "coretend-favicon.svg", "coretend-app-icon-1024.png", "coretend-app-icon-512.png"):
        shutil.copyfile(ROOT / "Resources/Brand/Logo" / name, brand / name)
    for lang in LANGUAGES:
        (SITE / lang).mkdir(exist_ok=True)
        for route in ROUTES:
            (SITE / lang / file_name(route)).write_text(document(lang, route, rel), encoding="utf-8")
    (SITE / "index.html").write_text(language_index(), encoding="utf-8")
    search_assets()


if __name__ == "__main__":
    main()
