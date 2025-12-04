from pymongo import MongoClient
from bson.decimal128 import Decimal128
from datetime import datetime

def init_sample_data():
    client = MongoClient('mongodb://localhost:27017/')
    db = client['sales_analytics']
    
    # Créer la collection products si elle n'existe pas
    if 'products' not in db.list_collection_names():
        db.create_collection('products')
        
        # Ajouter des exemples de produits
        sample_products = [
            {
                'name': 'Stylo à bille',
                'description': 'Stylo à bille bleue de haute qualité',
                'price': Decimal128('1.99'),
                'stock': 150,
                'category': 'Fournitures de bureau',
                'createdAt': datetime.utcnow(),
                'updatedAt': datetime.utcnow()
            },
            # Ajoutez plus de produits selon vos besoins
        ]
        
        db.products.insert_many(sample_products)
        print("✅ Exemples de produits ajoutés avec succès!")
    
    # Créer la collection employees si elle n'existe pas
    if 'employees' not in db.list_collection_names():
        db.create_collection('employees')
        print("✅ Collection 'employees' créée avec succès!")
    
    client.close()

if __name__ == "__main__":
    init_sample_data()