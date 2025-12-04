from pymongo import MongoClient
from bson import ObjectId, json_util
import json

def check_products():
    try:
        # Connexion à MongoDB
        client = MongoClient('mongodb://localhost:27017/')
        db = client['sales_analytics']
        
        # Vérifier si la collection products existe
        if 'products' not in db.list_collection_names():
            print("La collection 'products' n'existe pas")
            return
            
        # Compter les documents
        count = db.products.count_documents({})
        print(f"Nombre de produits: {count}")
        
        # Afficher les premiers produits
        print("\nPremiers produits:")
        for product in db.products.find().limit(5):
            # Convertir ObjectId en chaîne pour l'affichage
            product['_id'] = str(product['_id'])
            print(json.dumps(product, indent=2, default=str))
            
    except Exception as e:
        print(f"Erreur: {str(e)}")

if __name__ == "__main__":
    check_products()
