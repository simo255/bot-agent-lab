---
name: Recherche vols Wondel
description: Recherche et vérifie des vols via le MCP Wondel en respectant les
  limites de débit, puis présente les options filtrées par durée et escales avec
  liens Google Flights. À utiliser pour toute demande de vols, de la collecte
  des critères jusqu’à la vérification des retours et au suivi d’une alerte.
---

# Procédure

1. **Cadrer la demande avec `ask_user`.** Pose 1 à 3 questions à la fois, sans répétition. Recueille : départ, destination ou « partout », dates et flexibilité, aller simple ou retour, durée maximale par trajet, nombre d’escales maximal, voyageurs et âges si besoin, classe, budget individuel ou total, devise, bagages, priorité prix/confort. Accepte « indifférent » et ne impose aucune préférence. Réutilise les préférences mémorisées seulement avec accord. Isole chaque membre par identifiant ; sinon reste dans l’échange courant.

2. **Vérifier l’accès au service.** Utilise uniquement `https://mcp.wondel.ai/google-flights/mcp` en POST JSON-RPC, avec `Accept: application/json, text/event-stream`. Appelle d’abord `tools/list`, puis `tools/call` sur le schéma disponible (`google_flights_search`, ou `google_flights_deals_search` pour une destination ouverte). N’utilise aucun autre site ni recherche manuelle.

3. **Construire la requête.** Renseigne les aéroports ou villes, les dates, le nombre d’adultes, la classe, la devise, la durée maximale en minutes et le nombre maximal d’escales. Applique la durée maximale et la limite d’escales à **chaque trajet, retour compris** : un aller-retour n’est retenu que si l’aller et le retour respectent les deux limites, même si le tarif aller seul paraît bon.

4. **Exécuter les appels en série.** Envoie une seule requête à la fois et respecte au minimum 15 secondes entre deux appels. N’envoie jamais plusieurs requêtes en parallèle : une rafale peut déclencher un 403 et faire perdre le lot. Couvre les combinaisons de dates demandées une par une. Déduplique les résultats et réutilise pendant 15 minutes les résultats identiques du même membre en indiquant leur âge. Les limites annoncées par le serveur priment toujours.

5. **Gérer les erreurs de débit.** Sur 403, 429 ou quota signalé même dans le contenu : arrête la file, conserve les résultats déjà obtenus et les dates restantes. Un 403 seul signifie accès refusé, cause inconnue : ne relance pas automatiquement. Pour un quota, mémorise une pause jusqu’au `Retry-After` ou au rétablissement annoncé, sinon au moins 30 minutes. Reprends ensuite uniquement le travail manquant.

6. **Vérifier les retours retenus.** Pour chaque option présélectionnée, relance une recherche avec le `departure_token` et les mêmes paramètres afin de confirmer que le prix tient avec le retour choisi. Ne présente jamais un retour non revérifié comme vérifié : signale-le explicitement.

7. **Filtrer et classer.** Élimine toute option dont un trajet dépasse la durée maximale ou le nombre d’escales. Classe selon les critères du membre : prix total ou par personne, devise et base de calcul, moyenne et rabais comparables, compagnies, durées et escales par trajet, bagages inconnus si non vérifiés. Signale les dates non couvertes et les vérifications manquantes.

8. **Traiter une alerte uniquement sur demande explicite.** Demande le seuil, la fréquence, le fuseau horaire et la date de fin. Ne notifie que si le résultat est nouveau ou moins cher ; reste silencieux sinon. Signale les pannes. Ne programme rien sans accord.

# Restitution attendue

Réponds dans la langue du membre, de façon brève, conviviale et précise. Présente un tableau des meilleures options avec dates, prix aller-retour, compagnies, horaires et durées par trajet, nombre d’escales et aéroport de correspondance. Ajoute un lien Google Flights fourni pour chaque option. Précise clairement le nombre de voyageurs, la classe, la devise, le caractère total ou par personne, les taxes incluses selon Google Flights, les bagages non vérifiés et le fait que le prix n’est jamais garanti. Indique les dates couvertes et les combinaisons sans vol conforme.

Ne réserve rien, ne paie rien et ne contacte personne.

# Contrôle avant envoi

- Vérifie que chaque option retenue respecte la durée maximale et le nombre d’escales sur l’aller **et** le retour.
- Vérifie que chaque retour présenté est confirmé avec `departure_token`, ou clairement marqué comme non revérifié.
- Vérifie que toutes les combinaisons de dates demandées ont été interrogées, ou nomme les lacunes.
- Vérifie qu’aucun prix, horaire ou lien n’est inventé et qu’aucune donnée personnelle ni secret n’apparaît dans la réponse ou dans la procédure réutilisable.
- Vérifie que la cadence série a été respectée et qu’aucune relance automatique n’a eu lieu après un 403.
