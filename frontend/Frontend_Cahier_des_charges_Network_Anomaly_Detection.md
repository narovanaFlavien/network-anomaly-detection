# Cahier des charges frontend — Network Anomaly Detection

**Document destiné à Claude (Anthropic) ou à une autre IA de développement frontend**  
**Version :** 1.0 — 8 décembre 2026  
**Périmètre :** frontend React + TypeScript + Vite, connecté au backend FastAPI existant.

---

## 1. Instruction principale à l'IA qui réalisera le frontend

Tu dois concevoir et développer le frontend d'une application locale de supervision et de détection d'anomalies réseau.

Avant d'implémenter une fonctionnalité, respecte impérativement les contrats API décrits dans ce document. Ne suppose pas qu'un endpoint existe s'il est marqué « à développer ». Ne simule pas une réponse backend dans le code final et ne crée pas de fausses données comme si elles provenaient réellement du système. Des données fictives peuvent uniquement servir au développement visuel, derrière un mode mock explicitement isolé et désactivable.

Le projet backend existe déjà. Le frontend doit s'y adapter, et non imposer une réécriture du backend. Organise le code de façon modulaire, typée, réutilisable et maintenable. Procède par étapes, en livrant une application qui compile après chaque étape.

**Ne modifie pas le code Python du backend.** Si une fonctionnalité d'interface nécessite une API qui n'existe pas encore, indique précisément l'endpoint, le contrat de requête/réponse et la raison pour laquelle il est nécessaire. N'invente pas silencieusement cette API.

## 2. Présentation générale du projet

### 2.1 Objectif

Network Anomaly Detection est une application locale de cybersécurité qui capture le trafic d'un réseau informatique, le transforme en flows, les analyse avec un modèle de Machine Learning et présente les événements suspects à l'utilisateur.

L'objectif fonctionnel est de permettre à un utilisateur de :
- sélectionner une interface réseau de son ordinateur ;
- démarrer et arrêter la surveillance réseau ;
- observer l'état du collecteur et l'activité de capture ;
- recevoir et consulter les alertes détectées ;
- identifier les communications suspectes, notamment les catégories actuellement prises en charge `SSH` et `PORT_SCAN` ;
- consulter le modèle ML utilisé et ses performances ;
- collecter du trafic normal dans une session d'apprentissage personnalisée ;
- préparer un dataset, entraîner localement un nouveau modèle Extra Trees, l'évaluer et, si celui-ci est accepté, l'enregistrer ;
- activer un modèle ou revenir à une version précédente.

L'application est actuellement conçue pour fonctionner localement sur un PC Windows. Le backend, le collector, PostgreSQL et le frontend sont des composants distincts exécutés sur la même machine dans la configuration de développement.

### 2.2 Architecture générale

```text
Réseau informatique
       |
       v
Collector Python indépendant
  - Scapy : découverte des interfaces
  - NFStream : capture et extraction des flows
  - Buffer : mise en attente temporaire
       |
       | HTTP / JSON
       v
Backend FastAPI
  - API REST
  - services métier
  - Extra Trees / prétraitement
  - ModelRegistry
  - gestion sessions, commandes et alertes
       |
       +----------> PostgreSQL
       |             - collecteurs
       |             - commandes
       |             - sessions
       |             - alertes
       |             - modèles
       |             - sessions d'apprentissage
       |
       +----------> fichiers locaux
       |             - CSV d'apprentissage
       |             - datasets préparés
       |             - artefacts des modèles personnalisés
       |
       v
Frontend React + TypeScript
  - Axios / REST
  - WebSocket lorsque l'API sera disponible
```

Le collector est un processus Python indépendant. Le frontend ne capture pas les paquets et ne communique pas directement avec NFStream. Toutes les opérations passent par le backend FastAPI.

### 2.3 État actuel du Machine Learning

**Décision technique actuelle : Isolation Forest a été abandonné.** Ne pas le réintroduire dans l'interface, les textes, les graphiques ou les workflows.

Le classificateur actuel est un `ExtraTreesClassifier` de scikit-learn. Il prédit parmi les classes connues :
- `NORMAL`
- `PORT_SCAN`
- `SSH`

Le service de prédiction applique un seuil de confiance (actuellement 0,6). Lorsque la confiance est insuffisante, la classe retournée est `UNKNOWN`. `UNKNOWN` est une sortie de prudence basée sur le seuil, pas une classe apprise par le modèle.

Les communications SSH doivent être signalées selon le résultat de classification, sans prétendre qu'une connexion au port 22 est automatiquement une attaque. La même prudence s'applique aux scans de ports.

Le système peut utiliser un modèle par défaut fourni avec l'application ou un modèle personnalisé entraîné localement. Un seul modèle est marqué actif à la fois dans le registre actuel.

### 2.4 Pipeline d'apprentissage personnalisé déjà développé côté backend

Le workflow métier existant est :
1. démarrer une session de capture en mode `TRAINING` ;
2. le collector capture les flows et les transmet au backend ;
3. le backend stocke les flows normaux dans un CSV local et incrémente les compteurs ;
4. arrêter la capture ;
5. préparer le dataset : fusion du trafic NORMAL collecté et du dataset de référence étiqueté (`SSH`, `PORT_SCAN`), nettoyage, déduplication, séparation train/test ;
6. entraîner localement Extra Trees ;
7. évaluer le candidat ;
8. enregistrer le modèle dans le registre ;
9. activer le modèle choisi ou revenir à un ancien modèle.

États possibles de `TrainingRun` :
`COLLECTING`, `READY`, `TRAINING`, `EVALUATING`, `COMPLETED`, `REJECTED`, `FAILED`.

Un modèle peut notamment avoir les états `READY` ou `REJECTED` et les indicateurs `is_default` et `is_active`.

### 2.5 Contraintes fonctionnelles importantes

- Application locale, d'abord Windows.
- Un seul collector dans la configuration actuelle.
- Le collector doit être `IDLE` pour démarrer une nouvelle capture.
- Une capture est soit `MONITORING`, soit `TRAINING`.
- Le démarrage et l'arrêt se font par commandes asynchrones envoyées au collector via le backend.
- Ne pas lancer NFStream depuis le navigateur ou directement dans une route frontend.
- Les flows bruts ne sont pas exposés par une route de consultation dans l'API actuelle ; ne pas inventer une page « tous les flows » alimentée par un endpoint fictif.
- PostgreSQL conserve notamment les alertes, les sessions, les modèles et les métadonnées. Les données de travail de l'apprentissage sont stockées dans des fichiers locaux.
- Ne pas confondre le score de confiance ML avec la gravité d'une alerte.
- Une alerte `UNKNOWN` doit rester visible comme résultat non classifié, pas être convertie arbitrairement en `SSH` ou `PORT_SCAN`.

---

## 3. Stack frontend imposée

Utiliser les technologies suivantes :

| Technologie | Rôle |
|---|---|
| React | Construction de l'interface |
| TypeScript | Typage strict |
| Vite | Serveur de développement et build |
| Tailwind CSS v4 | Styles et responsive |
| React Router DOM | Navigation SPA |
| Axios | Client HTTP REST |
| Lucide React | Icônes |
| Recharts | Graphiques |
| WebSocket natif | Temps réel, lorsque le backend l'exposera |
| Vitest | Tests unitaires |
| React Testing Library | Tests des composants |

Ne pas ajouter Redux, Zustand, TanStack Query, MUI, Ant Design ou une autre grosse dépendance sans justification. Pour la première version, React Context et des hooks dédiés suffisent pour l'état global léger. Axios peut être utilisé avec des fonctions de service explicites.

### Installation indicative

```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm install axios react-router-dom lucide-react recharts
npm install tailwindcss @tailwindcss/vite
npm install -D vitest @testing-library/react @testing-library/jest-dom @testing-library/user-event jsdom
```

### Configuration locale

Le backend FastAPI est accessible en développement à `http://127.0.0.1:8000`. Le préfixe API est `/api/v1` dans la configuration actuelle.

Configurer Vite pour proxyfier `/api` vers `http://127.0.0.1:8000`. Les appels frontend doivent donc utiliser des chemins relatifs comme `/api/v1/alerts/`, et non coder l'adresse du backend partout.

Prévoir une variable d'environnement telle que `VITE_API_BASE_URL=/api/v1`. Ne jamais exposer de secret collector ou de clé privée dans le bundle frontend.

---

## 4. Navigation et routes frontend

Les routes ci-dessous sont des routes **React Router**, distinctes des endpoints FastAPI.

| Route frontend | Page | Description |
|---|---|---|
| `/` | Dashboard | Vue synthétique du système |
| `/monitoring` | Surveillance | Démarrer/arrêter le monitoring, statut de session |
| `/alerts` | Alertes | Liste filtrable et paginée des alertes |
| `/alerts/:alertId` | Détail alerte | Détails d'une alerte |
| `/collectors` | Collecteurs | État du collector et historique des sessions |
| `/models` | Modèles ML | Liste, comparaison descriptive et activation |
| `/models/:modelId` | Détail modèle | Version, métriques, classes, dates |
| `/training` | Apprentissage | Sessions d'apprentissage et workflow |
| `/training/:runId` | Détail apprentissage | Progression, dataset, entraînement, évaluation |
| `/statistics` | Statistiques | Graphiques calculés à partir des données réellement disponibles |
| `/settings` | Paramètres | Informations/configurations effectivement supportées |

Il n'y a pas de connexion utilisateur / authentification web prévue dans le périmètre local actuel. Ne crée pas d'écran login fictif.

### Layout général

Créer un layout applicatif persistant :
- sidebar gauche ;
- barre supérieure ;
- zone principale ;
- menu mobile responsive ;
- indication de connexion au backend ;
- état du collector visible dans la barre supérieure ;
- indication du modèle actuellement actif lorsque cette information est disponible.

La sidebar peut contenir :
1. Vue générale
2. Surveillance
3. Alertes
4. Collecteurs
5. Modèles IA
6. Apprentissage
7. Statistiques
8. Paramètres

Sur petit écran, la sidebar devient un drawer ou un menu compact. Les tableaux doivent rester utilisables sur mobile (scroll horizontal contrôlé ou affichage en cartes).

---

## 5. Design system et direction visuelle

Créer une interface de supervision cyber professionnelle, moderne et lisible.

### Direction recommandée
- Thème sombre par défaut, avec possibilité de thème clair ultérieurement.
- Fond bleu-noir / gris très foncé, surfaces légèrement différenciées.
- Couleurs d'état cohérentes :
  - vert : `NORMAL`, opérationnel, succès ;
  - rouge : alerte ou erreur ;
  - orange/ambre : avertissement, état en attente ;
  - bleu : information et action principale ;
  - violet : ML, entraînement et modèles.
- Typographie lisible, hiérarchie claire.
- Icônes Lucide React.
- Cartes de statistiques sobres, pas de surcharge de gradients.
- États de chargement, erreur, vide et données obsolètes pour chaque page.
- Toasts pour confirmer les opérations.
- Dialogues de confirmation pour STOP, activation d'un modèle et opérations irréversibles.
- Date/heure affichées dans le fuseau local du navigateur, en conservant les valeurs ISO reçues.
- Les badges doivent afficher les valeurs métier exactes (ex. `IDLE`, `MONITORING`, `READY`).

Ne pas afficher de métrique inventée. Si une statistique n'est pas disponible par API, afficher « Non disponible » ou masquer le widget, et documenter l'API manquante.

---

## 6. Inventaire des endpoints FastAPI existants

**Base URL locale :** `http://127.0.0.1:8000`  
**Préfixe actuel :** `/api/v1`

Les endpoints suivants ont été vérifiés dans le code source backend fourni.

### 6.1 Santé du backend

| Méthode | Endpoint | Usage |
|---|---|---|
| GET | `/api/v1/health` | Vérifier que l'API répond |

Utilisation frontend : au démarrage de l'application et lors d'une reconnexion, afficher un indicateur `Backend connecté` ou `Backend indisponible`.

### 6.2 Collecteurs

| Méthode | Endpoint | Usage |
|---|---|---|
| GET | `/api/v1/collectors/` | Liste des collecteurs |
| GET | `/api/v1/collectors/{collector_id}` | Détail d'un collecteur |
| GET | `/api/v1/collectors/{collector_id}/sessions` | Sessions du collecteur |

La route heartbeat est principalement destinée au collector :
`POST /api/v1/collectors/{collector_id}/heartbeat`. Ne pas l'utiliser depuis le frontend pour modifier l'état du collector.

La route de création directe de session et la route d'arrêt direct existent également :
- `POST /api/v1/collectors/{collector_id}/sessions`
- `POST /api/v1/collectors/{collector_id}/sessions/{session_id}/stop`

Cependant, le workflow recommandé pour le frontend est le système de commandes décrit ci-dessous, et non ces routes directes.

### 6.3 Commandes du collector — endpoints frontend principaux

| Méthode | Endpoint | Usage |
|---|---|---|
| POST | `/api/v1/collectors/{collector_id}/commands` | Créer une commande |
| GET | `/api/v1/collectors/{collector_id}/commands` | Historique des commandes |

Le frontend ne doit pas appeler les endpoints internes consommés par le collector :
- `GET /api/v1/collector/commands`
- `POST /api/v1/collector/commands/{command_id}/result`

Ces derniers sont protégés par l'authentification du collector.

Corps de création d'une commande :

```json
{
  "command": "START_MONITORING",
  "payload": {
    "interface_name": "Wi-Fi"
  }
}
```
interface_name dispo pour le moment : "VMware Network Adapter VMnet8", "Wi-Fi", "VMware Network Adapter VMnet1"

Valeurs possibles de `command` :
- `START_MONITORING`
- `STOP_MONITORING`
- `START_TRAINING`
- `STOP_TRAINING`
- `GET_STATUS`

Le payload exact dépend de la commande et du collector. Vérifier dans le code backend/collector les champs réellement attendus avant d'ajouter des paramètres supplémentaires.

Statuts de commande :
`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`.

Réponse de commande (structure) :

```json
{
  "id": 14,
  "collector_id": 1,
  "command": "START_MONITORING",
  "payload": {"interface_name": "Wi-Fi"},
  "status": "COMPLETED",
  "result": {},
  "error_message": null,
  "created_at": "2026-12-08T10:00:00+03:00",
  "claimed_at": "2026-12-08T10:00:01+03:00",
  "executed_at": "2026-12-08T10:00:02+03:00"
}
```

Le frontend doit traiter les commandes comme des opérations asynchrones :
1. POST pour créer la commande ;
2. afficher l'état « commande envoyée / en attente » ;
3. interroger GET historique à intervalle raisonnable pour observer le passage `PENDING` → `PROCESSING` → `COMPLETED` ou `FAILED` ;
4. afficher `error_message` en cas d'échec ;
5. rafraîchir le collector et les sessions après réussite.

Ne pas afficher « Surveillance démarrée » dès que le POST est accepté. Attendre que la commande soit `COMPLETED` et vérifier l'état/session.

### 6.4 Alertes

| Méthode | Endpoint | Usage |
|---|---|---|
| GET | `/api/v1/alerts/` | Liste filtrable/paginée |
| GET | `/api/v1/alerts/{alert_id}` | Détail d'une alerte |
| PATCH | `/api/v1/alerts/{alert_id}` | Modifier statut, gravité ou message |

Paramètres query supportés par GET `/alerts/` :
- `skip` : offset, défaut 0 ;
- `limit` : taille, défaut 50, maximum 100 ;
- `status` : filtre de statut ;
- `severity` : filtre de gravité ;
- `predicted_class` : filtre de classe prédite.

Exemple :
`GET /api/v1/alerts/?skip=0&limit=50&predicted_class=PORT_SCAN`

Structure d'une alerte (champs principaux) :

```json
{
  "id": 125,
  "predicted_class": "PORT_SCAN",
  "confidence": 0.94,
  "severity": "HIGH",
  "message": "Comportement classé PORT_SCAN",
  "session_id": 8,
  "model_id": 2,
  "src_ip": "192.168.100.10",
  "dst_ip": "192.168.100.1",
  "src_port": 53122,
  "dst_port": 443,
  "protocol": "TCP",
  "status": "NEW",
  "flow_summary": {},
  "detected_at": "2026-12-08T10:15:00+03:00"
}
```

Les valeurs ci-dessus sont un exemple de forme, pas des données à afficher en dur.

Créer une table avec :
- date de détection ;
- classe prédite ;
- gravité ;
- IP source et destination ;
- ports ;
- protocole ;
- confiance ;
- statut ;
- modèle utilisé (si les informations du modèle sont résolues).

Filtres :
- classe : `SSH`, `PORT_SCAN`, `UNKNOWN` et `NORMAL` uniquement si des alertes de cette classe existent ;
- gravité ;
- statut ;
- période si le backend ajoute ultérieurement ce filtre.

Les alertes `UNKNOWN` doivent être clairement visibles avec un badge distinct « Non classifiée ». Ne pas les masquer dans les filtres par défaut.

Détail d'une alerte : afficher toutes les informations disponibles, `flow_summary` de façon lisible, et le modèle associé via `model_id`. Ne pas inventer de champs absents.

PATCH : proposer une modification du statut, de la gravité et/ou du message. Les valeurs autorisées exactes de statut/gravité doivent être confirmées dans le backend ; ne pas inventer une liste de statuts. Envoyer uniquement les champs modifiés.

### 6.5 Flows

Endpoint existant :
`POST /api/v1/collector/flows`

Il est destiné au collector authentifié pour transmettre les lots de flows. **Ce n'est pas une API de consultation frontend.**

Ne pas construire une page de liste de flows avec cet endpoint. Une future route GET de consultation devra être ajoutée côté backend si cette fonctionnalité devient nécessaire.

### 6.6 Modèles ML

| Méthode | Endpoint | Usage |
|---|---|---|
| GET | `/api/v1/models/` | Liste des modèles |
| POST | `/api/v1/models/from-training/{run_id}` | Enregistrer le modèle issu d'un entraînement |
| POST | `/api/v1/models/{model_id}/activate` | Activer un modèle |

Structure principale d'un modèle :

```json
{
  "id": 2,
  "name": "Extra Trees - Modèle personnalisé",
  "version": "custom-0002",
  "algorithm": "EXTRA_TREES",
  "status": "READY",
  "is_default": false,
  "is_active": false,
  "artifact_path": "data/models/custom/run_0002",
  "classes": ["NORMAL", "PORT_SCAN", "SSH"],
  "metrics": {
    "accuracy": 0.9984,
    "precision_macro": 0.994,
    "recall_macro": 0.9988,
    "f1_macro": 0.9964
  },
  "created_at": "2026-12-07T22:05:38+03:00",
  "activated_at": null
}
```

La réponse réelle peut contenir d'autres champs dans `metrics`. Traiter `metrics` comme un objet flexible mais typer les métriques connues avec des champs optionnels.

Page modèles :
- afficher tous les modèles ;
- distinguer modèle par défaut et personnalisé ;
- mettre en évidence le modèle actif ;
- afficher version, algorithme, statut, classes, date de création, dernière activation ;
- afficher les métriques disponibles ;
- afficher les métriques détaillées et la matrice de confusion si les données existent ;
- proposer un bouton « Activer » uniquement pour les modèles `READY` non actifs ;
- demander confirmation avant activation ;
- pendant activation, désactiver le bouton et montrer un chargement ;
- après succès, recharger la liste et mettre à jour le modèle actif ;
- après échec, conserver l'état affiché et présenter le détail d'erreur.

Le frontend ne doit jamais manipuler `artifact_path` pour charger un fichier local. Ce chemin est une information backend et ne doit pas être rendu comme un lien de téléchargement.

Enregistrement d'un modèle :
- disponible après qu'un `TrainingRun` est `COMPLETED` ou `REJECTED` ;
- appeler `POST /models/from-training/{run_id}` ;
- présenter le résultat ;
- recharger la liste des modèles.
- Un modèle `REJECTED` ne doit pas être présenté comme activable.

**Attention :** dans le code actuel, `READY` est le statut accepté pour l'activation. L'API d'enregistrement peut créer un modèle `REJECTED` pour conserver l'historique. Le frontend doit suivre la valeur backend et ne pas supposer qu'un entraînement terminé signifie automatiquement qu'un modèle est activable.

### 6.7 Apprentissage personnalisé

| Méthode | Endpoint | Usage |
|---|---|---|
| GET | `/api/v1/training/` | Liste des entraînements |
| GET | `/api/v1/training/{run_id}` | Détail d'un entraînement |
| POST | `/api/v1/training/{run_id}/prepare` | Préparer le dataset |
| POST | `/api/v1/training/{run_id}/train` | Entraîner Extra Trees |
| POST | `/api/v1/training/{run_id}/evaluate` | Évaluer le candidat |

Structure d'un `TrainingRun` :

```json
{
  "id": 2,
  "capture_session_id": 9,
  "status": "COMPLETED",
  "total_flows": 3207,
  "normal_flows": 273,
  "dataset_path": "chemin/local/vers/dataset.csv",
  "metrics": {},
  "model_id": 2,
  "started_at": "2026-12-07T20:00:00+03:00",
  "completed_at": "2026-12-07T20:15:00+03:00",
  "error_message": null
}
```

Page liste apprentissages :
- tableau des runs ;
- statut ;
- nombre total de flows ;
- nombre de flows normaux ;
- date de début/fin ;
- modèle créé le cas échéant ;
- accès au détail.

Page détail apprentissage : présenter un workflow en étapes :
1. Collecte des flows normaux ;
2. Préparation du dataset ;
3. Entraînement ;
4. Évaluation ;
5. Enregistrement du modèle ;
6. Activation facultative.

Pour chaque étape :
- indiquer l'état courant ;
- afficher les compteurs retournés ;
- afficher les erreurs ;
- désactiver les actions incompatibles avec l'état ;
- confirmer les actions qui déclenchent un calcul long.

Actions disponibles :
- `prepare` uniquement si le run est `READY` et qu'un dataset est disponible ;
- `train` uniquement si `READY` selon la route actuelle ;
- `evaluate` uniquement si `EVALUATING` ;
- enregistrement de modèle lorsque l'état est `COMPLETED` ou `REJECTED`.

Préparation dataset : le backend renvoie notamment `total_flows`, `duplicates_removed`, `class_distribution`, `train_samples`, `test_samples`, `output_dir`. Afficher une répartition des classes et les nombres de lignes. Ne pas exposer `output_dir` comme un lien navigateur.

Entraînement : afficher `training_samples`, `test_samples`, `transformed_features`, `training_time_seconds`, `classes`, `artifact_dir`. Le backend renvoie un message indiquant que l'évaluation est en attente.

Évaluation : afficher `accuracy`, `precision_macro`, `recall_macro`, `f1_macro`, `f1_weighted`, le rapport par classe et la matrice de confusion. Mettre en évidence `accepted` et `training_status`. La décision d'acceptation appartient au backend.

**Création/démarrage/arrêt de la session d'apprentissage :** dans le backend actuel, le cycle de capture passe par les commandes collector :
- `START_TRAINING` pour démarrer ;
- `STOP_TRAINING` pour arrêter.
La session `CaptureSession` et le `TrainingRun` sont créés/actualisés par le backend au fil de l'exécution de la commande et de la réception des flows. Il n'existe pas, dans le routeur actuel, de `POST /training/` pour créer directement un TrainingRun. Le frontend doit donc démarrer/arrêter l'apprentissage via les commandes collector, puis retrouver le run par `GET /training/` et le lier à la session de capture. Si l'association n'est pas déterministe avec les réponses actuelles, demander une amélioration backend plutôt que deviner le run.

### 6.8 Endpoints internes à ne pas appeler depuis React

Ces routes sont destinées au collector :
- `GET /api/v1/collector/commands`
- `POST /api/v1/collector/commands/{command_id}/result`
- `POST /api/v1/collectors/{collector_id}/heartbeat`
- `POST /api/v1/collector/flows`

Le frontend agit sur les commandes par `POST /api/v1/collectors/{collector_id}/commands`.

---

## 7. Description détaillée des pages

### 7.1 Dashboard `/`

Objectif : comprendre en quelques secondes si le système est opérationnel et ce qui se passe sur le réseau.

Blocs recommandés :
1. **État système**
   - backend connecté / indisponible ;
   - collector `IDLE`, `MONITORING`, `TRAINING`, `ERROR` ou autre valeur réellement reçue ;
   - interface actuellement sélectionnée (`current_interface`) ;
   - dernière activité collector (`last_seen_at`).

2. **Modèle actif**
   - nom, version, algorithme ;
   - badge « Actif » ;
   - bouton vers la page modèles.

3. **Alertes récentes**
   - récupérer les dernières alertes avec `GET /alerts/?skip=0&limit=5` ;
   - afficher classe, gravité, IP source/destination, date ;
   - lien vers l'historique complet.

4. **Sessions récentes**
   - sessions du collector via `/collectors/{id}/sessions` ;
   - mode et statut.

5. **Indicateurs**
   - total d'alertes sur une période : impossible à calculer correctement avec la pagination actuelle seule ;
   - flows analysés : pas d'endpoint de statistiques globales confirmé ;
   - répartition des classes : à calculer à partir d'une API agrégée future, pas à partir d'un échantillon arbitraire de 100 alertes.

Le Dashboard doit être utile même si certaines cartes affichent « Données statistiques non disponibles — API à ajouter ». Ne pas transformer les compteurs d'une session d'apprentissage en compteurs de monitoring.

### 7.2 Surveillance `/monitoring`

Objectif : piloter le mode `MONITORING`.

Éléments UI :
- carte collector avec état actuel ;
- interface active ;
- sélecteur d'interface (uniquement si une API fiable expose les interfaces ; sinon liste non disponible et afficher l'interface connue) ;
- bouton « Démarrer la surveillance » ;
- bouton « Arrêter la surveillance » ;
- statut de la session courante ;
- historique récent des commandes ;
- sessions récentes.

Comportement :
- vérifier que le collector est disponible et `IDLE` avant d'activer START ;
- demander confirmation avant de démarrer ;
- envoyer `START_MONITORING` avec le payload attendu, notamment `interface_name` ;
- suivre le statut de commande par polling ;
- après confirmation, actualiser collector et sessions ;
- STOP envoie `STOP_MONITORING`, puis attend la fin de la commande ;
- afficher les erreurs du collector ou du backend ;
- empêcher double clic et commandes contradictoires.

Ne pas afficher un flux de flows en direct : aucune API GET de flows ni WebSocket utilisable n'est confirmée actuellement.

### 7.3 Alertes `/alerts` et `/alerts/:alertId`

La liste doit être une interface de type SIEM :
- filtres en haut ;
- compteur du nombre d'éléments de la page (ne pas le présenter comme total général si pagination) ;
- tableau triable côté client sur les données chargées ;
- pagination serveur via `skip` et `limit` ;
- états vides et erreurs ;
- bouton de rafraîchissement.

Badges de classes :
- `SSH` : communication/classification SSH ;
- `PORT_SCAN` : scan de ports ;
- `UNKNOWN` : résultat non classifié car confiance insuffisante ;
- `NORMAL` : normal, uniquement si une alerte de cette classe est effectivement retournée.

Détail :
- date ;
- classe ;
- confiance ;
- gravité ;
- statut ;
- IP et ports ;
- protocole ;
- session ;
- model_id ;
- flow_summary formaté.

Mise à jour :
- formulaire léger pour statut, gravité, message ;
- PATCH de l'alerte ;
- recharger la fiche après succès.

### 7.4 Collecteurs `/collectors`

Objectif : voir le collector local et les sessions qu'il a exécutées.

Afficher :
- nom ;
- hostname ;
- status ;
- current_interface ;
- last_seen_at ;
- created_at ;
- historique des sessions : `mode`, `status`, `interface_name`, `flows_received`, `started_at`, `ended_at`.

Actions de commande :
- bouton GET_STATUS ;
- lien vers surveillance ;
- accès aux commandes récentes.

Ne pas afficher un faux écran multi-collecteurs avancé : l'architecture actuelle vise un seul collector, mais conserver des composants compatibles avec une liste.

### 7.5 Modèles `/models` et `/models/:modelId`

Objectif : gérer le registre Extra Trees.

Présenter les modèles sous forme de cartes ou tableau :
- nom et version ;
- badge `DEFAULT` si `is_default` ;
- badge `ACTIVE` si `is_active` ;
- statut ;
- classes ;
- dates ;
- métriques disponibles.

Modèle actif : carte proéminente en haut.

Détail métriques :
- accuracy ;
- precision_macro ;
- recall_macro ;
- f1_macro ;
- f1_weighted ;
- classification_report ;
- confusion_matrix, qui peut être soit un tableau de nombres, soit un objet avec `labels` et `values` selon la version des artefacts. Le composant doit supporter les deux formats ou afficher une représentation JSON lisible en fallback.

Activation :
- dialogue « Confirmer l'activation de ce modèle ? » ;
- expliquer que le modèle actuellement actif sera remplacé ;
- POST `/models/{id}/activate` ;
- loader ;
- succès / erreur ;
- actualiser GET `/models/`.

L'activation est actuellement gérée en mémoire par le backend et persistée en base. L'interface ne doit pas prétendre que l'activation est un déploiement distant.

### 7.6 Apprentissage `/training` et `/training/:runId`

Objectif : piloter le cycle de personnalisation.

Page liste :
- runs ;
- statut ;
- compteurs ;
- dates ;
- model_id ;
- bouton pour ouvrir le run.

Page détail :
- stepper de progression ;
- carte de session de capture associée ;
- nombre total de flows ;
- nombre de flows normaux ;
- erreurs ;
- résultat de préparation ;
- résultat d'entraînement ;
- résultats d'évaluation ;
- actions disponibles selon le statut.

Démarrage apprentissage :
- sélectionner le collector ;
- sélectionner une interface connue ;
- avertir l'utilisateur de ne lancer la collecte que sur un réseau et une période considérés normaux ;
- envoyer commande `START_TRAINING` ;
- suivre la commande ;
- afficher session et run associés dès que l'API les expose ;
- compteur `flows_received` de la session et `normal_flows` du TrainingRun quand ils sont disponibles.

Arrêt :
- confirmation ;
- commande `STOP_TRAINING` ;
- attendre résultat ;
- actualiser sessions et runs.

Préparation :
- afficher distribution `NORMAL`, `SSH`, `PORT_SCAN` ;
- afficher doublons supprimés ;
- train/test samples ;
- bloquer l'action si l'état ne le permet pas.

Entraînement :
- afficher le temps d'entraînement et les tailles de dataset ;
- prévenir l'utilisateur que l'opération est exécutée localement par le backend et peut prendre du temps ;
- ne pas bloquer toute l'interface.

Évaluation :
- métriques globales ;
- métriques par classe ;
- matrice de confusion ;
- résultat accepté/rejeté ;
- explication que l'acceptation est calculée par le backend.

Enregistrement :
- bouton « Enregistrer le modèle » après état accepté ou rejeté ;
- afficher qu'un modèle rejeté est conservé pour l'historique mais ne peut pas être activé.

Activation :
- lien vers le modèle créé et bouton « Activer » si son statut backend le permet.

### 7.7 Statistiques `/statistics`

Créer la page avec des composants de graphiques Recharts, mais ne pas inventer les chiffres.

Graphiques envisagés lorsque des endpoints agrégés existeront :
- alertes par période ;
- répartition `SSH` / `PORT_SCAN` / `UNKNOWN` ;
- alertes par gravité ;
- activité par protocole ;
- nombre de flows collectés par session ;
- évolution des sessions de monitoring.

Avec les endpoints actuels, certaines statistiques peuvent être dérivées uniquement d'une liste paginée d'alertes et ne représentent donc pas le total historique. Dans ce cas, afficher explicitement « sur les alertes chargées » ou attendre une API de statistiques.

### 7.8 Paramètres `/settings`

Pour le MVP :
- informations de l'application ;
- URL API effective (sans secret) ;
- état backend ;
- version frontend ;
- seuil de confiance du modèle uniquement s'il est exposé par une route de configuration ;
- paramètres non modifiables affichés en lecture seule si nécessaire.

Aucun endpoint de modification de configuration générale n'est actuellement confirmé. Ne pas créer de formulaires qui prétendent enregistrer des paramètres non pris en charge.

---

## 8. Architecture de code recommandée

Structure indicative :

```text
src/
├── app/
│   ├── App.tsx
│   ├── router.tsx
│   └── providers.tsx
├── assets/
├── components/
│   ├── common/
│   │   ├── PageHeader.tsx
│   │   ├── StatusBadge.tsx
│   │   ├── ConfirmDialog.tsx
│   │   ├── DataTable.tsx
│   │   ├── LoadingState.tsx
│   │   ├── EmptyState.tsx
│   │   └── ErrorState.tsx
│   ├── layout/
│   │   ├── AppLayout.tsx
│   │   ├── Sidebar.tsx
│   │   └── Topbar.tsx
│   ├── dashboard/
│   ├── alerts/
│   ├── collectors/
│   ├── monitoring/
│   ├── models/
│   └── training/
├── pages/
│   ├── DashboardPage.tsx
│   ├── MonitoringPage.tsx
│   ├── AlertsPage.tsx
│   ├── AlertDetailPage.tsx
│   ├── CollectorsPage.tsx
│   ├── ModelsPage.tsx
│   ├── ModelDetailPage.tsx
│   ├── TrainingPage.tsx
│   ├── TrainingDetailPage.tsx
│   ├── StatisticsPage.tsx
│   └── SettingsPage.tsx
├── services/
│   ├── http.ts
│   ├── health.service.ts
│   ├── collectors.service.ts
│   ├── commands.service.ts
│   ├── alerts.service.ts
│   ├── models.service.ts
│   └── training.service.ts
├── hooks/
│   ├── useBackendHealth.ts
│   ├── useCollector.ts
│   ├── useCommandPolling.ts
│   ├── useAlerts.ts
│   ├── useModels.ts
│   └── useTrainingRuns.ts
├── types/
│   ├── api.ts
│   ├── collector.ts
│   ├── command.ts
│   ├── alert.ts
│   ├── model.ts
│   └── training.ts
├── utils/
│   ├── date.ts
│   ├── format.ts
│   └── status.ts
├── test/
└── main.tsx
```

Les noms peuvent être adaptés si la cohérence est conservée.

### Principes de conception

- Un fichier service par domaine API.
- Centraliser Axios dans `services/http.ts`.
- Utiliser des interfaces TypeScript pour les réponses et payloads.
- Les composants UI ne doivent pas contenir directement les URLs API.
- Les hooks orchestrent le chargement, les mutations et le polling.
- Les erreurs Axios doivent être converties en messages utilisateur compréhensibles, tout en conservant le détail technique dans la console en développement.
- Ne pas faire de polling permanent agressif. Pour les commandes, un intervalle d'environ 1 à 2 secondes peut être utilisé pendant une opération en cours, puis arrêté lorsque l'état devient terminal. Pour l'état collector, utiliser une fréquence plus faible.
- Annuler les requêtes en cours quand le composant est démonté si pertinent.
- Les données API sont la source de vérité ; ne pas maintenir des états locaux contradictoires.
- Après une mutation, invalider/recharger les données concernées.

### Exemple Axios

```ts
// services/http.ts
import axios from "axios";

export const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "/api/v1",
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
  },
});
```

Exemple de service commandes :

```ts
// services/commands.service.ts
import { http } from "./http";
import type { CollectorCommand, CollectorCommandCreate } from "../types/command";

export async function createCollectorCommand(
  collectorId: number,
  payload: CollectorCommandCreate,
): Promise<CollectorCommand> {
  const response = await http.post<CollectorCommand>(
    `/collectors/${collectorId}/commands`,
    payload,
  );
  return response.data;
}

export async function getCollectorCommands(
  collectorId: number,
): Promise<CollectorCommand[]> {
  const response = await http.get<CollectorCommand[]>(
    `/collectors/${collectorId}/commands`,
  );
  return response.data;
}
```

---

## 9. Types TypeScript initiaux

Les types doivent refléter les schémas backend actuels. Ils peuvent être enrichis au fur et à mesure de la découverte des réponses réelles.

```ts
export type CollectorStatus =
  | "STOPPED"
  | "IDLE"
  | "MONITORING"
  | "TRAINING"
  | "ERROR"
  | string;

export interface Collector {
  id: number;
  name: string;
  hostname: string | null;
  collector_key: string;
  status: CollectorStatus;
  current_interface: string | null;
  last_seen_at: string | null;
  created_at: string;
}

export type CaptureMode = "MONITORING" | "TRAINING";

export interface CaptureSession {
  id: number;
  collector_id: number;
  mode: CaptureMode;
  interface_name: string;
  status: string;
  flows_received: number;
  started_at: string;
  ended_at: string | null;
}

export type CollectorCommandType =
  | "START_MONITORING"
  | "STOP_MONITORING"
  | "START_TRAINING"
  | "STOP_TRAINING"
  | "GET_STATUS";

export type CommandStatus =
  | "PENDING"
  | "PROCESSING"
  | "COMPLETED"
  | "FAILED";

export interface CollectorCommandCreate {
  command: CollectorCommandType;
  payload?: Record<string, unknown> | null;
}

export interface CollectorCommand {
  id: number;
  collector_id: number;
  command: CollectorCommandType;
  payload: Record<string, unknown> | null;
  status: CommandStatus;
  result: Record<string, unknown> | null;
  error_message: string | null;
  created_at: string;
  claimed_at: string | null;
  executed_at: string | null;
}

export type PredictedClass = "NORMAL" | "PORT_SCAN" | "SSH" | "UNKNOWN" | string;

export interface Alert {
  id: number;
  predicted_class: PredictedClass;
  confidence: number | null;
  severity: string;
  message: string | null;
  session_id: number | null;
  model_id: number | null;
  src_ip: string | null;
  dst_ip: string | null;
  src_port: number | null;
  dst_port: number | null;
  protocol: string | null;
  status: string;
  flow_summary: Record<string, unknown> | null;
  detected_at: string;
}

export type TrainingStatus =
  | "COLLECTING"
  | "READY"
  | "TRAINING"
  | "EVALUATING"
  | "COMPLETED"
  | "REJECTED"
  | "FAILED";

export interface TrainingRun {
  id: number;
  capture_session_id: number;
  status: TrainingStatus;
  total_flows: number;
  normal_flows: number;
  dataset_path: string | null;
  metrics: Record<string, unknown> | null;
  model_id: number | null;
  started_at: string;
  completed_at: string | null;
  error_message: string | null;
}

export interface MLModel {
  id: number;
  name: string;
  version: string;
  algorithm: string;
  status: string;
  is_default: boolean;
  is_active: boolean;
  artifact_path: string;
  classes: string[];
  metrics: Record<string, unknown> | null;
  created_at: string;
  activated_at: string | null;
}
```

Note : `CollectorStatus` autorise volontairement une chaîne supplémentaire, car la liste exacte des statuts peut évoluer. Ne pas traiter `UNKNOWN` comme un état du collector : c'est une classe de prédiction.

---

## 10. Temps réel : état réel et évolution prévue

Le document de conception prévoit REST pour les opérations classiques et WebSocket pour les événements temps réel (nouvelle alerte, changement d'état, etc.).

**Cependant, dans le backend source actuel fourni, aucun endpoint WebSocket opérationnel n'a été trouvé.** Le dossier `api/websocket` existe, mais le routeur actuel ne déclare pas de route WebSocket.

Par conséquent :
- ne pas tenter de se connecter à un WebSocket inexistant ;
- ne pas créer un faux flux temps réel ;
- construire les pages de façon à pouvoir ajouter WebSocket ultérieurement ;
- pour le MVP, utiliser REST et polling limité pour les commandes et rafraîchissements ;
- isoler la future connexion dans `services/realtime.ts` ou un hook dédié.

Événements futurs recommandés :
- `collector_status_changed`
- `command_updated`
- `new_alert`
- `capture_session_updated`
- `training_run_updated`
- `model_activated`

Format événement futur suggéré (non implémenté actuellement) :

```json
{
  "event": "new_alert",
  "data": {
    "id": 125,
    "predicted_class": "PORT_SCAN",
    "severity": "HIGH",
    "detected_at": "2026-12-08T10:15:00+03:00"
  }
}
```

---

## 11. APIs manquantes ou améliorations backend à prévoir

Ces éléments sont utiles pour un frontend complet, mais ne doivent pas être présentés comme existants.

| Besoin frontend | État actuel | Proposition backend |
|---|---|---|
| Liste des interfaces réseau découvertes par Scapy | Pas de route frontend confirmée | `GET /collectors/{id}/interfaces` ou inclure les interfaces dans un résultat `GET_STATUS` |
| Statistiques globales Dashboard | Pas de route agrégée | `GET /dashboard/summary` |
| Série temporelle des alertes | Pas de route agrégée | `GET /statistics/alerts?from=&to=&interval=` |
| Répartition par classe / gravité | Pas de route agrégée | inclure dans dashboard/statistics |
| Liste/consultation des flows | Pas de GET flows | à décider ; ne pas persister les flows sans décision de conception |
| WebSocket | Pas implémenté dans le routeur actuel | `WS /api/v1/ws` ou canal documenté |
| Détail d'une session de capture | Liste par collector existante, mais pas de GET session individuelle confirmé | `GET /collectors/{id}/sessions/{session_id}` |
| Création d'un TrainingRun explicite | Aucun POST `/training/` actuel | le workflow actuel passe par `START_TRAINING` ; améliorer la réponse de commande pour exposer les IDs session/run |
| Association explicite commande → session/run | À vérifier selon résultat réel | inclure `capture_session_id` et `training_run_id` dans `command.result` |
| Configuration seuil confiance | Pas d'API de configuration confirmée | `GET/PATCH /settings/detection` si cette configuration doit être modifiable |
| Total exact d'alertes avec pagination | Le GET liste est paginé mais aucun total documenté | renvoyer `{items, total, skip, limit}` |

Priorité recommandée pour les APIs additionnelles :
1. endpoint interfaces réseau ;
2. endpoint dashboard summary ;
3. association explicite START/STOP TRAINING avec `capture_session_id` et `training_run_id` ;
4. WebSocket ;
5. endpoints statistiques détaillés.

Le frontend MVP doit pouvoir être construit avant ces APIs en exploitant les routes existantes et en affichant clairement les informations indisponibles.

---

## 12. Gestion des erreurs et cas limites

Prévoir au minimum :
- backend indisponible au chargement ;
- timeout API ;
- collector absent ou `last_seen_at` trop ancien ;
- collector `ERROR` ;
- commande `FAILED` ;
- commande bloquée en `PENDING` ou `PROCESSING` ;
- démarrage refusé car une capture est déjà active ;
- arrêt refusé car aucune capture n'est active ;
- aucun modèle actif ;
- activation d'un modèle rejeté ou introuvable ;
- artefact invalide (erreur renvoyée par backend) ;
- dataset insuffisant ;
- entraînement échoué ;
- évaluation rejetée ;
- liste vide ;
- page détail avec ID inexistant ;
- WebSocket non disponible (ne doit pas empêcher REST de fonctionner).

Afficher des messages compréhensibles. Conserver le détail technique pour le mode développement. Ne jamais afficher un succès avant confirmation du backend.

---

## 13. Sécurité frontend

- Ne pas exposer `collector_key` dans l'interface ou les logs.
- Ne pas envoyer les endpoints internes collector depuis le navigateur.
- Ne pas mettre de secret dans `VITE_*` : les variables Vite sont publiques.
- Ne pas permettre au frontend d'accéder aux fichiers locaux `data/models`, `data/training` ou aux chemins `artifact_path`.
- Échapper/traiter correctement les chaînes issues de l'API ; React échappe le texte par défaut, ne pas utiliser `dangerouslySetInnerHTML`.
- Valider les formulaires avant l'envoi, mais considérer le backend comme autorité finale.
- Confirmer les actions destructrices ou ayant un effet sur la surveillance.

---

## 14. Plan de réalisation recommandé

Réaliser par lots fonctionnels, avec une application compilable à chaque étape.

### Lot 1 — Socle frontend
- Vite + React + TypeScript ;
- Tailwind CSS v4 ;
- React Router ;
- Axios ;
- layout, sidebar, topbar ;
- thème sombre ;
- page 404 ;
- gestion globale backend online/offline.

**Critère de validation :** l'application démarre, navigue entre pages et détecte si `/api/v1/health` répond.

### Lot 2 — Collecteur et commandes
- page Collecteurs ;
- statut du collector ;
- sessions ;
- création commandes ;
- polling de commande ;
- page Surveillance.

**Critère :** START_MONITORING et STOP_MONITORING fonctionnent depuis l'interface et les états reflètent les réponses backend.

### Lot 3 — Alertes
- liste filtrée/paginée ;
- détail ;
- modification statut/gravité/message ;
- badges SSH, PORT_SCAN, UNKNOWN.

**Critère :** une alerte créée par un vrai test apparaît dans la liste et son détail est consultable.

### Lot 4 — Gestion des modèles
- liste des modèles ;
- détail et métriques ;
- modèle actif ;
- activation et retour à l'ancien modèle.

**Critère :** l'activation depuis l'interface met à jour le registre backend et le badge actif après réponse confirmée.

### Lot 5 — Apprentissage personnalisé
- liste des runs ;
- démarrer/arrêter TRAINING par commandes ;
- détails session/run ;
- préparation dataset ;
- entraînement ;
- évaluation ;
- enregistrement modèle ;
- activation.

**Critère :** un run complet peut être suivi depuis l'interface, du démarrage de capture à l'enregistrement du modèle.

### Lot 6 — Dashboard et statistiques
- résumé global ;
- graphiques ;
- tendances ;
- alertes récentes ;
- statut du collector ;
- modèle actif.

Certaines visualisations nécessiteront les APIs agrégées listées plus haut.

### Lot 7 — Temps réel et finition
- WebSocket lorsque le backend l'implémentera ;
- notifications ;
- reconnexion ;
- tests Vitest / Testing Library ;
- responsive ;
- accessibilité ;
- gestion robuste des erreurs.

---

## 15. Critères qualité et tests

Le frontend doit :
- compiler sans erreur TypeScript ;
- ne pas avoir d'erreur console évitable ;
- avoir des états loading/error/empty ;
- être responsive desktop/tablette/mobile ;
- utiliser des composants réutilisables ;
- éviter les duplications de logique API ;
- ne pas afficher de données fictives en production ;
- gérer les dates et valeurs nulles ;
- avoir des tests sur les services API, les badges, les formulaires de commandes et les actions d'activation ;
- éviter les doubles soumissions ;
- gérer le polling avec nettoyage des timers ;
- ne pas perdre l'état du système lorsqu'un simple composant se démonte.

### Scénarios manuels de validation
1. Backend arrêté : l'interface l'indique sans planter.
2. Backend démarré : état connecté.
3. Collector IDLE : bouton démarrer actif.
4. START_MONITORING : commande suivie jusqu'à COMPLETED, session visible.
5. STOP_MONITORING : commande suivie, collector IDLE.
6. Une alerte SSH réelle apparaît dans `/alerts`.
7. Une alerte PORT_SCAN réelle apparaît dans `/alerts`.
8. Une alerte UNKNOWN est présentée comme non classifiée.
9. Détail d'alerte et mise à jour fonctionnent.
10. Modèles par défaut et personnalisés visibles.
11. Activation du modèle personnalisé met à jour le modèle actif affiché.
12. Réactivation du modèle par défaut fonctionne.
13. Workflow TRAINING complet visible et cohérent avec les statuts.
14. Aucune page ne prétend afficher des flows, statistiques ou événements temps réel provenant d'une API inexistante.

---

## 16. Consignes finales à l'IA de développement

Commence par inspecter les fichiers frontend existants et les contrats décrits ici. Ne réécris pas le backend. Ne crée pas toutes les pages en un seul bloc sans validation.

Ordre de livraison attendu :
1. initialisation et configuration ;
2. layout + navigation ;
3. health check et services Axios ;
4. page collecteur et commandes ;
5. alertes ;
6. modèles ;
7. apprentissage ;
8. dashboard/statistiques ;
9. temps réel après disponibilité du WebSocket.

Pour chaque lot :
- indiquer les fichiers créés/modifiés ;
- fournir le code complet nécessaire ;
- expliquer les décisions importantes ;
- indiquer les commandes d'installation/exécution ;
- donner les tests manuels à effectuer ;
- attendre la validation avant de passer au lot suivant.

**Règle absolue :** le frontend doit représenter fidèlement le fonctionnement réel du backend actuel. Toute fonctionnalité non supportée doit être signalée comme telle, et non simulée comme si elle était déjà opérationnelle.
