# Tableau de Bord des Ventes - SohMar™

Application de tableau de bord pour la gestion des ventes et l'analyse des performances commerciales.

## Fonctionnalités

- **Tableau de bord** : Vue d'ensemble des indicateurs clés de performance (KPI)
- **Gestion des ventes** : Suivi et analyse des ventes
- **Gestion des produits** : Catalogue et stocks
- **Gestion des employés** : Suivi des performances
- **Rapports** : Génération de rapports PDF
- **Authentification** : Connexion sécurisée avec gestion des rôles

## Prérequis

- Python 3.8+
- MongoDB 4.4+
- Node.js et npm (pour les assets frontend)

## Installation

1. **Cloner le dépôt** :
   ```bash
   git clone https://github.com/votre-utilisateur/sales_dashboard.git
   cd sales_dashboard
   ```

2. **Créer un environnement virtuel** :
   ```bash
   python -m venv venv
   source venv/bin/activate  # Sur Windows: .\venv\Scripts\activate
   ```

3. **Installer les dépendances** :
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurer les variables d'environnement** :
   Créer un fichier `.env` à la racine du projet :
   ```
   FLASK_APP=app.py
   FLASK_ENV=development
   SECRET_KEY=votre_cle_secrete_tres_longue_et_aleatoire
   MONGO_URI=mongodb://localhost:27017/sales_analytics
   ```

5. **Initialiser la base de données** :
   ```bash
   flask db init
   flask db migrate
   flask db upgrade
   ```

6. **Créer un utilisateur administrateur** :
   ```bash
   flask create-admin
   ```

## Démarrage

```bash
flask run
```

Ouvrez votre navigateur à l'adresse : http://localhost:5000

## Structure du Projet

```
sales_dashboard/
├── app.py                  # Point d'entrée de l'application
├── config.py               # Configuration de l'application
├── models.py               # Modèles de données
├── requirements.txt        # Dépendances Python
├── .env                   # Variables d'environnement
├── static/                # Fichiers statiques (CSS, JS, images)
│   ├── css/
│   ├── js/
│   └── img/
└── templates/             # Templates HTML
    ├── base.html          # Layout de base
    ├── dashboard/         # Vues du tableau de bord
    ├── auth/              # Vues d'authentification
    └── errors/            # Pages d'erreur
```

## Déploiement

Pour un environnement de production, il est recommandé d'utiliser :

1. **Gunicorn** comme serveur WSGI
2. **Nginx** comme serveur web inverse
3. **Supervisor** pour la gestion des processus

Exemple de commande Gunicorn :
```bash
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

## Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.

## Auteur

Votre Nom - contact@example.com

---

Développé avec ❤️ pour SohMar™
