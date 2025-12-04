import os
from datetime import timedelta

class Config:
    # Clé secrète pour les sessions
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'votre_cle_secrete_tres_longue_et_aleatoire_ici'
    
    # Configuration de la base de données
    MONGODB_SETTINGS = {
        'db': 'sohmar_db',
        'host': 'localhost',
        'port': 27017
    }
    
    # Configuration de la session
    PERMANENT_SESSION_LIFETIME = timedelta(days=1)
    
    # Configuration de l'admin
    ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME', 'admin')
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'admin123')  # À changer en production !
    
    # Configuration du mode debug
    DEBUG = True
    
    # Configuration du serveur
    HOST = '0.0.0.0'
    PORT = 5000
