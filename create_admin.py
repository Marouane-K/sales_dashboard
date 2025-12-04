from app import app, mongo
from werkzeug.security import generate_password_hash
from bson.objectid import ObjectId
import os

def init_admin_user():
    with app.app_context():
        db = mongo.db
        admin_username = os.getenv('ADMIN_USERNAME', 'admin')
        admin_password = os.getenv('ADMIN_PASSWORD', 'admin123')
        
        # Vérifier si la collection users existe
        if 'users' not in db.list_collection_names():
            db.create_collection('users')
            print("Collection 'users' créée")
        
        # Vérifier si l'utilisateur admin existe
        admin = db.users.find_one({'username': admin_username})
        
        if not admin:
            # Créer l'utilisateur admin
            admin_user = {
                'username': admin_username,
                'password': generate_password_hash(admin_password),
                'email': 'admin@example.com',
                'role': 'admin',
                'created_at': datetime.utcnow(),
                'last_login': None,
                'is_active': True
            }
            
            result = db.users.insert_one(admin_user)
            if result.inserted_id:
                print(f"Utilisateur admin créé avec succès (ID: {result.inserted_id})")
            else:
                print("Erreur lors de la création de l'utilisateur admin")
        else:
            print("L'utilisateur admin existe déjà")
            print(f"ID: {admin['_id']}")
            print(f"Nom d'utilisateur: {admin['username']}")
            print(f"Rôle: {admin.get('role', 'non défini')}")

if __name__ == '__main__':
    from datetime import datetime
    init_admin_user()
