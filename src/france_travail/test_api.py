# Auteur responsable : Amina Boudaouine
# Contribution : Vérification du chargement des variables d’environnement ; aucun appel API.
# Attribution établie par l’historique Git de ce fichier ; assistance au développement possible.

import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

client_id = os.getenv("CLIENT_ID")
client_secret = os.getenv("CLIENT_SECRET")

print("CLIENT_ID chargé :", client_id is not None)
print("CLIENT_SECRET chargé :", client_secret is not None)