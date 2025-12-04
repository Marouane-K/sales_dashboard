from pymongo import MongoClient
from pprint import pprint

def test_connection():
    try:
        # Connexion à MongoDB
        client = MongoClient('mongodb://localhost:27017/')
        
        # Liste des bases de données
        print("Bases de données disponibles:")
        pprint(client.list_database_names())
        
        # Test de la base sales_analytics
        db = client['sales_analytics']
        print("\nCollections dans sales_analytics:")
        pprint(db.list_collection_names())
        
        # Afficher un document de la collection sales
        if 'sales' in db.list_collection_names():
            print("\nUn document de la collection 'sales':")
            pprint(db.sales.find_one())
        
        # Test de la base gescom
        db_gescom = client['gescom']
        print("\nCollections dans gescom:")
        pprint(db_gescom.list_collection_names())
        
        # Afficher un document de la collection employes
        if 'employes' in db_gescom.list_collection_names():
            print("\nUn document de la collection 'employes':")
            pprint(db_gescom.employes.find_one())
            
    except Exception as e:
        print(f"Erreur de connexion: {str(e)}")

if __name__ == "__main__":
    test_connection()