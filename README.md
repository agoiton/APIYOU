# readme.md

# ApiYou — Intégration Ravelli pour Home Assistant

Pilotage d'un poêle Ravelli (API ApiFire) dans Home Assistant. L'intégration gère le login Ory/Kratos, le renouvellement automatique du token et expose des entités natives.

## Prérequis

- Home Assistant avec HACS installé (ou installation manuelle).
- Un compte ApiFire valide (identifiant + mot de passe).
- L'ID de votre poêle (voir section « Trouver l'ID du poêle »).
- PowerShell sous Windows.

## Installation via HACS

1. HACS → trois points en haut à droite → **Custom repositories**.
2. Collez `https://github.com/agoiton/APIYOU`, catégorie **Integration**, Add.
3. Recherchez « ApiYou », cliquez dessus, puis **Download**.
4. Redémarrez Home Assistant.

## Installation manuelle

Copiez le dossier `custom_components/apiyou/` dans le dossier de configuration de Home Assistant (là où se trouve `configuration.yaml`), puis redémarrez.

## Configuration

1. Paramètres → Appareils et services → **Ajouter une intégration**.
2. Cherchez **ApiYou**.
3. Renseignez votre identifiant ApiFire, votre mot de passe et l'ID du poêle.
4. Validez.

L'intégration effectue alors le login, stocke le token et crée les entités. Aux redémarrages suivants, le token est réutilisé ; il n'est renouvelé qu'en cas d'expiration (réponse 401).

## Trouver l'ID du poêle

Toute la procédure se fait dans **PowerShell**. Aucun logiciel à installer.

### Étape 1 — Ouvrir PowerShell

Appuyez sur la touche Windows, tapez `powershell`, puis Entrée.

### Étape 2 — Récupérer le flow de connexion

Copiez-collez ce bloc et appuyez sur Entrée :

```powershell
# Forcer TLS 1.2 (indispensable sous Windows PowerShell 5.1)
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# Créer le flow de connexion (en demandant explicitement du JSON)
$flow = Invoke-RestMethod -Uri "https://apifire.it/auth/self-service/login/api" `
  -Method Get -Headers @{ "Accept" = "application/json" }

$action = $flow.ui.action
$csrfNode = $flow.ui.nodes | Where-Object { $_.attributes.name -eq "csrf_token" } | Select-Object -First 1
$csrf = $csrfNode.attributes.value

Write-Host "Flow OK : $action"
```

### Étape 3 — Se connecter avec vos identifiants

Remplacez l'e-mail et le mot de passe par les vôtres, puis exécutez :

```powershell
$body = @{
  identifier = "votre.email@exemple.fr"
  password   = "votre_mot_de_passe"
  method     = "password"
  csrf_token = $csrf
} | ConvertTo-Json

$login = Invoke-RestMethod -Uri $action -Method Post `
  -Body $body -ContentType "application/json" `
  -Headers @{ "User-Agent" = "Dart/3.9 (dart:io)" }

$token = $login.session_token
Write-Host "Token obtenu."

```

Si une erreur apparaît ici, c'est que l'identifiant ou le mot de passe est incorrect.

### Étape 4 — Lister vos poêles et lire l'ID

Exécutez :

```powershell
$stoves = Invoke-RestMethod -Uri "https://apifire.it/api/v1/stoves/users/stoves" `
  -Headers @{ Authorization = "Bearer $token"; Accept = "application/json" }

$stoves.data | Format-Table id, name
```

Un tableau s'affiche avec une colonne `id` et une colonne `name`. Le `id` correspondant à votre poêle est la valeur à saisir dans l'intégration. Si vous n'avez qu'un seul poêle, il n'y a qu'une ligne.

> ⚠️ **Sécurité** : ne partagez jamais votre token ni vos identifiants. Le token donne accès à votre poêle. Fermez PowerShell après usage.

## Entités créées

- Capteurs : température pièce, température fumées, puissance réelle, état.
- Switch : marche/arrêt.
- Nombres : puissance (0–100 %), consigne de température (°C).

## Carte Lovelace

Cette intégration fournit les entités du poêle ; l'affichage se fait via une carte de tableau de bord. Voici une carte prête à l'emploi, à ajouter via **Modifier le tableau de bord → Ajouter une carte → Manuelle**.

> Les identifiants ci-dessous sont des exemples (`sensor.poele_...`, `switch.poele_...`, `number.poele_...`). Remplacez-les par les identifiants réels de vos entités, visibles dans **Paramètres → Appareils et services → Entités**. Les noms d'entités sont préfixés par le nom de l'appareil, ils varient donc selon votre installation.

```yaml
type: vertical-stack
cards:
  - type: markdown
    content: |
      ## 🔥 Mon poêle
  - type: glance
    entities:
      - entity: sensor.poele_etat
        name: État
      - entity: sensor.poele_temperature_piece
        name: Pièce
      - entity: sensor.poele_temperature_fumees
        name: Fumées
      - entity: number.poele_puissance
        name: Puissance
    columns: 4
  - type: horizontal-stack
    cards:
      - show_name: true
        show_icon: true
        type: button
        entity: switch.poele_marche_arret
        name: Marche / Arrêt
        icon: mdi:power
        show_state: true
        tap_action:
          action: toggle
        hold_action:
          action: more-info
  - type: gauge
    entity: sensor.poele_temperature_piece
    name: Température pièce
    min: 0
    max: 40
    needle: true
    severity:
      green: 18
      yellow: 24
      red: 28
  - type: entities
    title: Réglages
    entities:
      - entity: number.poele_puissance
        name: Puissance
      - entity: number.poele_consigne_temperature
        name: Consigne
  - type: history-graph
    title: Températures (24 h)
    hours_to_show: 24
    entities:
      - entity: sensor.poele_temperature_piece
        name: Pièce
      - entity: sensor.poele_temperature_fumees
        name: Fumées
  - type: statistics-graph
    title: Évolution (7 jours)
    days_to_show: 7
    chart_type: line
    stat_types:
      - mean
    entities:
      - entity: sensor.poele_temperature_piece
        name: Pièce
      - entity: sensor.poele_temperature_fumees
        name: Fumées
```

La carte regroupe l'état du poêle, un bouton marche/arrêt, une jauge de température, les réglages de puissance et de consigne, ainsi que deux graphiques (24 h et 7 jours).

## Dépannage

### L'intégration n'apparaît pas après l'installation

- Vérifiez que le dossier est bien `custom_components/apiyou/` (minuscules) et qu'il contient `manifest.json`.
- Redémarrez complètement Home Assistant.

### Identifiants refusés à la configuration

- Testez vos identifiants avec la procédure PowerShell ci-dessus (étape 3).
- Vérifiez l'e-mail et le mot de passe sur https://apifire.it.

### Erreur 401 — Token expiré

L'intégration renouvelle le token automatiquement. Si les erreurs persistent, rechargez l'intégration : Paramètres → Appareils et services → ApiYou → trois points → Recharger.

### Les capteurs restent « Indisponible »

- Vérifiez l'ID du poêle (section précédente).
- Consultez les journaux : Paramètres → Système → Journaux, filtrez sur `apiyou`.

### Erreur « Not Found » dans HACS

- Le dépôt doit être public (Settings → Danger Zone → visibility).
- Une release doit exister (Releases → tag `v0.1.0` → Publish).
- Utilisez HACS → trois points → Custom repositories, pas le lien direct.

### Les commandes ne changent rien

- Vérifiez que le poêle est allumé et connecté au réseau.
- La puissance (806) va de 0 à 100 ; la consigne (800) est en °C ×10 (21,0 °C = 210 côté API).

## Licence

MIT

## Entités créées
- Capteurs : température pièce, température fumées, puissance réelle, état
- Switch : marche/arrêt
- Nombres : puissance (0–100 %), consigne de température

## Sécurité
Révoquez tout token exposé pendant la mise au point. Ne versionnez jamais un token en clair.
