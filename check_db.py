from pymongo import MongoClient
from bson import ObjectId, json_util
import json
from datetime import datetime

def check_database():
    try:
        # Connexion à MongoDB
        client = MongoClient('mongodb://localhost:27017/')
        
        # Vérifier les bases de données
        print("Bases de données disponibles:", client.list_database_names())
        
        # Vérifier la base de données sales_analytics
        if 'sales_analytics' in client.list_database_names():
            db = client['sales_analytics']
            print("\nCollections dans sales_analytics:", db.list_collection_names())
            
            # Afficher un exemple de document de chaque collection
            for coll_name in db.list_collection_names():
                coll = db[coll_name]
                print(f"\nPremier document de la collection {coll_name}:")
                doc = coll.find_one()
                if doc:
                    # Utiliser json_util pour gérer les types spéciaux MongoDB
                    print(json.dumps(json_util.loads(json_util.dumps(doc)), indent=2, ensure_ascii=False))
                else:
                    print("Aucun document trouvé")
        else:
            print("La base de données 'sales_analytics' n'existe pas")
            
    except Exception as e:
        print(f"Erreur: {str(e)}")

if __name__ == "__main__":
    check_database()
