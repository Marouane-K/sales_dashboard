from datetime import datetime, timedelta
from flask import current_app, g
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
from functools import wraps

class User:
    """Classe pour gérer les utilisateurs et l'authentification"""
    
    @staticmethod
    def get_by_username(username):
        """Récupérer un utilisateur par son nom d'utilisateur"""
        return current_app.db.users.find_one({'username': username})
    
    @staticmethod
    def create(username, password, email, role='admin'):
        """Créer un nouvel utilisateur"""
        if User.get_by_username(username):
            return None  # L'utilisateur existe déjà
            
        user = {
            'username': username,
            'password': generate_password_hash(password),
            'email': email,
            'role': role,
            'created_at': datetime.utcnow(),
            'last_login': None,
            'is_active': True
        }
        
        result = current_app.db.users.insert_one(user)
        user['_id'] = str(result.inserted_id)
        return user
    
    @staticmethod
    def verify_password(stored_password, provided_password):
        """Vérifie si le mot de passe fourni correspond au hash stocké"""
        return check_password_hash(stored_password, provided_password)
        
    @staticmethod
    def authenticate(username, password):
        """Authentifie un utilisateur avec son nom d'utilisateur et mot de passe"""
        user = User.get_by_username(username)
        if user and User.verify_password(user['password'], password):
            # Mettre à jour la date de dernière connexion
            current_app.db.users.update_one(
                {'_id': user['_id']},
                {'$set': {'last_login': datetime.utcnow()}}
            )
            user['_id'] = str(user['_id'])  # Convertir ObjectId en string
            return user
        return None
        
    @staticmethod
    def get_by_id(user_id):
        """Récupérer un utilisateur par son ID"""
        if not user_id or not ObjectId.is_valid(user_id):
            return None
        user = current_app.db.users.find_one({'_id': ObjectId(user_id)})
        if user:
            user['_id'] = str(user['_id'])
        return user
        
    @staticmethod
    def update_profile(user_id, **kwargs):
        """Mettre à jour le profil utilisateur"""
        if not user_id or not ObjectId.is_valid(user_id):
            return False
            
        updates = {k: v for k, v in kwargs.items() if v is not None and k != 'password'}
        
        # Si un nouveau mot de passe est fourni, le hasher
        if 'new_password' in kwargs and kwargs['new_password']:
            updates['password'] = generate_password_hash(kwargs['new_password'])
        
        if not updates:
            return False
            
        result = current_app.db.users.update_one(
            {'_id': ObjectId(user_id)},
            {'$set': updates}
        )
        return result.modified_count > 0
        
    @staticmethod
    def list_users(role=None, is_active=None):
        """Lister les utilisateurs avec filtrage optionnel"""
        query = {}
        if role:
            query['role'] = role
        if is_active is not None:
            query['is_active'] = is_active
            
        users = current_app.db.users.find(query)
        return [{'id': str(user['_id']), 'username': user['username'], 'email': user['email'], 'role': user['role']} 
                for user in users]

class Session:
    """Classe pour gérer les sessions utilisateur"""
    
    @staticmethod
    def create(user_id, ip_address, user_agent):
        """Créer une nouvelle session"""
        session_data = {
            'user_id': user_id,
            'ip_address': ip_address,
            'user_agent': user_agent,
            'created_at': datetime.utcnow(),
            'expires_at': datetime.utcnow() + timedelta(days=1),  # Session de 24h
            'is_active': True
        }
        
        return current_app.db.sessions.insert_one(session_data)
    
    @staticmethod
    def get(session_id):
        """Récupérer une session par son ID"""
        if not session_id or not ObjectId.is_valid(session_id):
            return None
            
        return current_app.db.sessions.find_one({
            '_id': ObjectId(session_id),
            'is_active': True,
            'expires_at': {'$gt': datetime.utcnow()}
        })
    
    @staticmethod
    def invalidate(session_id):
        """Invalider une session"""
        if not session_id or not ObjectId.is_valid(session_id):
            return False
            
        result = current_app.db.sessions.update_one(
            {'_id': ObjectId(session_id)},
            {'$set': {'is_active': False, 'expires_at': datetime.utcnow()}}
        )
        return result.modified_count > 0
        
    @staticmethod
    def get_user_sessions(user_id):
        """Récupérer toutes les sessions actives d'un utilisateur"""
        if not user_id or not ObjectId.is_valid(user_id):
            return []
            
        sessions = current_app.db.sessions.find({
            'user_id': user_id,
            'is_active': True,
            'expires_at': {'$gt': datetime.utcnow()}
        })
        
        return [{
            'id': str(session['_id']),
            'ip_address': session.get('ip_address'),
            'user_agent': session.get('user_agent'),
            'created_at': session.get('created_at'),
            'expires_at': session.get('expires_at')
        } for session in sessions]
    
    @staticmethod
    def invalidate_all_sessions(user_id, exclude_session_id=None):
        """Invalider toutes les sessions d'un utilisateur sauf celle en cours"""
        if not user_id or not ObjectId.is_valid(user_id):
            return False
            
        query = {
            'user_id': user_id,
            'is_active': True,
            'expires_at': {'$gt': datetime.utcnow()}
        }
        
        if exclude_session_id and ObjectId.is_valid(exclude_session_id):
            query['_id'] = {'$ne': ObjectId(exclude_session_id)}
            
        result = current_app.db.sessions.update_many(
            query,
            {'$set': {'is_active': False, 'expires_at': datetime.utcnow()}}
        )
        return result.modified_count > 0

# =============================================
# Décorateurs et fonctions utilitaires
# =============================================

def login_required(f):
    """
    Décorateur pour les routes nécessitant une authentification.
    Redirige vers la page de connexion si l'utilisateur n'est pas connecté.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from flask import request, redirect, url_for, flash, session
        
        # Vérifier si l'utilisateur est connecté
        if 'user_id' not in session or not session['user_id']:
            flash('Veuillez vous connecter pour accéder à cette page.', 'warning')
            return redirect(url_for('login', next=request.url))
            
        # Vérifier la validité de la session
        if 'session_id' in session:
            session_data = Session.get(session['session_id'])
            if not session_data or str(session_data['user_id']) != session['user_id']:
                session.clear()
                flash('Votre session a expiré. Veuillez vous reconnecter.', 'warning')
                return redirect(url_for('login', next=request.url))
        
        # Ajouter l'utilisateur à g pour un accès facile dans les vues
        g.user = User.get_by_id(session['user_id'])
        
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """
    Décorateur pour les routes nécessitant des droits administrateur.
    Redirige vers la page d'accueil si l'utilisateur n'est pas admin.
    """
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        from flask import redirect, url_for, flash
        
        # Vérifier si l'utilisateur est admin
        if not hasattr(g, 'user') or g.user.get('role') != 'admin':
            flash('Accès refusé. Droits administrateur requis.', 'danger')
            return redirect(url_for('index'))
            
        return f(*args, **kwargs)
    return decorated_function

def get_current_user():
    """Récupère l'utilisateur actuellement connecté"""
    from flask import g
    if hasattr(g, 'user') and g.user:
        return g.user
    return None

def is_admin():
    """Vérifie si l'utilisateur actuel est un administrateur"""
    user = get_current_user()
    return user and user.get('role') == 'admin'

def init_app(app):
    """Initialise l'application avec les gestionnaires de requêtes"""
    @app.before_request
    def load_logged_in_user():
        from flask import g, session
        
        g.user = None
        
        if 'user_id' in session:
            g.user = User.get_by_id(session['user_id'])
            
            # Vérifier la validité de la session
            if 'session_id' in session:
                session_data = Session.get(session['session_id'])
                if not session_data or str(session_data['user_id']) != session['user_id']:
                    session.clear()
                    g.user = None

    @app.context_processor
    def inject_user():
        from flask import g
        return dict(current_user=g.get('user'))
